from django.contrib import admin
from .models import Task, Category, Project, ProjectTask


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Administrador para el modelo Category."""
    
    list_display = ['name', 'short_code', 'color', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'short_code', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Información de Categoría', {
            'fields': ('name', 'short_code', 'color', 'description')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Administrador para el modelo Task."""
    
    list_display = ['title', 'category', 'user', 'status', 'priority', 'start_datetime', 'end_datetime', 'created_at']
    list_filter = ['status', 'priority', 'category', 'created_at', 'start_datetime']
    search_fields = ['title', 'description', 'notes']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['contacts']
    date_hierarchy = 'start_datetime'
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('user', 'category', 'title', 'description')
        }),
        ('Fechas y Tiempos', {
            'fields': ('start_datetime', 'end_datetime')
        }),
        ('Estado y Prioridad', {
            'fields': ('status', 'priority')
        }),
        ('Notas y Contactos', {
            'fields': ('notes', 'contacts')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimizar consultas con prefetch_related."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'category').prefetch_related('contacts')


class ProjectTaskInline(admin.TabularInline):
    """Inline para tareas de proyecto."""
    model = ProjectTask
    extra = 1
    fields = ['title', 'status', 'priority', 'order', 'estimated_start_date', 'estimated_end_date']
    ordering = ['order']


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    """Administrador para el modelo Project."""
    
    list_display = ['name', 'user', 'status', 'priority', 'start_date', 'end_date', 'get_progress', 'created_at']
    list_filter = ['status', 'priority', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at', 'get_progress']
    date_hierarchy = 'start_date'
    inlines = [ProjectTaskInline]
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('user', 'name', 'description')
        }),
        ('Estado y Prioridad', {
            'fields': ('status', 'priority')
        }),
        ('Fechas', {
            'fields': ('start_date', 'end_date', 'completed_date')
        }),
        ('Progreso', {
            'fields': ('get_progress',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_progress(self, obj):
        """Muestra el progreso del proyecto."""
        return f"{obj.get_progress_percentage()}%"
    get_progress.short_description = 'Progreso'


@admin.register(ProjectTask)
class ProjectTaskAdmin(admin.ModelAdmin):
    """Administrador para el modelo ProjectTask."""
    
    list_display = ['title', 'project', 'status', 'priority', 'order', 'is_scheduled', 'created_at']
    list_filter = ['status', 'priority', 'project', 'created_at']
    search_fields = ['title', 'description', 'notes', 'project__name']
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('project', 'title', 'description', 'order')
        }),
        ('Estado y Prioridad', {
            'fields': ('status', 'priority')
        }),
        ('Fechas Estimadas', {
            'fields': ('estimated_start_date', 'estimated_end_date')
        }),
        ('Programación en Calendario', {
            'fields': ('calendar_task',),
            'description': 'Vincula esta tarea con una tarea del calendario para programarla'
        }),
        ('Notas', {
            'fields': ('notes',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimizar consultas."""
        qs = super().get_queryset(request)
        return qs.select_related('project', 'calendar_task')
