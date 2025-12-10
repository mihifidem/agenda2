"""
Comando de Django para enviar recordatorios automáticos de tareas por WhatsApp.

Uso:
    python manage.py send_whatsapp_reminders

Opciones:
    --hours N    : Enviar recordatorios para tareas en las próximas N horas (default: 24)
    --dry-run    : Modo de prueba, no envía mensajes realmente
    --users      : Lista de usernames para filtrar (opcional)

Ejemplos:
    python manage.py send_whatsapp_reminders
    python manage.py send_whatsapp_reminders --hours 48
    python manage.py send_whatsapp_reminders --dry-run
    python manage.py send_whatsapp_reminders --users admin user1 user2
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import timedelta
from tasks.models import Task
from tasks.whatsapp_service import whatsapp_service


class Command(BaseCommand):
    help = 'Envía recordatorios de tareas por WhatsApp'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Enviar recordatorios para tareas en las próximas N horas'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Modo de prueba, no envía mensajes realmente'
        )
        parser.add_argument(
            '--users',
            nargs='+',
            help='Lista de usernames para filtrar'
        )

    def handle(self, *args, **options):
        hours = options['hours']
        dry_run = options['dry_run']
        usernames = options.get('users')

        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('🔔 SISTEMA DE RECORDATORIOS DE WHATSAPP'))
        self.stdout.write(self.style.SUCCESS('=' * 70))

        if not whatsapp_service.is_enabled():
            self.stdout.write(self.style.ERROR(
                '❌ WhatsApp está deshabilitado en la configuración.'
            ))
            self.stdout.write(self.style.WARNING(
                'Habilita WHATSAPP_ENABLED = True en settings.py'
            ))
            return

        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  MODO DE PRUEBA - No se enviarán mensajes reales'))

        # Calcular rango de fechas
        now = timezone.now()
        end_time = now + timedelta(hours=hours)

        self.stdout.write(f'\n📅 Buscando tareas entre:')
        self.stdout.write(f'   Desde: {now.strftime("%d/%m/%Y %H:%M")}')
        self.stdout.write(f'   Hasta: {end_time.strftime("%d/%m/%Y %H:%M")}')

        # Filtrar usuarios si se especificaron
        users_queryset = User.objects.all()
        if usernames:
            users_queryset = users_queryset.filter(username__in=usernames)
            self.stdout.write(f'\n👥 Filtrando por usuarios: {", ".join(usernames)}')

        # Buscar tareas pendientes con fecha de inicio en el rango
        tasks = Task.objects.filter(
            user__in=users_queryset,
            status='pending',
            start_datetime__gte=now,
            start_datetime__lte=end_time
        ).select_related('category', 'user').prefetch_related('contacts')

        total_tasks = tasks.count()

        if total_tasks == 0:
            self.stdout.write(self.style.WARNING(
                f'\n📭 No se encontraron tareas pendientes en las próximas {hours} horas.'
            ))
            return

        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Se encontraron {total_tasks} tarea(s) pendiente(s)\n'
        ))

        # Estadísticas
        total_contacts = 0
        sent_count = 0
        error_count = 0
        no_phone_count = 0

        # Procesar cada tarea
        for task in tasks:
            contacts = task.contacts.all()
            task_contacts = contacts.count()

            self.stdout.write('-' * 70)
            self.stdout.write(f'📋 Tarea: {task.title}')
            self.stdout.write(f'   Usuario: {task.user.username}')
            self.stdout.write(f'   Fecha: {task.start_datetime.strftime("%d/%m/%Y %H:%M")}')
            self.stdout.write(f'   Prioridad: {task.get_priority_display()}')
            self.stdout.write(f'   Contactos: {task_contacts}')

            if task_contacts == 0:
                self.stdout.write(self.style.WARNING('   ⚠️  Sin contactos asociados, saltando...'))
                continue

            # Enviar recordatorio a cada contacto
            for contact in contacts:
                total_contacts += 1

                if not contact.phone:
                    self.stdout.write(self.style.WARNING(
                        f'   ⚠️  {contact.name}: Sin número de teléfono'
                    ))
                    no_phone_count += 1
                    continue

                if dry_run:
                    self.stdout.write(self.style.WARNING(
                        f'   🧪 {contact.name} ({contact.phone}): Modo prueba (no enviado)'
                    ))
                    sent_count += 1
                else:
                    result = whatsapp_service.send_task_reminder(task, contact)

                    if result.get('success'):
                        method = result.get('method', 'unknown')
                        if method == 'link':
                            self.stdout.write(self.style.SUCCESS(
                                f'   ✅ {contact.name} ({contact.phone}): Enlace generado'
                            ))
                        else:
                            msg_id = result.get('message_id', 'N/A')
                            self.stdout.write(self.style.SUCCESS(
                                f'   ✅ {contact.name} ({contact.phone}): Enviado (ID: {msg_id})'
                            ))
                        sent_count += 1
                    else:
                        error = result.get('error', 'Error desconocido')
                        self.stdout.write(self.style.ERROR(
                            f'   ❌ {contact.name} ({contact.phone}): Error - {error}'
                        ))
                        error_count += 1

        # Resumen final
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('📊 RESUMEN'))
        self.stdout.write('=' * 70)
        self.stdout.write(f'📋 Tareas procesadas: {total_tasks}')
        self.stdout.write(f'👥 Contactos totales: {total_contacts}')
        self.stdout.write(self.style.SUCCESS(f'✅ Recordatorios enviados: {sent_count}'))
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f'❌ Errores: {error_count}'))
        if no_phone_count > 0:
            self.stdout.write(self.style.WARNING(f'⚠️  Sin teléfono: {no_phone_count}'))
        self.stdout.write('=' * 70)

        if dry_run:
            self.stdout.write(self.style.WARNING(
                '\n💡 Este fue un modo de prueba. Ejecuta sin --dry-run para enviar mensajes reales.'
            ))
