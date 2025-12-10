# 📅 Agenda Project

Sistema de gestión integral de tareas, contactos y calendario desarrollado con Django 5.2.4

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2.4-green.svg)](https://www.djangoproject.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

## 🌟 Características

### 📋 Gestión de Tareas
- ✅ CRUD completo de tareas
- 🔄 **Tareas recurrentes** (diarias, semanales, mensuales)
- 🎯 Prioridades (alta, media, baja)
- 📊 Estados (pendiente, en progreso, completada, cancelada)
- 🏷️ Categorías personalizables
- 👥 Asociación con múltiples contactos
- 📅 Fechas de inicio y fin

### 📆 Calendario Avanzado
- 📅 Vista mensual interactiva
- 🎨 Visualización por colores de categorías
- ⏰ **Banda temporal** que muestra ocupación horaria
- 🔍 Hover para expandir días con muchas tareas
- 📍 Marcadores horarios (8am, 12pm, 4pm, 8pm)
- 🎯 Navegación rápida entre meses

### 📇 Gestión de Contactos
- 👤 Información completa de contactos
- 🏢 Categorías (familiar, amigo, trabajo, conocido)
- 📱 Múltiples métodos de contacto
- 🖼️ Avatar personalizable
- 🔗 Vinculación con tareas

### 📁 Proyectos
- 📂 Organización de tareas en proyectos
- 📊 Estado del proyecto
- 📈 Seguimiento de progreso
- 🎯 Fechas límite

### 💬 WhatsApp Integration
- 📲 3 métodos de integración:
  - **Link**: Enlaces directos (gratuito)
  - **Twilio API**: Envío automatizado
  - **Business API**: Integración empresarial
- 🔔 Recordatorios automáticos de tareas
- 📤 Envío a múltiples contactos

### 🤖 Asistente Personal Inteligente
- 👋 Saludos personalizados por horario
- 📊 Análisis diario de tareas
- 🎯 Sugerencias inteligentes de próxima tarea
- 📈 Análisis de productividad (últimos 7 días)
- ⏰ Detección de huecos libres
- 💡 Recomendaciones personalizadas
- ✨ Frases motivacionales

### 💾 Backup & Restore
- 💾 Backup completo en JSON
- 📦 Exportación de datos
- 📥 Importación desde CSV/JSON
- ♻️ Restauración de datos

### 🐳 Dockerizado
- 📦 Configuración completa de Docker
- 🐘 PostgreSQL como base de datos
- 🚀 Listo para producción
- 🔧 Scripts automatizados

## 🛠️ Tecnologías

- **Backend**: Django 5.2.4, Python 3.13
- **Base de Datos**: SQLite (dev) / PostgreSQL (docker/prod)
- **Frontend**: HTML5, CSS3, JavaScript
- **API**: Django REST Framework 3.15.2
- **Containerización**: Docker & Docker Compose
- **Librerías**:
  - Pillow 11.0.0 (procesamiento de imágenes)
  - pandas 2.2.3 (análisis de datos)
  - openpyxl 3.1.2 (Excel)
  - python-dateutil 2.9.0 (fechas recurrentes)
  - psycopg2-binary 2.9.10 (PostgreSQL)
  - gunicorn 23.0.0 (servidor WSGI)

## 📋 Requisitos Previos

### Opción 1: Docker (Recomendado)
- [Docker Desktop](https://www.docker.com/products/docker-desktop) instalado

### Opción 2: Instalación Manual
- Python 3.13+
- pip
- PostgreSQL (opcional)

## 🚀 Instalación

### 🐳 Con Docker (Recomendado)

1. **Clonar el repositorio**
```bash
git clone https://github.com/mihifidem/agenda2.git
cd agenda2
```

2. **Configurar variables de entorno**
```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

Edita `.env` con tus valores.

3. **Iniciar con Docker**
```bash
# Windows
docker-start.bat

# Linux/Mac
docker compose up -d --build
```

4. **Acceder a la aplicación**
```
http://localhost:8000
```

**Credenciales por defecto:**
- Usuario: `admin`
- Contraseña: `admin123`

⚠️ **Cambiar en producción**

### 💻 Instalación Manual

1. **Clonar el repositorio**
```bash
git clone https://github.com/mihifidem/agenda2.git
cd agenda2
```

2. **Crear entorno virtual**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**
```bash
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac
```

5. **Aplicar migraciones**
```bash
python manage.py migrate
```

6. **Crear superusuario**
```bash
python manage.py createsuperuser
```

7. **Recolectar archivos estáticos**
```bash
python manage.py collectstatic
```

8. **Iniciar servidor**
```bash
python manage.py runserver
```

## 📖 Uso

### Tareas Recurrentes

Crear una tarea que se repita:

1. Ir a "Crear Tarea"
2. Seleccionar tipo de recurrencia (diaria/semanal/mensual)
3. Configurar intervalo (cada N días/semanas/meses)
4. Elegir fin de recurrencia:
   - Fecha específica
   - Número de repeticiones

### WhatsApp

#### Configurar método Link (Gratuito)
```env
WHATSAPP_ENABLED=True
WHATSAPP_METHOD=link
WHATSAPP_DEFAULT_COUNTRY_CODE=34
```

#### Enviar recordatorios automáticos
```bash
# Recordatorios para próximas 24 horas
python manage.py send_whatsapp_reminders

# Próximas 48 horas
python manage.py send_whatsapp_reminders --hours 48

# Modo prueba
python manage.py send_whatsapp_reminders --dry-run
```

### Asistente Personal

Acceder desde el menú: **🤖 Asistente**

Características:
- Análisis del día actual
- Sugerencia de próxima tarea basada en:
  - Prioridad
  - Fecha de vencimiento
  - Urgencia
- Estadísticas de productividad
- Huecos libres en tu agenda
- Recomendaciones personalizadas

### Backup & Restore

```bash
# Crear backup
python manage.py backup_data

# Restaurar backup
python manage.py restore_data backup_20251210.json
```

## 🐳 Docker

### Comandos útiles

```bash
# Ver logs
docker compose logs -f

# Logs solo del web
docker compose logs -f web

# Detener
docker compose down

# Reiniciar
docker compose restart

# Ejecutar comando Django
docker compose exec web python manage.py migrate

# Acceder a shell
docker compose exec web bash

# Acceder a PostgreSQL
docker compose exec db psql -U agenda_user -d agenda_db
```

### Producción

Para producción con Nginx:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

## 📁 Estructura del Proyecto

```
agenda2/
├── accounts/              # Autenticación y usuarios
├── agenda_project/        # Configuración principal
│   └── settings/         # Settings modulares (base, dev, docker)
├── assistant/            # Asistente personal inteligente
├── contacts/             # Gestión de contactos
├── media/                # Archivos subidos
├── static/               # Archivos estáticos (CSS, JS, imágenes)
├── staticfiles/          # Archivos estáticos recolectados
├── tasks/                # Tareas, proyectos, calendario
│   ├── management/      # Comandos personalizados
│   ├── assistant.py     # Lógica del asistente
│   └── whatsapp_service.py  # Servicio de WhatsApp
├── templates/            # Templates globales
├── whatsapp/             # App de WhatsApp
├── docker-compose.yml    # Configuración Docker desarrollo
├── docker-compose.prod.yml  # Configuración Docker producción
├── Dockerfile            # Imagen Docker
├── requirements.txt      # Dependencias Python
└── manage.py             # CLI de Django
```

## ⚙️ Configuración

### Variables de Entorno (.env)

```env
# Django
DEBUG=False
SECRET_KEY=tu-clave-secreta-aqui
ALLOWED_HOSTS=tudominio.com

# Base de datos
POSTGRES_DB=agenda_db
POSTGRES_USER=agenda_user
POSTGRES_PASSWORD=password-seguro

# WhatsApp
WHATSAPP_ENABLED=True
WHATSAPP_METHOD=link  # link, twilio, business_api
```

Ver `.env.example` para todas las opciones.

## 🔒 Seguridad

- ✅ `.env` en `.gitignore`
- ✅ SECRET_KEY único por entorno
- ✅ DEBUG=False en producción
- ✅ ALLOWED_HOSTS configurado
- ✅ Contraseñas hasheadas
- ✅ CSRF protection habilitado
- ✅ SQL injection protection (Django ORM)

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama (`git checkout -b feature/nueva-caracteristica`)
3. Commit cambios (`git commit -am 'Añade nueva característica'`)
4. Push a la rama (`git push origin feature/nueva-caracteristica`)
5. Abre un Pull Request

## 📝 Licencia

Este proyecto está bajo la Licencia MIT.

## 👤 Autor

**mihifidem**
- GitHub: [@mihifidem](https://github.com/mihifidem)

## 🙏 Agradecimientos

- Django Team
- Python Community
- Contributors

## 📚 Documentación Adicional

- [Guía de Tareas Recurrentes](PROYECTOS_README.md)
- [Integración WhatsApp](WHATSAPP_QUICKSTART.md)
- [Backup y Restauración](BACKUP_RESTORE_README.md)
- [Importar/Exportar Datos](IMPORTAR_EXPORTAR_README.md)
- [Docker Setup](DOCKER_README.md)

## 🐛 Reportar Bugs

Si encuentras un bug, por favor crea un [Issue](https://github.com/mihifidem/agenda2/issues) con:
- Descripción del problema
- Pasos para reproducirlo
- Comportamiento esperado
- Screenshots (si aplica)
- Versión de Python/Django

## 💡 Roadmap

- [ ] Notificaciones push
- [ ] App móvil
- [ ] Sincronización con Google Calendar
- [ ] Integración con Telegram
- [ ] Dashboard de analytics
- [ ] API REST completa
- [ ] Tests automatizados
- [ ] CI/CD pipeline

---

⭐ Si te gusta este proyecto, dale una estrella en GitHub!
