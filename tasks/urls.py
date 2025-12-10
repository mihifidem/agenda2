from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    # URLs para Category
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('categories/<int:pk>/update/', views.category_update, name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    
    # URLs para Task
    path('', views.task_list, name='task_list'),
    path('create/', views.task_create, name='task_create'),
    path('<int:pk>/', views.task_detail, name='task_detail'),
    path('<int:pk>/update/', views.task_update, name='task_update'),
    path('<int:pk>/delete/', views.task_delete, name='task_delete'),
    
    # URLs para Calendar
    path('calendar/', views.calendar_month, name='calendar_month'),
    path('calendar/week/', views.calendar_week, name='calendar_week'),
    path('calendar/day/', views.calendar_day, name='calendar_day'),
    path('day/', views.tasks_by_day, name='tasks_by_day'),
    
    # URLs para API
    path('api/move-task/<int:pk>/', views.move_task_api, name='move_task_api'),
    
    # URLs para Exportar/Importar
    path('export/excel/', views.export_tasks_excel, name='export_tasks_excel'),
    path('import/excel/', views.import_tasks_excel, name='import_tasks_excel'),
    
    # URLs para Projects
    path('projects/', views.project_list, name='project_list'),
    path('projects/create/', views.project_create, name='project_create'),
    path('projects/<int:pk>/', views.project_detail, name='project_detail'),
    path('projects/<int:pk>/update/', views.project_update, name='project_update'),
    path('projects/<int:pk>/delete/', views.project_delete, name='project_delete'),
    
    # URLs para ProjectTask
    path('projects/<int:project_pk>/tasks/create/', views.project_task_create, name='project_task_create'),
    path('project-tasks/<int:pk>/update/', views.project_task_update, name='project_task_update'),
    path('project-tasks/<int:pk>/delete/', views.project_task_delete, name='project_task_delete'),
    path('project-tasks/<int:pk>/schedule/', views.schedule_project_task, name='schedule_project_task'),
    path('project-tasks/<int:pk>/unschedule/', views.unschedule_project_task, name='unschedule_project_task'),
    
    # URLs para Importar/Exportar tareas de proyectos
    path('projects/<int:project_pk>/export/json/', views.export_project_tasks_json, name='export_project_tasks_json'),
    path('projects/<int:project_pk>/export/csv/', views.export_project_tasks_csv, name='export_project_tasks_csv'),
    path('projects/<int:project_pk>/import/', views.import_project_tasks, name='import_project_tasks'),
    
    # URLs para Sistema de Backup y Restore
    path('backup/', views.backup_dashboard, name='backup_dashboard'),
    path('backup/create/', views.create_full_backup, name='create_full_backup'),
    path('backup/restore/', views.restore_from_backup, name='restore_from_backup'),
    
    # URLs para WhatsApp
    path('<int:pk>/whatsapp/', views.send_whatsapp_task_reminder, name='send_whatsapp_task_reminder'),
    path('contacts/<int:pk>/whatsapp/', views.send_whatsapp_to_contact, name='send_whatsapp_to_contact'),
    
    # URL para Asistente Personal
    path('assistant/', views.assistant_dashboard, name='assistant_dashboard'),
]
