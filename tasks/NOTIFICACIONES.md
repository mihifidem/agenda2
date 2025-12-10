# Sistema de Notificaciones de Tareas por WhatsApp

## Descripción

Sistema automatizado que revisa todas las tareas y envía recordatorios por WhatsApp cuando faltan **10 minutos** para su inicio.

## Archivos creados

1. **`tasks/notifications.py`**: Funciones principales de notificación
2. **`tasks/management/commands/send_task_reminders.py`**: Comando Django
3. **`tasks/scheduler.py`**: Configuración de tareas periódicas

## Funciones principales

### `send_task_reminders()`

Revisa todas las tareas y envía WhatsApp si faltan 10 minutos para su inicio.

**Criterios:**
- ✅ La tarea tiene `start_datetime` definido
- ✅ Faltan 10 minutos o menos para el inicio
- ✅ La tarea no está completada ni cancelada
- ✅ El usuario tiene teléfono configurado

**Retorna:**
```python
{
    'total_checked': 5,
    'notifications_sent': 3,
    'notifications_failed': 0,
    'notifications_skipped': 2,
    'errors': []
}
```

### `send_reminder_for_task(task_id)`

Envía un recordatorio inmediato para una tarea específica (útil para pruebas).

## Uso

### Opción 1: Comando manual (recomendado para cron)

```bash
# Ejecutar revisión y envío de recordatorios
python manage.py send_task_reminders

# Modo dry-run (simula sin enviar)
python manage.py send_task_reminders --dry-run
```

### Opción 2: Desde código Python

```python
from tasks.notifications import send_task_reminders, send_reminder_for_task

# Enviar recordatorios automáticos
stats = send_task_reminders()
print(f"Enviados: {stats['notifications_sent']}")

# Enviar recordatorio manual para tarea específica
result = send_reminder_for_task(task_id=42)
if result['success']:
    print(f"Mensaje enviado: {result['message_id']}")
```

### Opción 3: Programar con Cron (Linux/Mac)

```bash
# Editar crontab
crontab -e

# Ejecutar cada 5 minutos
*/5 * * * * cd /ruta/a/agenda2 && /ruta/a/python manage.py send_task_reminders >> /var/log/task_reminders.log 2>&1
```

### Opción 4: Programar con Task Scheduler (Windows)

1. Abre "Programador de tareas"
2. Crear tarea básica
3. Desencadenador: Repetir cada 5 minutos
4. Acción: Iniciar programa
   - Programa: `C:\ruta\a\python.exe`
   - Argumentos: `manage.py send_task_reminders`
   - Iniciar en: `C:\Users\mihif\OneDrive\Desktop\agenda2`

### Opción 5: Scheduler interno con APScheduler (automático)

**Instalación:**
```bash
pip install apscheduler
```

**Activar en `tasks/apps.py`:**
```python
from django.apps import AppConfig

class TasksConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tasks'

    def ready(self):
        # Iniciar scheduler automático cada 5 minutos
        from tasks.scheduler import start_reminder_scheduler
        start_reminder_scheduler()
```

## Formato del mensaje WhatsApp

```
🔴 *RECORDATORIO DE TAREA*

📌 *Reunión con cliente*
📝 Presentar propuesta de proyecto nuevo

⏰ *Comienza en 8 minutos*

🕐 Hora: 15:30
🏷️ Categoría: Trabajo
👥 Contactos: Juan Pérez, María López
⚡ Prioridad: Alta

_Enviado desde tu Agenda Digital_
```

## Requisitos previos

### 1. Usuario con teléfono

El sistema busca el teléfono del usuario en:
- `user.profile.phone` (si existe modelo Profile)
- `user.phone` (si existe campo en User)

**Ejemplo: Agregar campo phone al User**

```python
# En accounts/models.py
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    phone = models.CharField(max_length=20, blank=True)
```

**O crear modelo Profile:**

```python
# En accounts/models.py
from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20, blank=True)
```

### 2. WhatsApp configurado

Asegúrate de tener configurado Twilio o META en `.env`:

```env
WHATSAPP_PROVIDER=twilio
TWILIO_ACCOUNT_SID=ACxxxx
TWILIO_AUTH_TOKEN=xxxxx
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

## Personalización

### Cambiar ventana de tiempo

En `tasks/notifications.py`, línea 30:

```python
# Por defecto: 10 minutos
time_window_end = now + timedelta(minutes=10)

# Cambiar a 15 minutos
time_window_end = now + timedelta(minutes=15)
```

### Modificar formato del mensaje

Edita la función `_build_reminder_message()` en `tasks/notifications.py`.

### Agregar campo de tracking

Para evitar enviar duplicados, agrega campos al modelo Task:

```python
# En tasks/models.py
class Task(models.Model):
    # ... campos existentes ...
    notification_sent = models.BooleanField(default=False)
    notification_sent_at = models.DateTimeField(null=True, blank=True)
```

Y descomenta las líneas en `send_task_reminders()`:

```python
task.notification_sent = True
task.notification_sent_at = now
task.save(update_fields=['notification_sent', 'notification_sent_at'])
```

## Testing

### Prueba manual con una tarea

```python
# En Django shell
python manage.py shell

from tasks.notifications import send_reminder_for_task

# Enviar recordatorio para tarea con ID 5
result = send_reminder_for_task(5)
print(result)
```

### Crear tarea de prueba

```python
from tasks.models import Task
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

user = User.objects.first()
now = timezone.now()

# Crear tarea que empieza en 8 minutos
task = Task.objects.create(
    user=user,
    title='Tarea de prueba',
    start_datetime=now + timedelta(minutes=8),
    end_datetime=now + timedelta(minutes=38),
    status='pending'
)

# Ejecutar recordatorios
from tasks.notifications import send_task_reminders
stats = send_task_reminders()
print(stats)
```

## Logs

Los logs se registran en el logger `tasks.notifications`:

```python
# En settings/base.py
LOGGING = {
    'version': 1,
    'handlers': {
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'task_reminders.log',
        },
    },
    'loggers': {
        'tasks.notifications': {
            'handlers': ['file'],
            'level': 'INFO',
        },
    },
}
```

## Recomendaciones de producción

1. ✅ Usar Celery + Redis para mejor escalabilidad
2. ✅ Implementar campo `notification_sent` para evitar duplicados
3. ✅ Configurar logs rotativos
4. ✅ Monitorear fallos con Sentry
5. ✅ Usar META Cloud API (más confiable que Twilio Sandbox)
6. ✅ Implementar cola de reintentos para mensajes fallidos
