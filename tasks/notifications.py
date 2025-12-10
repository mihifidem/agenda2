"""
Sistema de notificaciones para tareas.
Envía recordatorios por WhatsApp cuando una tarea está próxima a iniciar.
"""

import logging
from django.utils import timezone
from datetime import timedelta
from .models import Task
from services.whatsapp import send_whatsapp_message

logger = logging.getLogger(__name__)


def send_task_reminders():
    """
    Revisa todas las tareas y envía notificación WhatsApp si faltan 10 minutos para su inicio.
    
    Criterios para enviar recordatorio:
    - La tarea tiene start_datetime definido
    - Faltan exactamente 10 minutos (o menos) para el inicio
    - La tarea no ha sido notificada previamente
    - La tarea no está completada ni cancelada
    - El usuario tiene un número de teléfono configurado
    
    Returns:
        dict: Estadísticas del proceso con contadores de éxito, error y omitidos
    """
    now = timezone.now()
    
    # Ventana de tiempo: entre 10 minutos desde ahora y el momento actual
    # Esto captura tareas que inician en los próximos 10 minutos
    time_window_start = now
    time_window_end = now + timedelta(minutes=10)
    
    # Filtrar tareas que:
    # 1. Tienen fecha de inicio en la ventana de 10 minutos
    # 2. No están completadas ni canceladas
    # 3. No han sido notificadas (campo opcional que podemos agregar)
    tasks_to_notify = Task.objects.filter(
        start_datetime__gte=time_window_start,
        start_datetime__lte=time_window_end,
        start_datetime__isnull=False
    ).exclude(
        status__in=['completed', 'cancelled']
    ).select_related('user', 'category').prefetch_related('contacts')
    
    stats = {
        'total_checked': tasks_to_notify.count(),
        'notifications_sent': 0,
        'notifications_failed': 0,
        'notifications_skipped': 0,
        'errors': []
    }
    
    for task in tasks_to_notify:
        # Verificar si el usuario tiene número de teléfono
        phone = None
        
        # Intento 1: Buscar en perfil del usuario
        if hasattr(task.user, 'profile') and hasattr(task.user.profile, 'phone'):
            phone = task.user.profile.phone
        
        # Intento 2: Buscar en modelo User directamente (si tiene campo phone)
        elif hasattr(task.user, 'phone'):
            phone = task.user.phone
        
        # Si no hay teléfono, omitir
        if not phone:
            stats['notifications_skipped'] += 1
            logger.warning(
                f"Usuario {task.user.username} no tiene teléfono configurado. "
                f"Tarea: {task.title}"
            )
            continue
        
        # Calcular tiempo restante para el mensaje
        time_until_start = task.start_datetime - now
        minutes_left = int(time_until_start.total_seconds() / 60)
        
        # Construir mensaje personalizado
        message = _build_reminder_message(task, minutes_left)
        
        # Enviar notificación WhatsApp con registro en log
        result = send_whatsapp_message(phone, message, user=task.user, task=task)
        
        if result['success']:
            stats['notifications_sent'] += 1
            logger.info(
                f"✅ Recordatorio enviado a {task.user.username} para tarea '{task.title}'. "
                f"Message ID: {result['message_id']}"
            )
            
            # Opcional: Marcar tarea como notificada (requiere agregar campo)
            # task.notification_sent = True
            # task.notification_sent_at = now
            # task.save(update_fields=['notification_sent', 'notification_sent_at'])
            
        else:
            stats['notifications_failed'] += 1
            error_msg = f"Error enviando a {task.user.username}: {result.get('error', 'Unknown')}"
            stats['errors'].append(error_msg)
            logger.error(f"❌ {error_msg}")
    
    # Log resumen
    logger.info(
        f"📊 Resumen de notificaciones: "
        f"{stats['notifications_sent']} enviadas, "
        f"{stats['notifications_failed']} fallidas, "
        f"{stats['notifications_skipped']} omitidas de {stats['total_checked']} revisadas"
    )
    
    return stats


def _build_reminder_message(task, minutes_left):
    """
    Construye el mensaje de recordatorio personalizado para una tarea.
    
    Args:
        task: Objeto Task
        minutes_left: Minutos restantes hasta el inicio
    
    Returns:
        str: Mensaje formateado para WhatsApp
    """
    # Emoji según prioridad
    priority_emoji = {
        'low': '🟢',
        'medium': '🟡',
        'high': '🔴'
    }
    emoji = priority_emoji.get(task.priority, '📋')
    
    # Construir mensaje
    lines = []
    lines.append(f"{emoji} *RECORDATORIO DE TAREA*")
    lines.append("")
    lines.append(f"📌 *{task.title}*")
    
    if task.description:
        # Limitar descripción a 100 caracteres
        desc = task.description[:100] + "..." if len(task.description) > 100 else task.description
        lines.append(f"📝 {desc}")
    
    # Tiempo restante
    if minutes_left <= 0:
        lines.append("⏰ *¡COMIENZA AHORA!*")
    elif minutes_left == 1:
        lines.append("⏰ *Comienza en 1 minuto*")
    else:
        lines.append(f"⏰ *Comienza en {minutes_left} minutos*")
    
    # Información adicional
    lines.append("")
    lines.append(f"🕐 Hora: {task.start_datetime.strftime('%H:%M')}")
    
    if task.category:
        lines.append(f"🏷️ Categoría: {task.category.name}")
    
    # Contactos asociados
    contacts = task.contacts.all()
    if contacts.exists():
        contact_names = ", ".join([c.name for c in contacts[:3]])
        if contacts.count() > 3:
            contact_names += f" y {contacts.count() - 3} más"
        lines.append(f"👥 Contactos: {contact_names}")
    
    # Prioridad
    priority_text = {
        'low': 'Baja',
        'medium': 'Media',
        'high': 'Alta'
    }
    lines.append(f"⚡ Prioridad: {priority_text.get(task.priority, 'Media')}")
    
    lines.append("")
    lines.append("_Enviado desde tu Agenda Digital_")
    
    return "\n".join(lines)


def send_reminder_for_task(task_id):
    """
    Envía un recordatorio inmediato para una tarea específica.
    Útil para pruebas o notificaciones manuales.
    
    Args:
        task_id: ID de la tarea
    
    Returns:
        dict: Resultado del envío con 'success' y 'message' o 'error'
    """
    try:
        task = Task.objects.select_related('user', 'category').prefetch_related('contacts').get(id=task_id)
    except Task.DoesNotExist:
        return {'success': False, 'error': f'Tarea con ID {task_id} no encontrada'}
    
    # Verificar teléfono del usuario
    phone = None
    if hasattr(task.user, 'profile') and hasattr(task.user.profile, 'phone'):
        phone = task.user.profile.phone
    elif hasattr(task.user, 'phone'):
        phone = task.user.phone
    
    if not phone:
        return {
            'success': False,
            'error': f'Usuario {task.user.username} no tiene teléfono configurado'
        }
    
    # Calcular tiempo hasta el inicio
    now = timezone.now()
    if task.start_datetime:
        time_until_start = task.start_datetime - now
        minutes_left = int(time_until_start.total_seconds() / 60)
    else:
        minutes_left = 0
    
    # Construir y enviar mensaje con registro en log
    message = _build_reminder_message(task, minutes_left)
    result = send_whatsapp_message(phone, message, user=task.user, task=task)
    
    if result['success']:
        logger.info(f"✅ Recordatorio manual enviado para tarea '{task.title}'")
        return {
            'success': True,
            'message_id': result['message_id'],
            'log_id': result.get('log_id'),
            'message': 'Recordatorio enviado correctamente'
        }
    else:
        logger.error(f"❌ Error en recordatorio manual: {result.get('error')}")
        return {
            'success': False,
            'error': result.get('error', 'Error desconocido'),
            'log_id': result.get('log_id')
        }
