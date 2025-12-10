"""
Comando de Django para enviar recordatorios de tareas por WhatsApp.
Ejecutar con: python manage.py send_task_reminders
"""

from django.core.management.base import BaseCommand
from tasks.notifications import send_task_reminders


class Command(BaseCommand):
    help = 'Revisa todas las tareas y envía recordatorios WhatsApp si faltan 10 minutos para su inicio'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simula el proceso sin enviar mensajes reales',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('🔍 Modo DRY RUN - No se enviarán mensajes'))
        
        self.stdout.write('🔄 Iniciando revisión de tareas...')
        
        # Ejecutar función de notificaciones
        stats = send_task_reminders()
        
        # Mostrar resultados
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✅ Proceso completado'))
        self.stdout.write(f"📊 Estadísticas:")
        self.stdout.write(f"   - Tareas revisadas: {stats['total_checked']}")
        self.stdout.write(
            self.style.SUCCESS(f"   - Notificaciones enviadas: {stats['notifications_sent']}")
        )
        
        if stats['notifications_failed'] > 0:
            self.stdout.write(
                self.style.ERROR(f"   - Notificaciones fallidas: {stats['notifications_failed']}")
            )
        
        if stats['notifications_skipped'] > 0:
            self.stdout.write(
                self.style.WARNING(f"   - Notificaciones omitidas: {stats['notifications_skipped']}")
            )
        
        # Mostrar errores si los hay
        if stats['errors']:
            self.stdout.write('')
            self.stdout.write(self.style.ERROR('❌ Errores encontrados:'))
            for error in stats['errors']:
                self.stdout.write(f"   • {error}")
