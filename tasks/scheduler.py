"""
Tarea periódica para enviar recordatorios de tareas usando Celery.
Alternativa para automatizar el envío de notificaciones.
"""

# Para usar Celery, instalar: pip install celery redis
# Y configurar en settings.py

# from celery import shared_task
# from tasks.notifications import send_task_reminders
# import logging

# logger = logging.getLogger(__name__)

# @shared_task
# def check_and_send_task_reminders():
#     """
#     Tarea periódica que revisa tareas y envía recordatorios.
#     Configurar en celery.py para ejecutar cada 5 minutos.
#     """
#     logger.info("⏰ Ejecutando tarea periódica de recordatorios...")
#     stats = send_task_reminders()
#     logger.info(
#         f"✅ Recordatorios procesados: "
#         f"{stats['notifications_sent']} enviados, "
#         f"{stats['notifications_failed']} fallidos"
#     )
#     return stats


# ALTERNATIVA SIN CELERY: Usar django-crontab o APScheduler

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from django.conf import settings
from tasks.notifications import send_task_reminders
import logging

logger = logging.getLogger(__name__)

# Scheduler global
scheduler = BackgroundScheduler()


def start_reminder_scheduler():
    """
    Inicia el scheduler para enviar recordatorios cada 5 minutos.
    Llamar esta función en apps.py al iniciar Django.
    """
    if not scheduler.running:
        # Ejecutar cada 5 minutos
        scheduler.add_job(
            send_task_reminders,
            trigger=IntervalTrigger(minutes=5),
            id='task_reminders_job',
            name='Enviar recordatorios de tareas',
            replace_existing=True
        )
        scheduler.start()
        logger.info("🚀 Scheduler de recordatorios iniciado (cada 5 minutos)")


def stop_reminder_scheduler():
    """Detiene el scheduler de recordatorios."""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("⏹️ Scheduler de recordatorios detenido")


# Para activar, descomentar las siguientes líneas en tasks/apps.py:
#
# from django.apps import AppConfig
#
# class TasksConfig(AppConfig):
#     default_auto_field = 'django.db.models.BigAutoField'
#     name = 'tasks'
#
#     def ready(self):
#         # Iniciar scheduler al arrancar Django
#         from tasks.scheduler import start_reminder_scheduler
#         start_reminder_scheduler()
