from django.contrib import admin
from django.utils.html import format_html
from .models import WhatsAppLog


@admin.register(WhatsAppLog)
class WhatsAppLogAdmin(admin.ModelAdmin):
    list_display = [
        'status_icon',
        'phone_number',
        'message_preview',
        'provider',
        'status',
        'sent_at',
        'user',
        'attempts'
    ]
    
    list_filter = [
        'status',
        'provider',
        'sent_at',
        'attempts'
    ]
    
    search_fields = [
        'phone_number',
        'message',
        'message_id',
        'user__username',
        'error_message'
    ]
    
    readonly_fields = [
        'status_icon',
        'message_id',
        'response_data',
        'sent_at',
        'delivered_at',
        'read_at',
        'created_at',
        'updated_at',
        'delivery_time_display'
    ]
    
    fieldsets = (
        ('Información del Mensaje', {
            'fields': ('user', 'phone_number', 'message', 'task')
        }),
        ('Estado del Envío', {
            'fields': ('status', 'status_icon', 'provider', 'message_id', 'attempts')
        }),
        ('Fechas', {
            'fields': ('sent_at', 'delivered_at', 'read_at', 'delivery_time_display')
        }),
        ('Respuesta del Proveedor', {
            'fields': ('response_data', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'sent_at'
    ordering = ['-sent_at']
    
    def status_icon(self, obj):
        """Muestra un icono visual del estado."""
        icons = {
            'pending': '⏳',
            'sent': '📤',
            'delivered': '✅',
            'read': '👀',
            'failed': '❌'
        }
        colors = {
            'pending': '#FFA500',
            'sent': '#2196F3',
            'delivered': '#4CAF50',
            'read': '#9C27B0',
            'failed': '#F44336'
        }
        icon = icons.get(obj.status, '📱')
        color = colors.get(obj.status, '#757575')
        return format_html(
            '<span style="font-size: 20px; color: {};">{}</span>',
            color, icon
        )
    status_icon.short_description = 'Estado'
    
    def message_preview(self, obj):
        """Muestra una vista previa del mensaje."""
        preview = obj.message[:80] + '...' if len(obj.message) > 80 else obj.message
        return format_html('<span title="{}">{}</span>', obj.message, preview)
    message_preview.short_description = 'Mensaje'
    
    def delivery_time_display(self, obj):
        """Muestra el tiempo de entrega formateado."""
        time = obj.delivery_time
        if time:
            return f"{time:.2f} segundos"
        return "No entregado"
    delivery_time_display.short_description = 'Tiempo de entrega'
    
    actions = ['retry_failed_messages', 'mark_as_delivered']
    
    def retry_failed_messages(self, request, queryset):
        """Acción para reintentar mensajes fallidos."""
        failed_logs = queryset.filter(status='failed')
        count = 0
        
        for log in failed_logs:
            # Aquí podrías implementar lógica de reintento
            # Por ahora solo cambiamos el estado a pending
            log.status = 'pending'
            log.attempts += 1
            log.save(update_fields=['status', 'attempts'])
            count += 1
        
        self.message_user(
            request,
            f"{count} mensaje(s) marcado(s) para reintento."
        )
    retry_failed_messages.short_description = "Reintentar mensajes fallidos"
    
    def mark_as_delivered(self, request, queryset):
        """Acción para marcar mensajes como entregados."""
        count = queryset.filter(status='sent').update(status='delivered')
        self.message_user(
            request,
            f"{count} mensaje(s) marcado(s) como entregados."
        )
    mark_as_delivered.short_description = "Marcar como entregados"
