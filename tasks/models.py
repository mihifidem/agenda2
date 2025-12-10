from django.db import models
from django.contrib.auth.models import User
from contacts.models import Contact


class Category(models.Model):
    """Modelo para categorías de tareas."""
    
    name = models.CharField(max_length=100, verbose_name='Nombre', unique=True)
    short_code = models.CharField(max_length=10, verbose_name='Código corto', unique=True)
    color = models.CharField(max_length=7, verbose_name='Color (Hex)', default='#3498db', help_text='Color en formato hexadecimal (ej: #3498db)')
    description = models.TextField(verbose_name='Descripción', blank=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    
    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.short_code})"


class Task(models.Model):
    """Modelo para gestionar tareas."""
    
    # Opciones de estado
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
        ('overdue', 'Vencida'),
    ]
    
    # Opciones de prioridad
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    
    # Campos básicos
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks', verbose_name='Usuario')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks', verbose_name='Categoría')
    title = models.CharField(max_length=200, verbose_name='Título')
    description = models.TextField(verbose_name='Descripción', blank=True)
    
    # Fechas y horas
    start_datetime = models.DateTimeField(verbose_name='Fecha y hora de inicio', null=True, blank=True)
    end_datetime = models.DateTimeField(verbose_name='Fecha y hora de fin', null=True, blank=True)
    
    # Estado y prioridad
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado'
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='Prioridad'
    )
    
    # Notas adicionales
    notes = models.TextField(verbose_name='Notas', blank=True)
    
    # Relación con contactos
    contacts = models.ManyToManyField(
        Contact,
        related_name='tasks',
        blank=True,
        verbose_name='Contactos relacionados'
    )
    
    # Campos de recurrencia
    RECURRENCE_CHOICES = [
        ('none', 'Sin repetición'),
        ('daily', 'Diaria'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
    ]
    
    recurrence_type = models.CharField(
        max_length=20,
        choices=RECURRENCE_CHOICES,
        default='none',
        verbose_name='Tipo de repetición'
    )
    recurrence_interval = models.PositiveIntegerField(
        default=1,
        verbose_name='Intervalo de repetición',
        help_text='Cada cuántos días/semanas/meses se repite'
    )
    recurrence_end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de fin de repetición',
        help_text='Hasta qué fecha se repetirá la tarea'
    )
    recurrence_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Número de repeticiones',
        help_text='Cuántas veces se repetirá la tarea'
    )
    parent_task = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='recurrence_instances',
        verbose_name='Tarea padre',
        help_text='Tarea original de la cual esta es una repetición'
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    
    class Meta:
        verbose_name = 'Tarea'
        verbose_name_plural = 'Tareas'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['start_datetime', 'end_datetime']),
        ]
    
    def __str__(self):
        return self.title
    
    def is_overdue(self):
        """Verifica si la tarea está vencida."""
        from django.utils import timezone
        if self.end_datetime and self.status not in ['completed', 'cancelled']:
            return timezone.now() > self.end_datetime
        return False
    
    def get_priority_display_class(self):
        """Retorna la clase CSS según la prioridad."""
        priority_classes = {
            'low': 'priority-low',
            'medium': 'priority-medium',
            'high': 'priority-high',
            'urgent': 'priority-urgent',
        }
        return priority_classes.get(self.priority, 'priority-medium')
    
    def get_status_display_class(self):
        """Retorna la clase CSS según el estado."""
        status_classes = {
            'pending': 'status-pending',
            'in_progress': 'status-in-progress',
            'completed': 'status-completed',
            'cancelled': 'status-cancelled',
        }
        return status_classes.get(self.status, 'status-pending')
    
    def is_recurring(self):
        """Verifica si la tarea es recurrente."""
        return self.recurrence_type != 'none'
    
    def create_recurrence_instances(self):
        """Crea las instancias recurrentes de la tarea."""
        from datetime import timedelta
        from dateutil.relativedelta import relativedelta
        
        if not self.is_recurring() or not self.start_datetime:
            return []
        
        instances = []
        current_date = self.start_datetime
        duration = None
        
        if self.end_datetime:
            duration = self.end_datetime - self.start_datetime
        
        # Determinar cuántas instancias crear
        max_instances = 100  # Límite de seguridad
        count = 0
        
        while True:
            # Calcular la siguiente fecha
            if self.recurrence_type == 'daily':
                current_date = current_date + timedelta(days=self.recurrence_interval)
            elif self.recurrence_type == 'weekly':
                current_date = current_date + timedelta(weeks=self.recurrence_interval)
            elif self.recurrence_type == 'monthly':
                current_date = current_date + relativedelta(months=self.recurrence_interval)
            
            count += 1
            
            # Verificar condiciones de finalización
            if self.recurrence_count and count >= self.recurrence_count:
                break
            
            if self.recurrence_end_date and current_date.date() > self.recurrence_end_date:
                break
            
            if count >= max_instances:
                break
            
            # Crear la instancia
            instance = Task(
                user=self.user,
                category=self.category,
                title=self.title,
                description=self.description,
                start_datetime=current_date,
                end_datetime=current_date + duration if duration else None,
                status='pending',
                priority=self.priority,
                notes=self.notes,
                parent_task=self,
                recurrence_type='none'  # Las instancias no son recurrentes
            )
            instance.save()
            
            # Copiar contactos
            instance.contacts.set(self.contacts.all())
            
            instances.append(instance)
        
        return instances


class Project(models.Model):
    """Modelo para proyectos."""
    
    # Opciones de estado del proyecto
    STATUS_CHOICES = [
        ('planning', 'Planificación'),
        ('active', 'Activo'),
        ('on_hold', 'En Pausa'),
        ('completed', 'Completado'),
        ('cancelled', 'Cancelado'),
    ]
    
    # Opciones de prioridad
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    
    # Campos básicos
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='projects', verbose_name='Usuario')
    name = models.CharField(max_length=200, verbose_name='Nombre del proyecto')
    description = models.TextField(verbose_name='Descripción', blank=True)
    
    # Estado y prioridad
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='planning',
        verbose_name='Estado'
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='Prioridad'
    )
    
    # Fechas
    start_date = models.DateField(verbose_name='Fecha de inicio', null=True, blank=True)
    end_date = models.DateField(verbose_name='Fecha de fin estimada', null=True, blank=True)
    completed_date = models.DateField(verbose_name='Fecha de completado', null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    
    class Meta:
        verbose_name = 'Proyecto'
        verbose_name_plural = 'Proyectos'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def get_progress_percentage(self):
        """Calcula el porcentaje de progreso del proyecto."""
        total_tasks = self.project_tasks.count()
        if total_tasks == 0:
            return 0
        completed_tasks = self.project_tasks.filter(status='completed').count()
        return int((completed_tasks / total_tasks) * 100)
    
    def get_pending_tasks_count(self):
        """Retorna el número de tareas pendientes."""
        return self.project_tasks.filter(status='pending').count()
    
    def get_completed_tasks_count(self):
        """Retorna el número de tareas completadas."""
        return self.project_tasks.filter(status='completed').count()
    
    def get_total_tasks_count(self):
        """Retorna el número total de tareas."""
        return self.project_tasks.count()


class ProjectTask(models.Model):
    """Modelo para tareas dentro de un proyecto."""
    
    # Opciones de estado
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
    ]
    
    # Opciones de prioridad
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    
    # Campos básicos
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='project_tasks', verbose_name='Proyecto')
    title = models.CharField(max_length=200, verbose_name='Título')
    description = models.TextField(verbose_name='Descripción', blank=True)
    
    # Estado y prioridad
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado'
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='Prioridad'
    )
    
    # Orden de la tarea dentro del proyecto
    order = models.IntegerField(default=0, verbose_name='Orden')
    
    # Relación con tarea del calendario (opcional)
    calendar_task = models.OneToOneField(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='project_task',
        verbose_name='Tarea del calendario'
    )
    
    # Fechas estimadas (sin hora)
    estimated_start_date = models.DateField(verbose_name='Fecha estimada de inicio', null=True, blank=True)
    estimated_end_date = models.DateField(verbose_name='Fecha estimada de fin', null=True, blank=True)
    
    # Notas
    notes = models.TextField(verbose_name='Notas', blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de completado')
    
    class Meta:
        verbose_name = 'Tarea de Proyecto'
        verbose_name_plural = 'Tareas de Proyecto'
        ordering = ['order', '-created_at']
    
    def __str__(self):
        return f"{self.project.name} - {self.title}"
    
    def is_scheduled(self):
        """Verifica si la tarea está programada en el calendario."""
        return self.calendar_task is not None
    
    def get_priority_display_class(self):
        """Retorna la clase CSS según la prioridad."""
        priority_classes = {
            'low': 'priority-low',
            'medium': 'priority-medium',
            'high': 'priority-high',
            'urgent': 'priority-urgent',
        }
        return priority_classes.get(self.priority, 'priority-medium')
    
    def get_status_display_class(self):
        """Retorna la clase CSS según el estado."""
        status_classes = {
            'pending': 'status-pending',
            'in_progress': 'status-in-progress',
            'completed': 'status-completed',
            'cancelled': 'status-cancelled',
        }
        return status_classes.get(self.status, 'status-pending')
