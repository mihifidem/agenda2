from django.utils import timezone
from .models import Task


def check_and_update_overdue_tasks(user=None):
    """
    Revisa las tareas y actualiza su estado automáticamente a 'vencida':
    - Si end_datetime < ahora: estado = 'overdue'
    
    El estado 'in_progress' debe ser cambiado manualmente por el usuario.
    No se modifican tareas con estado 'completed' o 'cancelled'.
    
    Args:
        user: Usuario opcional para filtrar tareas. Si es None, revisa todas las tareas.
    
    Returns:
        dict: Diccionario con conteo de tareas actualizadas
    """
    now = timezone.now()
    updated = {'overdue': 0}
    
    # Base queryset - excluir estados finales
    base_filter = {'end_datetime__isnull': False}
    if user:
        base_filter['user'] = user
    
    # Actualizar solo tareas vencidas
    # (end_datetime < ahora AND estado no es completed/cancelled/overdue)
    overdue_queryset = Task.objects.filter(
        **base_filter,
        end_datetime__lt=now
    ).exclude(
        status__in=['completed', 'cancelled', 'overdue']
    )
    updated['overdue'] = overdue_queryset.update(status='overdue')
    
    return updated


def get_overdue_tasks_count(user):
    """
    Obtiene el conteo de tareas vencidas para un usuario.
    
    Args:
        user: Usuario para contar tareas vencidas
    
    Returns:
        int: Número de tareas vencidas del usuario
    """
    now = timezone.now()
    return Task.objects.filter(
        user=user,
        end_datetime__lt=now,
        end_datetime__isnull=False,
        status='overdue'
    ).count()


def check_task_overdue_status(task):
    """
    Verifica si una tarea específica está vencida y actualiza su estado si es necesario.
    
    Args:
        task: Instancia de Task a verificar
    
    Returns:
        bool: True si la tarea fue actualizada a 'overdue', False en caso contrario
    """
    now = timezone.now()
    
    # Verificar condiciones para marcar como vencida
    if (task.end_datetime and 
        task.end_datetime < now and 
        task.status not in ['completed', 'cancelled', 'overdue']):
        task.status = 'overdue'
        task.save(update_fields=['status'])
        return True
    
    return False


def get_tasks_summary(user):
    """
    Obtiene un resumen de tareas por estado para un usuario,
    actualizando primero las tareas vencidas.
    
    Args:
        user: Usuario para obtener el resumen
    
    Returns:
        dict: Diccionario con conteo de tareas por estado
    """
    # Primero actualizar tareas vencidas
    check_and_update_overdue_tasks(user)
    
    # Obtener conteos por estado
    tasks = Task.objects.filter(user=user)
    
    summary = {
        'total': tasks.count(),
        'pending': tasks.filter(status='pending').count(),
        'in_progress': tasks.filter(status='in_progress').count(),
        'completed': tasks.filter(status='completed').count(),
        'cancelled': tasks.filter(status='cancelled').count(),
        'overdue': tasks.filter(status='overdue').count(),
    }
    
    return summary
