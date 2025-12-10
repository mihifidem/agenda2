"""
Servicio de integración con WhatsApp para enviar mensajes y recordatorios.
Soporta múltiples métodos: Twilio, WhatsApp Business API, y enlaces directos.
"""

from django.conf import settings
from django.utils import timezone
import logging
import urllib.parse

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Servicio para enviar mensajes de WhatsApp."""
    
    def __init__(self):
        self.method = getattr(settings, 'WHATSAPP_METHOD', 'link')  # 'twilio', 'business_api', 'link'
        self.enabled = getattr(settings, 'WHATSAPP_ENABLED', False)
    
    def is_enabled(self):
        """Verifica si WhatsApp está habilitado."""
        return self.enabled
    
    def format_phone_number(self, phone):
        """
        Formatea el número de teléfono para WhatsApp.
        Elimina espacios, guiones y asegura el formato internacional.
        """
        if not phone:
            return None
        
        # Eliminar caracteres no numéricos excepto el +
        phone = ''.join(c for c in phone if c.isdigit() or c == '+')
        
        # Si no empieza con +, agregar código de país por defecto (España: +34)
        if not phone.startswith('+'):
            default_country_code = getattr(settings, 'WHATSAPP_DEFAULT_COUNTRY_CODE', '34')
            phone = f'+{default_country_code}{phone}'
        
        return phone
    
    def send_message_via_twilio(self, to_phone, message):
        """
        Envía mensaje usando Twilio WhatsApp API.
        Requiere: pip install twilio
        """
        try:
            from twilio.rest import Client
            
            account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', None)
            auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', None)
            from_number = getattr(settings, 'TWILIO_WHATSAPP_NUMBER', None)
            
            if not all([account_sid, auth_token, from_number]):
                logger.error("Credenciales de Twilio no configuradas")
                return {
                    'success': False,
                    'error': 'Credenciales de Twilio no configuradas'
                }
            
            client = Client(account_sid, auth_token)
            
            # Formatear números para Twilio (requiere whatsapp: prefix)
            from_whatsapp = f'whatsapp:{from_number}'
            to_whatsapp = f'whatsapp:{to_phone}'
            
            message_obj = client.messages.create(
                body=message,
                from_=from_whatsapp,
                to=to_whatsapp
            )
            
            logger.info(f"Mensaje de WhatsApp enviado: {message_obj.sid}")
            
            return {
                'success': True,
                'message_id': message_obj.sid,
                'method': 'twilio'
            }
            
        except ImportError:
            logger.error("Librería twilio no instalada. Ejecuta: pip install twilio")
            return {
                'success': False,
                'error': 'Librería twilio no instalada'
            }
        except Exception as e:
            logger.error(f"Error al enviar mensaje por Twilio: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_message_via_business_api(self, to_phone, message):
        """
        Envía mensaje usando WhatsApp Business API.
        Requiere: configuración de Meta/Facebook Business API
        """
        try:
            import requests
            
            access_token = getattr(settings, 'WHATSAPP_BUSINESS_TOKEN', None)
            phone_number_id = getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', None)
            
            if not all([access_token, phone_number_id]):
                logger.error("Credenciales de WhatsApp Business API no configuradas")
                return {
                    'success': False,
                    'error': 'Credenciales de WhatsApp Business API no configuradas'
                }
            
            url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
            
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
            }
            
            # Eliminar el + del número para la API
            to_phone_clean = to_phone.replace('+', '')
            
            payload = {
                'messaging_product': 'whatsapp',
                'recipient_type': 'individual',
                'to': to_phone_clean,
                'type': 'text',
                'text': {
                    'body': message
                }
            }
            
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Mensaje de WhatsApp enviado via Business API: {result}")
            
            return {
                'success': True,
                'message_id': result.get('messages', [{}])[0].get('id'),
                'method': 'business_api'
            }
            
        except ImportError:
            logger.error("Librería requests no instalada")
            return {
                'success': False,
                'error': 'Librería requests no instalada'
            }
        except Exception as e:
            logger.error(f"Error al enviar mensaje por Business API: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_whatsapp_link(self, to_phone, message):
        """
        Genera un enlace de WhatsApp Web que abre con el mensaje prellenado.
        Este método no requiere API y funciona en cualquier navegador.
        """
        # Eliminar el + del número
        phone_clean = to_phone.replace('+', '')
        
        # Codificar el mensaje para URL
        message_encoded = urllib.parse.quote(message)
        
        # Generar enlace de WhatsApp
        whatsapp_link = f"https://wa.me/{phone_clean}?text={message_encoded}"
        
        return {
            'success': True,
            'link': whatsapp_link,
            'method': 'link'
        }
    
    def send_message(self, to_phone, message):
        """
        Método principal para enviar mensajes de WhatsApp.
        Selecciona el método según la configuración.
        """
        if not self.is_enabled():
            return {
                'success': False,
                'error': 'WhatsApp no está habilitado en la configuración'
            }
        
        # Formatear número de teléfono
        formatted_phone = self.format_phone_number(to_phone)
        
        if not formatted_phone:
            return {
                'success': False,
                'error': 'Número de teléfono inválido'
            }
        
        # Seleccionar método de envío
        if self.method == 'twilio':
            return self.send_message_via_twilio(formatted_phone, message)
        elif self.method == 'business_api':
            return self.send_message_via_business_api(formatted_phone, message)
        elif self.method == 'link':
            return self.get_whatsapp_link(formatted_phone, message)
        else:
            return {
                'success': False,
                'error': f'Método de WhatsApp no reconocido: {self.method}'
            }
    
    def send_task_reminder(self, task, contact):
        """
        Envía un recordatorio de tarea a un contacto.
        """
        if not contact.phone:
            return {
                'success': False,
                'error': 'El contacto no tiene número de teléfono'
            }
        
        # Construir mensaje
        message = f"🔔 Recordatorio de Agenda Project\n\n"
        message += f"📋 Tarea: {task.title}\n"
        
        if task.description:
            message += f"📝 {task.description}\n"
        
        if task.start_datetime:
            message += f"📅 Fecha: {task.start_datetime.strftime('%d/%m/%Y %H:%M')}\n"
        
        if task.priority == 'high':
            message += f"⚠️ Prioridad: Alta\n"
        
        message += f"\nEstado: {task.get_status_display()}"
        
        return self.send_message(contact.phone, message)
    
    def send_bulk_reminders(self, tasks):
        """
        Envía recordatorios para múltiples tareas.
        """
        results = []
        
        for task in tasks:
            for contact in task.contacts.all():
                result = self.send_task_reminder(task, contact)
                results.append({
                    'task': task,
                    'contact': contact,
                    'result': result
                })
        
        return results
    
    def send_custom_message(self, contact, message):
        """
        Envía un mensaje personalizado a un contacto.
        """
        if not contact.phone:
            return {
                'success': False,
                'error': 'El contacto no tiene número de teléfono'
            }
        
        return self.send_message(contact.phone, message)


# Instancia global del servicio
whatsapp_service = WhatsAppService()
