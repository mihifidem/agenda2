from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class WhatsAppLog(models.Model):
    """
    Modelo para registrar todos los mensajes de WhatsApp enviados y sus respuestas.
    Útil para auditoría, debugging y análisis de notificaciones.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('sent', 'Enviado'),
        ('delivered', 'Entregado'),
        ('read', 'Leído'),
        ('failed', 'Fallido'),
    ]
    
    PROVIDER_CHOICES = [
        ('twilio', 'Twilio'),
        ('meta', 'META Cloud API'),
    ]
    
    # Información del mensaje
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_logs',
        verbose_name='Usuario',
        help_text='Usuario al que se envió el mensaje'
    )
    
    phone_number = models.CharField(
        max_length=20,
        verbose_name='Número de teléfono',
        help_text='Número destino en formato internacional (+34612345678)'
    )
    
    message = models.TextField(
        verbose_name='Mensaje',
        help_text='Contenido del mensaje enviado'
    )
    
    # Información de envío
    provider = models.CharField(
        max_length=10,
        choices=PROVIDER_CHOICES,
        default='twilio',
        verbose_name='Proveedor',
        help_text='Servicio usado para enviar el mensaje'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado',
        help_text='Estado actual del mensaje'
    )
    
    message_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='ID del mensaje',
        help_text='Identificador único del proveedor (SID de Twilio o ID de META)'
    )
    
    # Respuesta del proveedor
    response_data = models.JSONField(
        blank=True,
        null=True,
        verbose_name='Datos de respuesta',
        help_text='Respuesta completa del API en formato JSON'
    )
    
    error_message = models.TextField(
        blank=True,
        null=True,
        verbose_name='Mensaje de error',
        help_text='Descripción del error si el envío falló'
    )
    
    # Relación con tarea (opcional)
    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_notifications',
        verbose_name='Tarea relacionada',
        help_text='Tarea que generó esta notificación'
    )
    
    # Metadatos
    sent_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='Fecha de envío',
        help_text='Fecha y hora en que se intentó enviar el mensaje'
    )
    
    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de entrega',
        help_text='Fecha y hora en que el mensaje fue entregado'
    )
    
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de lectura',
        help_text='Fecha y hora en que el mensaje fue leído'
    )
    
    attempts = models.PositiveIntegerField(
        default=1,
        verbose_name='Intentos',
        help_text='Número de intentos de envío'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )
    
    class Meta:
        verbose_name = 'Log de WhatsApp'
        verbose_name_plural = 'Logs de WhatsApp'
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['-sent_at']),
            models.Index(fields=['status']),
            models.Index(fields=['phone_number']),
            models.Index(fields=['message_id']),
        ]
    
    def __str__(self):
        status_icon = {
            'pending': '⏳',
            'sent': '📤',
            'delivered': '✅',
            'read': '👀',
            'failed': '❌'
        }
        icon = status_icon.get(self.status, '📱')
        preview = self.message[:50] + '...' if len(self.message) > 50 else self.message
        return f"{icon} {self.phone_number} - {preview}"
    
    def mark_as_sent(self, message_id, response_data=None):
        """Marca el mensaje como enviado exitosamente."""
        self.status = 'sent'
        self.message_id = message_id
        if response_data:
            self.response_data = response_data
        self.save(update_fields=['status', 'message_id', 'response_data', 'updated_at'])
    
    def mark_as_failed(self, error_message):
        """Marca el mensaje como fallido."""
        self.status = 'failed'
        self.error_message = error_message
        self.attempts += 1
        self.save(update_fields=['status', 'error_message', 'attempts', 'updated_at'])
    
    def mark_as_delivered(self):
        """Marca el mensaje como entregado."""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at', 'updated_at'])
    
    def mark_as_read(self):
        """Marca el mensaje como leído."""
        self.status = 'read'
        self.read_at = timezone.now()
        self.save(update_fields=['status', 'read_at', 'updated_at'])
    
    @property
    def is_successful(self):
        """Retorna True si el mensaje fue enviado exitosamente."""
        return self.status in ['sent', 'delivered', 'read']
    
    @property
    def delivery_time(self):
        """Calcula el tiempo de entrega en segundos."""
        if self.delivered_at and self.sent_at:
            return (self.delivered_at - self.sent_at).total_seconds()
        return None
