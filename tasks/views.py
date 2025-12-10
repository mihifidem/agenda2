from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from datetime import datetime
from .models import Category, Task
from .forms import CategoryForm, TaskForm
from .utils_calendar import (
    get_month_calendar, 
    get_week_calendar,
    get_day_calendar,
    get_tasks_by_month,
    get_tasks_by_week,
    get_tasks_by_day,
    get_next_month,
    get_previous_month,
    group_tasks_by_day,
    get_time_slots
)
from .utils_overdue import check_and_update_overdue_tasks, get_tasks_summary
from datetime import timedelta


# ===== VISTAS CRUD PARA CATEGORY =====

@login_required
def category_list(request):
    """Lista todas las categorías."""
    categories = Category.objects.all().order_by('name')
    return render(request, 'tasks/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    """Crea una nueva categoría."""
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Categoría "{category.name}" creada exitosamente.')
            return redirect('tasks:category_list')
    else:
        form = CategoryForm()
    
    return render(request, 'tasks/category_form.html', {'form': form, 'action': 'Crear'})


@login_required
def category_update(request, pk):
    """Actualiza una categoría existente."""
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Categoría "{category.name}" actualizada exitosamente.')
            return redirect('tasks:category_list')
    else:
        form = CategoryForm(instance=category)
    
    return render(request, 'tasks/category_form.html', {
        'form': form, 
        'action': 'Actualizar',
        'category': category
    })


@login_required
def category_delete(request, pk):
    """Elimina una categoría."""
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        category_name = category.name
        category.delete()
        messages.success(request, f'Categoría "{category_name}" eliminada exitosamente.')
        return redirect('tasks:category_list')
    
    return render(request, 'tasks/category_confirm_delete.html', {'category': category})


# ===== VISTAS CRUD PARA TASK =====

@login_required
def task_list(request):
    """Lista todas las tareas del usuario con filtros."""
    # Actualizar tareas vencidas antes de mostrar la lista
    check_and_update_overdue_tasks(request.user)
    
    # Base queryset
    tasks = Task.objects.filter(user=request.user).select_related('category', 'user').prefetch_related('contacts')
    
    # Obtener parámetros de filtro
    category_filter = request.GET.get('category')
    status_filter = request.GET.get('status')
    priority_filter = request.GET.get('priority')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    search_query = request.GET.get('q')
    
    # Aplicar filtros
    if category_filter:
        tasks = tasks.filter(category_id=category_filter)
    
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    
    if date_from:
        from django.utils.dateparse import parse_date
        parsed_date = parse_date(date_from)
        if parsed_date:
            tasks = tasks.filter(start_datetime__date__gte=parsed_date)
    
    if date_to:
        from django.utils.dateparse import parse_date
        parsed_date = parse_date(date_to)
        if parsed_date:
            tasks = tasks.filter(start_datetime__date__lte=parsed_date)
    
    if search_query:
        from django.db.models import Q
        tasks = tasks.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(notes__icontains=search_query)
        )
    
    # Ordenar
    tasks = tasks.order_by('-created_at')
    
    # Obtener resumen de tareas
    summary = get_tasks_summary(request.user)
    
    # Obtener todas las categorías para el filtro
    categories = Category.objects.all().order_by('name')
    
    context = {
        'tasks': tasks,
        'summary': summary,
        'categories': categories,
        'category_filter': category_filter,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search_query': search_query,
    }
    
    return render(request, 'tasks/task_list.html', context)


@login_required
def task_create(request):
    """Crea una nueva tarea."""
    # Actualizar tareas vencidas antes de mostrar el formulario
    check_and_update_overdue_tasks(request.user)
    if request.method == 'POST':
        print("=== DEBUG: POST recibido ===")
        print(f"POST data: {request.POST}")
        form = TaskForm(request.POST, user=request.user)
        print(f"Form is valid: {form.is_valid()}")
        if not form.is_valid():
            print(f"Form errors: {form.errors}")
            messages.error(request, f'Error al crear la tarea: {form.errors}')
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            form.save_m2m()  # Guardar relaciones ManyToMany
            print(f"Tarea guardada: {task.id} - {task.title}")
            
            # Crear instancias recurrentes si es necesario
            if task.is_recurring():
                instances = task.create_recurrence_instances()
                if instances:
                    messages.success(request, f'Tarea "{task.title}" creada con {len(instances)} repeticiones.')
                else:
                    messages.success(request, f'Tarea "{task.title}" creada exitosamente.')
            else:
                messages.success(request, f'Tarea "{task.title}" creada exitosamente.')
            return redirect('tasks:task_list')
    else:
        form = TaskForm(user=request.user)
    
    return render(request, 'tasks/task_form.html', {'form': form, 'action': 'Crear'})


@login_required
def task_update(request, pk):
    """Actualiza una tarea existente."""
    # Actualizar tareas vencidas antes de mostrar el formulario
    check_and_update_overdue_tasks(request.user)
    task = get_object_or_404(Task, pk=pk, user=request.user)
    
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            task = form.save()
            messages.success(request, f'Tarea "{task.title}" actualizada exitosamente.')
            return redirect('tasks:task_list')
    else:
        form = TaskForm(instance=task, user=request.user)
    
    return render(request, 'tasks/task_form.html', {
        'form': form, 
        'action': 'Actualizar',
        'task': task
    })


@login_required
def task_delete(request, pk):
    """Elimina una tarea."""
    # Actualizar tareas vencidas antes de procesar la eliminación
    check_and_update_overdue_tasks(request.user)
    task = get_object_or_404(Task, pk=pk, user=request.user)
    
    if request.method == 'POST':
        task_title = task.title
        task.delete()
        messages.success(request, f'Tarea "{task_title}" eliminada exitosamente.')
        return redirect('tasks:task_list')
    
    return render(request, 'tasks/task_confirm_delete.html', {'task': task})


@login_required
def task_detail(request, pk):
    """Muestra los detalles de una tarea."""
    # Actualizar tareas vencidas antes de mostrar el detalle
    check_and_update_overdue_tasks(request.user)
    task = get_object_or_404(Task, pk=pk, user=request.user)
    return render(request, 'tasks/task_detail.html', {'task': task})


# ===== VISTAS DE CALENDARIO =====

@login_required
def calendar_month(request):
    """Vista de calendario mensual con tareas."""
    # Obtener año y mes de los parámetros GET o usar el mes actual
    now = datetime.now()
    # Actualizar tareas vencidas antes de mostrar el calendario
    check_and_update_overdue_tasks(request.user)
    
    year = int(request.GET.get('year', now.year))
    month = int(request.GET.get('month', now.month))
    
    # Validar mes y año
    if month < 1 or month > 12:
        month = now.month
        year = now.year
    
    # Generar calendario del mes
    calendar_data = get_month_calendar(year, month)
    
    # Obtener tareas del usuario para este mes
    tasks_queryset = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts')
    month_tasks = get_tasks_by_month(tasks_queryset, year, month)
    
    # Agrupar tareas por día
    tasks_by_day = group_tasks_by_day(month_tasks)
    
    # Calcular mes anterior y siguiente
    prev_year, prev_month = get_previous_month(year, month)
    next_year, next_month = get_next_month(year, month)
    
    # Crear matriz del calendario con tareas
    calendar_with_tasks = []
    for week in calendar_data['calendar']:
        week_data = []
        for day in week:
            if day == 0:
                # Día vacío (pertenece a otro mes)
                week_data.append({
                    'day': None,
                    'date': None,
                    'tasks': [],
                    'is_today': False,
                    'is_other_month': True,
                })
            else:
                # Crear objeto de fecha para este día
                day_date = datetime(year, month, day).date()
                
                # Verificar si es hoy
                is_today = day_date == now.date()
                
                # Obtener tareas de este día
                day_tasks = tasks_by_day.get(day_date, [])
                
                week_data.append({
                    'day': day,
                    'date': day_date,
                    'tasks': day_tasks,
                    'task_count': len(day_tasks),
                    'is_today': is_today,
                    'is_other_month': False,
                })
        calendar_with_tasks.append(week_data)
    
    # Estadísticas del mes
    total_tasks = month_tasks.count()
    pending_tasks = month_tasks.filter(status='pending').count()
    completed_tasks = month_tasks.filter(status='completed').count()
    in_progress_tasks = month_tasks.filter(status='in_progress').count()
    overdue_tasks = month_tasks.filter(status='overdue').count()
    
    context = {
        'calendar': calendar_with_tasks,
        'year': year,
        'month': month,
        'month_name': calendar_data['month_name'],
        'weekdays': calendar_data['weekdays'],
        'prev_year': prev_year,
        'prev_month': prev_month,
        'next_year': next_year,
        'next_month': next_month,
        'is_current_month': (year == now.year and month == now.month),
        'today': now.date(),
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'completed_tasks': completed_tasks,
        'in_progress_tasks': in_progress_tasks,
        'overdue_tasks': overdue_tasks,
    }
    
    return render(request, 'tasks/calendar_month.html', context)


@login_required
def calendar_week(request):
    """Vista de calendario semanal con tareas."""
    # Verificar y actualizar tareas vencidas
    check_and_update_overdue_tasks(request.user)
    
    # Obtener fecha de referencia de los parámetros GET o usar la fecha actual
    now = datetime.now()
    date_str = request.GET.get('date')
    
    if date_str:
        try:
            reference_date = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            reference_date = now
    else:
        reference_date = now
    
    # Generar calendario de la semana
    week_data = get_week_calendar(reference_date)
    
    # Obtener tareas del usuario para esta semana
    tasks_queryset = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts')
    week_tasks = get_tasks_by_week(tasks_queryset, reference_date)
    
    # Agrupar tareas por día
    tasks_by_day = group_tasks_by_day(week_tasks)
    
    # Calcular semana anterior y siguiente
    previous_week_date = week_data['monday'] - timedelta(days=7)
    next_week_date = week_data['monday'] + timedelta(days=7)
    
    # Agregar tareas a cada día de la semana
    for day in week_data['week_days']:
        day['tasks'] = tasks_by_day.get(day['date'].date(), [])
        day['task_count'] = len(day['tasks'])
    
    # Estadísticas de la semana
    total_tasks = week_tasks.count()
    pending_tasks = week_tasks.filter(status='pending').count()
    completed_tasks = week_tasks.filter(status='completed').count()
    in_progress_tasks = week_tasks.filter(status='in_progress').count()
    overdue_tasks = week_tasks.filter(status='overdue').count()
    
    # Verificar si es la semana actual
    current_week_monday = now - timedelta(days=now.weekday())
    is_current_week = week_data['monday'].date() == current_week_monday.date()
    
    context = {
        'week_data': week_data,
        'week_days': week_data['week_days'],
        'monday': week_data['monday'],
        'sunday': week_data['sunday'],
        'month_name': week_data['month_name'],
        'week_of_year': week_data['week_of_year'],
        'previous_week_date': previous_week_date.strftime('%Y-%m-%d'),
        'next_week_date': next_week_date.strftime('%Y-%m-%d'),
        'is_current_week': is_current_week,
        'today': now.date(),
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'completed_tasks': completed_tasks,
        'in_progress_tasks': in_progress_tasks,
        'overdue_tasks': overdue_tasks,
    }
    
    return render(request, 'tasks/calendar_week.html', context)


@login_required
def calendar_day(request):
    """Vista de calendario diario con tareas."""
    # Verificar y actualizar tareas vencidas
    check_and_update_overdue_tasks(request.user)
    
    # Obtener fecha de referencia de los parámetros GET o usar la fecha actual
    now = datetime.now()
    date_str = request.GET.get('date')
    
    if date_str:
        try:
            reference_date = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            reference_date = now
    else:
        reference_date = now
    
    # Generar información del día
    day_data = get_day_calendar(reference_date)
    
    # Obtener tareas del usuario para este día
    tasks_queryset = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts')
    day_tasks = get_tasks_by_day(tasks_queryset, reference_date)
    
    # Ordenar tareas por hora de inicio
    day_tasks_ordered = day_tasks.order_by('start_datetime')
    
    # Calcular día anterior y siguiente
    previous_day = reference_date - timedelta(days=1)
    next_day = reference_date + timedelta(days=1)
    
    # Generar ranuras de tiempo (de 6 AM a 10 PM en intervalos de 1 hora)
    time_slots = get_time_slots(start_hour=6, end_hour=22, interval_minutes=60)
    
    # Organizar tareas por ranura de tiempo
    tasks_by_time = {}
    tasks_without_time = []
    
    for task in day_tasks_ordered:
        if task.start_datetime:
            hour = task.start_datetime.hour
            if hour not in tasks_by_time:
                tasks_by_time[hour] = []
            tasks_by_time[hour].append(task)
        else:
            tasks_without_time.append(task)
    
    # Agregar tareas a cada ranura de tiempo
    for slot in time_slots:
        slot['tasks'] = tasks_by_time.get(slot['hour'], [])
    
    # Estadísticas del día
    total_tasks = day_tasks.count()
    pending_tasks = day_tasks.filter(status='pending').count()
    completed_tasks = day_tasks.filter(status='completed').count()
    in_progress_tasks = day_tasks.filter(status='in_progress').count()
    overdue_tasks = day_tasks.filter(status='overdue').count()
    
    # Verificar si es el día actual
    is_today = reference_date.date() == now.date()
    
    context = {
        'day_data': day_data,
        'date': reference_date,
        'full_date': day_data['full_date'],
        'day_name': day_data['day_name'],
        'is_today': is_today,
        'is_weekend': day_data['is_weekend'],
        'previous_day': previous_day.strftime('%Y-%m-%d'),
        'next_day': next_day.strftime('%Y-%m-%d'),
        'time_slots': time_slots,
        'tasks_without_time': tasks_without_time,
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'completed_tasks': completed_tasks,
        'in_progress_tasks': in_progress_tasks,
        'overdue_tasks': overdue_tasks,
        'today': now.date(),
    }
    
    return render(request, 'tasks/calendar_day.html', context)


@login_required
def tasks_by_day(request):
    """Vista de lista de tareas por día específico."""
    # Verificar y actualizar tareas vencidas
    check_and_update_overdue_tasks(request.user)
    
    # Obtener fecha de referencia de los parámetros GET o usar la fecha actual
    now = datetime.now()
    date_str = request.GET.get('date')
    
    if date_str:
        try:
            reference_date = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            reference_date = now
    else:
        reference_date = now
    
    # Obtener tareas del usuario para este día
    tasks_queryset = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts')
    day_tasks = get_tasks_by_day(tasks_queryset, reference_date)
    
    # Ordenar tareas por hora de inicio (las que tienen hora primero)
    # Separar tareas con y sin hora, luego combinar
    tasks_with_time = []
    tasks_without_time = []
    
    for task in day_tasks:
        if task.start_datetime:
            tasks_with_time.append(task)
        else:
            tasks_without_time.append(task)
    
    # Ordenar las tareas con hora por start_datetime
    tasks_with_time.sort(key=lambda x: x.start_datetime)
    
    # Combinar: primero las que tienen hora, luego las que no
    day_tasks_ordered = tasks_with_time + tasks_without_time
    
    # Calcular día anterior y siguiente
    previous_day = reference_date - timedelta(days=1)
    next_day = reference_date + timedelta(days=1)
    
    # Información del día
    day_name = reference_date.strftime('%A')
    full_date = reference_date.strftime('%d de %B de %Y')
    is_today = reference_date.date() == now.date()
    is_weekend = reference_date.weekday() >= 5
    
    # Estadísticas del día
    total_tasks = day_tasks.count()
    pending_tasks = day_tasks.filter(status='pending').count()
    completed_tasks = day_tasks.filter(status='completed').count()
    in_progress_tasks = day_tasks.filter(status='in_progress').count()
    overdue_tasks = day_tasks.filter(status='overdue').count()
    
    # Obtener todas las categorías para el filtro
    categories = Category.objects.all().order_by('name')
    
    context = {
        'tasks': day_tasks_ordered,
        'date': reference_date,
        'full_date': full_date,
        'day_name': day_name,
        'is_today': is_today,
        'is_weekend': is_weekend,
        'previous_day': previous_day.strftime('%Y-%m-%d'),
        'next_day': next_day.strftime('%Y-%m-%d'),
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'completed_tasks': completed_tasks,
        'in_progress_tasks': in_progress_tasks,
        'overdue_tasks': overdue_tasks,
        'today': now.date(),
        'categories': categories,
    }
    
    return render(request, 'tasks/tasks_by_day.html', context)


# ===== API PARA MOVER TAREAS =====

from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json
from django.utils import timezone

@login_required
@require_POST
def move_task_api(request, pk):
    """API para mover una tarea a otra fecha mediante drag & drop."""
    try:
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        # Parsear datos JSON
        data = json.loads(request.body)
        new_date_str = data.get('new_date')
        
        if not new_date_str:
            return JsonResponse({'success': False, 'error': 'Fecha no proporcionada'}, status=400)
        
        # Parsear la nueva fecha
        new_date = datetime.strptime(new_date_str, '%Y-%m-%d').date()
        
        # Guardar información de hora original
        old_start = task.start_datetime
        old_end = task.end_datetime
        
        # Actualizar la fecha manteniendo la hora
        if old_start:
            task.start_datetime = timezone.make_aware(
                datetime.combine(new_date, old_start.time())
            )
        
        if old_end:
            # Calcular la diferencia de tiempo entre inicio y fin
            if old_start and old_end:
                duration = old_end - old_start
                task.end_datetime = task.start_datetime + duration
            else:
                task.end_datetime = timezone.make_aware(
                    datetime.combine(new_date, old_end.time())
                )
        
        task.save()
        
        return JsonResponse({
            'success': True,
            'task_id': task.pk,
            'new_date': new_date_str,
            'new_start': task.start_datetime.strftime('%Y-%m-%d %H:%M') if task.start_datetime else None,
            'new_end': task.end_datetime.strftime('%Y-%m-%d %H:%M') if task.end_datetime else None,
        })
        
    except ValueError as e:
        return JsonResponse({'success': False, 'error': f'Formato de fecha inválido: {str(e)}'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ===== EXPORTAR E IMPORTAR TAREAS EN EXCEL =====

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from io import BytesIO

@login_required
def export_tasks_excel(request):
    """Exporta todas las tareas del usuario a un archivo Excel."""
    # Obtener todas las tareas del usuario
    tasks = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts').order_by('-created_at')
    
    # Crear un nuevo libro de Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "Tareas"
    
    # Definir estilos
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    border_style = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Encabezados
    headers = [
        'ID', 'Título', 'Descripción', 'Categoría', 'Estado', 'Prioridad',
        'Fecha Inicio', 'Hora Inicio', 'Fecha Fin', 'Hora Fin',
        'Contactos', 'Notas', 'Creado', 'Actualizado'
    ]
    
    # Escribir encabezados
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = border_style
    
    # Escribir datos
    for row_num, task in enumerate(tasks, 2):
        # ID
        ws.cell(row=row_num, column=1, value=task.pk)
        
        # Título
        ws.cell(row=row_num, column=2, value=task.title)
        
        # Descripción
        ws.cell(row=row_num, column=3, value=task.description or '')
        
        # Categoría
        ws.cell(row=row_num, column=4, value=task.category.name if task.category else '')
        
        # Estado
        ws.cell(row=row_num, column=5, value=task.get_status_display())
        
        # Prioridad
        ws.cell(row=row_num, column=6, value=task.get_priority_display())
        
        # Fecha Inicio
        ws.cell(row=row_num, column=7, value=task.start_datetime.strftime('%d/%m/%Y') if task.start_datetime else '')
        
        # Hora Inicio
        ws.cell(row=row_num, column=8, value=task.start_datetime.strftime('%H:%M') if task.start_datetime else '')
        
        # Fecha Fin
        ws.cell(row=row_num, column=9, value=task.end_datetime.strftime('%d/%m/%Y') if task.end_datetime else '')
        
        # Hora Fin
        ws.cell(row=row_num, column=10, value=task.end_datetime.strftime('%H:%M') if task.end_datetime else '')
        
        # Contactos
        contacts = ', '.join([contact.name for contact in task.contacts.all()])
        ws.cell(row=row_num, column=11, value=contacts)
        
        # Notas
        ws.cell(row=row_num, column=12, value=task.notes or '')
        
        # Creado
        ws.cell(row=row_num, column=13, value=task.created_at.strftime('%d/%m/%Y %H:%M'))
        
        # Actualizado
        ws.cell(row=row_num, column=14, value=task.updated_at.strftime('%d/%m/%Y %H:%M'))
        
        # Aplicar bordes a todas las celdas
        for col_num in range(1, len(headers) + 1):
            ws.cell(row=row_num, column=col_num).border = border_style
    
    # Ajustar ancho de columnas
    column_widths = [8, 30, 40, 20, 15, 15, 15, 12, 15, 12, 30, 40, 20, 20]
    for col_num, width in enumerate(column_widths, 1):
        ws.column_dimensions[get_column_letter(col_num)].width = width
    
    # Preparar respuesta HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f'tareas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    wb.save(response)
    messages.success(request, f'Se exportaron {tasks.count()} tareas correctamente.')
    
    return response


@login_required
def import_tasks_excel(request):
    """Importa tareas desde un archivo Excel."""
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        
        try:
            # Leer el archivo Excel
            df = pd.read_excel(excel_file, sheet_name=0)
            
            # Validar columnas requeridas
            required_columns = ['Título', 'Categoría', 'Estado', 'Prioridad']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                messages.error(request, f'Faltan columnas requeridas: {", ".join(missing_columns)}')
                return redirect('tasks:task_list')
            
            imported_count = 0
            errors = []
            
            # Procesar cada fila
            for index, row in df.iterrows():
                try:
                    # Validar título
                    title = str(row.get('Título', '')).strip()
                    if not title or title == 'nan':
                        errors.append(f'Fila {index + 2}: Título vacío')
                        continue
                    
                    # Obtener o crear categoría
                    category = None
                    category_name = str(row.get('Categoría', '')).strip()
                    if category_name and category_name != 'nan':
                        category, _ = Category.objects.get_or_create(
                            name=category_name,
                            defaults={'color': '#3498db', 'short_code': category_name[:3].upper()}
                        )
                    
                    # Mapear estado
                    status_map = {
                        'Pendiente': 'pending',
                        'En Progreso': 'in_progress',
                        'Completada': 'completed',
                        'Cancelada': 'cancelled',
                        'Vencida': 'overdue',
                    }
                    status_value = str(row.get('Estado', 'Pendiente')).strip()
                    status = status_map.get(status_value, 'pending')
                    
                    # Mapear prioridad
                    priority_map = {
                        'Baja': 'low',
                        'Media': 'medium',
                        'Alta': 'high',
                        'Urgente': 'urgent',
                    }
                    priority_value = str(row.get('Prioridad', 'Media')).strip()
                    priority = priority_map.get(priority_value, 'medium')
                    
                    # Procesar fechas
                    start_datetime = None
                    end_datetime = None
                    
                    try:
                        fecha_inicio = row.get('Fecha Inicio')
                        hora_inicio = row.get('Hora Inicio')
                        
                        if pd.notna(fecha_inicio):
                            if isinstance(fecha_inicio, datetime):
                                fecha_inicio = fecha_inicio.date()
                            
                            if pd.notna(hora_inicio):
                                if isinstance(hora_inicio, str):
                                    hora_inicio = datetime.strptime(hora_inicio, '%H:%M').time()
                                elif isinstance(hora_inicio, datetime):
                                    hora_inicio = hora_inicio.time()
                            else:
                                hora_inicio = datetime.min.time()
                            
                            start_datetime = timezone.make_aware(
                                datetime.combine(fecha_inicio, hora_inicio)
                            )
                    except Exception as e:
                        pass
                    
                    try:
                        fecha_fin = row.get('Fecha Fin')
                        hora_fin = row.get('Hora Fin')
                        
                        if pd.notna(fecha_fin):
                            if isinstance(fecha_fin, datetime):
                                fecha_fin = fecha_fin.date()
                            
                            if pd.notna(hora_fin):
                                if isinstance(hora_fin, str):
                                    hora_fin = datetime.strptime(hora_fin, '%H:%M').time()
                                elif isinstance(hora_fin, datetime):
                                    hora_fin = hora_fin.time()
                            else:
                                hora_fin = datetime.max.time().replace(microsecond=0)
                            
                            end_datetime = timezone.make_aware(
                                datetime.combine(fecha_fin, hora_fin)
                            )
                    except Exception as e:
                        pass
                    
                    # Crear tarea
                    task = Task.objects.create(
                        user=request.user,
                        title=title,
                        description=str(row.get('Descripción', '')).strip() if pd.notna(row.get('Descripción')) else '',
                        category=category,
                        status=status,
                        priority=priority,
                        start_datetime=start_datetime,
                        end_datetime=end_datetime,
                        notes=str(row.get('Notas', '')).strip() if pd.notna(row.get('Notas')) else '',
                    )
                    
                    imported_count += 1
                    
                except Exception as e:
                    errors.append(f'Fila {index + 2}: {str(e)}')
            
            # Mensajes de resultado
            if imported_count > 0:
                messages.success(request, f'Se importaron {imported_count} tareas correctamente.')
            
            if errors:
                error_msg = f'Errores encontrados: {len(errors)}. '
                if len(errors) <= 5:
                    error_msg += ' | '.join(errors)
                else:
                    error_msg += ' | '.join(errors[:5]) + f' ... y {len(errors) - 5} más.'
                messages.warning(request, error_msg)
            
            return redirect('tasks:task_list')
            
        except Exception as e:
            messages.error(request, f'Error al procesar el archivo: {str(e)}')
            return redirect('tasks:task_list')
    
    return render(request, 'tasks/import_tasks.html')


# ===== VISTAS DE PROYECTOS =====

from .models import Project, ProjectTask
from .forms import ProjectForm, ProjectTaskForm, ScheduleProjectTaskForm


@login_required
def project_list(request):
    """Vista para listar todos los proyectos del usuario."""
    projects = Project.objects.filter(user=request.user).order_by('-created_at')
    
    # Estadísticas generales
    total_projects = projects.count()
    active_projects = projects.filter(status='active').count()
    completed_projects = projects.filter(status='completed').count()
    planning_projects = projects.filter(status='planning').count()
    
    context = {
        'projects': projects,
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'planning_projects': planning_projects,
    }
    
    return render(request, 'projects/project_list.html', context)


@login_required
def project_detail(request, pk):
    """Vista para ver los detalles de un proyecto."""
    project = get_object_or_404(Project, pk=pk, user=request.user)
    project_tasks = project.project_tasks.all().order_by('order', '-created_at')
    
    # Estadísticas del proyecto
    total_tasks = project_tasks.count()
    pending_tasks = project_tasks.filter(status='pending').count()
    in_progress_tasks = project_tasks.filter(status='in_progress').count()
    completed_tasks = project_tasks.filter(status='completed').count()
    scheduled_tasks = project_tasks.filter(calendar_task__isnull=False).count()
    
    context = {
        'project': project,
        'project_tasks': project_tasks,
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'scheduled_tasks': scheduled_tasks,
    }
    
    return render(request, 'projects/project_detail.html', context)


@login_required
def project_create(request):
    """Vista para crear un nuevo proyecto."""
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.user = request.user
            project.save()
            messages.success(request, f'Proyecto "{project.name}" creado correctamente.')
            return redirect('tasks:project_detail', pk=project.pk)
    else:
        form = ProjectForm()
    
    return render(request, 'projects/project_form.html', {'form': form, 'action': 'Crear'})


@login_required
def project_update(request, pk):
    """Vista para editar un proyecto."""
    project = get_object_or_404(Project, pk=pk, user=request.user)
    
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, f'Proyecto "{project.name}" actualizado correctamente.')
            return redirect('tasks:project_detail', pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    
    return render(request, 'projects/project_form.html', {
        'form': form,
        'project': project,
        'action': 'Editar'
    })


@login_required
def project_delete(request, pk):
    """Vista para eliminar un proyecto."""
    project = get_object_or_404(Project, pk=pk, user=request.user)
    
    if request.method == 'POST':
        project_name = project.name
        project.delete()
        messages.success(request, f'Proyecto "{project_name}" eliminado correctamente.')
        return redirect('tasks:project_list')
    
    return render(request, 'projects/project_delete.html', {'project': project})


@login_required
def project_task_create(request, project_pk):
    """Vista para crear una nueva tarea en un proyecto."""
    project = get_object_or_404(Project, pk=project_pk, user=request.user)
    
    if request.method == 'POST':
        form = ProjectTaskForm(request.POST)
        if form.is_valid():
            project_task = form.save(commit=False)
            project_task.project = project
            project_task.save()
            messages.success(request, f'Tarea "{project_task.title}" agregada al proyecto.')
            return redirect('tasks:project_detail', pk=project.pk)
    else:
        # Obtener el siguiente número de orden
        last_order = project.project_tasks.aggregate(models.Max('order'))['order__max'] or -1
        form = ProjectTaskForm(initial={'order': last_order + 1})
    
    return render(request, 'projects/project_task_form.html', {
        'form': form,
        'project': project,
        'action': 'Crear'
    })


@login_required
def project_task_update(request, pk):
    """Vista para editar una tarea de proyecto."""
    project_task = get_object_or_404(ProjectTask, pk=pk, project__user=request.user)
    project = project_task.project
    
    if request.method == 'POST':
        form = ProjectTaskForm(request.POST, instance=project_task)
        if form.is_valid():
            form.save()
            messages.success(request, f'Tarea "{project_task.title}" actualizada correctamente.')
            return redirect('tasks:project_detail', pk=project.pk)
    else:
        form = ProjectTaskForm(instance=project_task)
    
    return render(request, 'projects/project_task_form.html', {
        'form': form,
        'project': project,
        'project_task': project_task,
        'action': 'Editar'
    })


@login_required
def project_task_delete(request, pk):
    """Vista para eliminar una tarea de proyecto."""
    project_task = get_object_or_404(ProjectTask, pk=pk, project__user=request.user)
    project = project_task.project
    
    if request.method == 'POST':
        task_title = project_task.title
        # Si está programada en el calendario, también eliminar la tarea del calendario
        if project_task.calendar_task:
            project_task.calendar_task.delete()
        project_task.delete()
        messages.success(request, f'Tarea "{task_title}" eliminada correctamente.')
        return redirect('tasks:project_detail', pk=project.pk)
    
    return render(request, 'projects/project_task_delete.html', {
        'project_task': project_task,
        'project': project
    })


@login_required
def schedule_project_task(request, pk):
    """Vista para programar una tarea de proyecto en el calendario."""
    project_task = get_object_or_404(ProjectTask, pk=pk, project__user=request.user)
    project = project_task.project
    
    # Si ya está programada, redirigir a editar la tarea del calendario
    if project_task.calendar_task:
        messages.info(request, 'Esta tarea ya está programada en el calendario. Editando...')
        return redirect('tasks:task_update', pk=project_task.calendar_task.pk)
    
    if request.method == 'POST':
        form = ScheduleProjectTaskForm(request.POST)
        if form.is_valid():
            # Crear la tarea en el calendario
            calendar_task = form.save(commit=False)
            calendar_task.user = request.user
            calendar_task.title = project_task.title
            calendar_task.description = project_task.description
            calendar_task.status = project_task.status
            calendar_task.priority = project_task.priority
            calendar_task.save()
            
            # Agregar contactos si se seleccionaron
            if form.cleaned_data.get('contacts'):
                calendar_task.contacts.set(form.cleaned_data['contacts'])
            
            # Vincular la tarea de proyecto con la tarea del calendario
            project_task.calendar_task = calendar_task
            project_task.save()
            
            messages.success(request, f'Tarea "{project_task.title}" programada en el calendario.')
            return redirect('tasks:project_detail', pk=project.pk)
    else:
        # Pre-rellenar el formulario con datos de la tarea de proyecto
        initial_data = {}
        if project_task.estimated_start_date:
            initial_data['start_datetime'] = timezone.make_aware(
                datetime.combine(project_task.estimated_start_date, datetime.min.time())
            )
        if project_task.estimated_end_date:
            initial_data['end_datetime'] = timezone.make_aware(
                datetime.combine(project_task.estimated_end_date, datetime.max.time().replace(microsecond=0))
            )
        initial_data['notes'] = project_task.notes
        
        form = ScheduleProjectTaskForm(initial=initial_data)
    
    context = {
        'form': form,
        'project_task': project_task,
        'project': project,
    }
    
    return render(request, 'projects/schedule_project_task.html', context)


@login_required
def unschedule_project_task(request, pk):
    """Vista para desprogramar una tarea de proyecto del calendario."""
    project_task = get_object_or_404(ProjectTask, pk=pk, project__user=request.user)
    
    if request.method == 'POST':
        if project_task.calendar_task:
            calendar_task = project_task.calendar_task
            project_task.calendar_task = None
            project_task.save()
            calendar_task.delete()
            messages.success(request, f'Tarea "{project_task.title}" desprogramada del calendario.')
        else:
            messages.warning(request, 'Esta tarea no está programada en el calendario.')
        
        return redirect('tasks:project_detail', pk=project_task.project.pk)
    
    return render(request, 'projects/unschedule_project_task.html', {
        'project_task': project_task,
        'project': project_task.project
    })


# ========== IMPORTAR/EXPORTAR TAREAS DE PROYECTOS ==========

@login_required
def export_project_tasks_json(request, project_pk):
    """Exportar tareas de un proyecto a formato JSON."""
    import json
    from django.http import JsonResponse
    
    project = get_object_or_404(Project, pk=project_pk, user=request.user)
    tasks = project.project_tasks.all().order_by('order')
    
    tasks_data = []
    for task in tasks:
        task_data = {
            'title': task.title,
            'description': task.description,
            'status': task.status,
            'priority': task.priority,
            'order': task.order,
            'estimated_start_date': task.estimated_start_date.isoformat() if task.estimated_start_date else None,
            'estimated_end_date': task.estimated_end_date.isoformat() if task.estimated_end_date else None,
            'notes': task.notes,
            'is_scheduled': task.is_scheduled(),
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
        }
        tasks_data.append(task_data)
    
    export_data = {
        'project_name': project.name,
        'project_description': project.description,
        'export_date': timezone.now().isoformat(),
        'total_tasks': len(tasks_data),
        'tasks': tasks_data
    }
    
    response = JsonResponse(export_data, json_dumps_params={'indent': 2, 'ensure_ascii': False})
    response['Content-Disposition'] = f'attachment; filename="proyecto_{project.pk}_tareas.json"'
    
    messages.success(request, f'Tareas del proyecto "{project.name}" exportadas correctamente.')
    return response


@login_required
def export_project_tasks_csv(request, project_pk):
    """Exportar tareas de un proyecto a formato CSV."""
    import csv
    from django.http import HttpResponse
    
    project = get_object_or_404(Project, pk=project_pk, user=request.user)
    tasks = project.project_tasks.all().order_by('order')
    
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="proyecto_{project.pk}_tareas.csv"'
    response.write('\ufeff')  # BOM para UTF-8
    
    writer = csv.writer(response)
    writer.writerow(['Título', 'Descripción', 'Estado', 'Prioridad', 'Orden', 
                     'Fecha Inicio Estimada', 'Fecha Fin Estimada', 'Notas', 
                     'Programada en Calendario', 'Fecha Completada'])
    
    for task in tasks:
        writer.writerow([
            task.title,
            task.description,
            task.get_status_display(),
            task.get_priority_display(),
            task.order,
            task.estimated_start_date.strftime('%Y-%m-%d') if task.estimated_start_date else '',
            task.estimated_end_date.strftime('%Y-%m-%d') if task.estimated_end_date else '',
            task.notes,
            'Sí' if task.is_scheduled() else 'No',
            task.completed_at.strftime('%Y-%m-%d %H:%M') if task.completed_at else ''
        ])
    
    messages.success(request, f'Tareas del proyecto "{project.name}" exportadas a CSV correctamente.')
    return response


@login_required
def import_project_tasks(request, project_pk):
    """Importar tareas a un proyecto desde archivo JSON o CSV."""
    import json
    import csv
    from io import StringIO
    
    project = get_object_or_404(Project, pk=project_pk, user=request.user)
    
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'No se seleccionó ningún archivo.')
            return redirect('tasks:import_project_tasks', project_pk=project.pk)
        
        file = request.FILES['file']
        file_name = file.name.lower()
        
        try:
            if file_name.endswith('.json'):
                # Importar desde JSON
                data = json.load(file)
                tasks_data = data.get('tasks', [])
                
                imported_count = 0
                for task_data in tasks_data:
                    ProjectTask.objects.create(
                        project=project,
                        title=task_data.get('title', 'Sin título'),
                        description=task_data.get('description', ''),
                        status=task_data.get('status', 'pending'),
                        priority=task_data.get('priority', 'medium'),
                        order=task_data.get('order', 0),
                        estimated_start_date=task_data.get('estimated_start_date'),
                        estimated_end_date=task_data.get('estimated_end_date'),
                        notes=task_data.get('notes', '')
                    )
                    imported_count += 1
                
                messages.success(request, f'{imported_count} tareas importadas correctamente desde JSON.')
                
            elif file_name.endswith('.csv'):
                # Importar desde CSV
                content = file.read().decode('utf-8-sig')
                csv_reader = csv.DictReader(StringIO(content))
                
                # Mapeo de estados
                status_map = {
                    'Pendiente': 'pending',
                    'En Progreso': 'in_progress',
                    'Completada': 'completed',
                    'Cancelada': 'cancelled'
                }
                
                # Mapeo de prioridades
                priority_map = {
                    'Baja': 'low',
                    'Media': 'medium',
                    'Alta': 'high',
                    'Urgente': 'urgent'
                }
                
                imported_count = 0
                for row in csv_reader:
                    status = status_map.get(row.get('Estado', ''), 'pending')
                    priority = priority_map.get(row.get('Prioridad', ''), 'medium')
                    
                    ProjectTask.objects.create(
                        project=project,
                        title=row.get('Título', 'Sin título'),
                        description=row.get('Descripción', ''),
                        status=status,
                        priority=priority,
                        order=int(row.get('Orden', 0)) if row.get('Orden', '').isdigit() else 0,
                        estimated_start_date=row.get('Fecha Inicio Estimada') or None,
                        estimated_end_date=row.get('Fecha Fin Estimada') or None,
                        notes=row.get('Notas', '')
                    )
                    imported_count += 1
                
                messages.success(request, f'{imported_count} tareas importadas correctamente desde CSV.')
            
            else:
                messages.error(request, 'Formato de archivo no soportado. Use JSON o CSV.')
                return redirect('tasks:import_project_tasks', project_pk=project.pk)
            
            return redirect('tasks:project_detail', pk=project.pk)
            
        except Exception as e:
            messages.error(request, f'Error al importar archivo: {str(e)}')
            return redirect('tasks:import_project_tasks', project_pk=project.pk)
    
    return render(request, 'projects/import_project_tasks.html', {
        'project': project
    })


# ========== SISTEMA DE BACKUP Y RESTORE GENERAL ==========

@login_required
def backup_dashboard(request):
    """Dashboard principal del sistema de backup y restore."""
    from contacts.models import Contact
    
    # Estadísticas del usuario
    stats = {
        'total_tasks': Task.objects.filter(user=request.user).count(),
        'total_categories': Category.objects.all().count(),  # Categorías son globales
        'total_projects': Project.objects.filter(user=request.user).count(),
        'total_contacts': Contact.objects.filter(user=request.user).count(),
    }
    
    return render(request, 'backup/dashboard.html', {'stats': stats})


@login_required
def create_full_backup(request):
    """Crear un backup completo de todos los datos del usuario."""
    import json
    from django.http import JsonResponse
    from contacts.models import Contact
    
    # Recopilar todos los datos del usuario
    backup_data = {
        'backup_info': {
            'user': request.user.username,
            'created_at': timezone.now().isoformat(),
            'version': '1.0',
            'app': 'Agenda Project'
        },
        'categories': [],
        'tasks': [],
        'projects': [],
        'contacts': []
    }
    
    # Exportar categorías (son globales, no por usuario)
    for category in Category.objects.all():
        backup_data['categories'].append({
            'name': category.name,
            'short_code': category.short_code,
            'color': category.color,
            'description': category.description
        })
    
    # Exportar tareas
    for task in Task.objects.filter(user=request.user).select_related('category'):
        task_data = {
            'title': task.title,
            'description': task.description,
            'status': task.status,
            'priority': task.priority,
            'category_code': task.category.short_code if task.category else None,
            'start_datetime': task.start_datetime.isoformat() if task.start_datetime else None,
            'end_datetime': task.end_datetime.isoformat() if task.end_datetime else None,
            'notes': task.notes,
            'created_at': task.created_at.isoformat(),
            'contacts': []
        }
        # Agregar contactos asociados
        for contact in task.contacts.all():
            task_data['contacts'].append(contact.name)
        backup_data['tasks'].append(task_data)
    
    # Exportar proyectos con sus tareas
    for project in Project.objects.filter(user=request.user).prefetch_related('project_tasks'):
        project_data = {
            'name': project.name,
            'description': project.description,
            'status': project.status,
            'priority': project.priority,
            'start_date': project.start_date.isoformat() if project.start_date else None,
            'end_date': project.end_date.isoformat() if project.end_date else None,
            'tasks': []
        }
        # Agregar tareas del proyecto
        for task in project.project_tasks.all():
            project_data['tasks'].append({
                'title': task.title,
                'description': task.description,
                'status': task.status,
                'priority': task.priority,
                'order': task.order,
                'estimated_start_date': task.estimated_start_date.isoformat() if task.estimated_start_date else None,
                'estimated_end_date': task.estimated_end_date.isoformat() if task.estimated_end_date else None,
                'notes': task.notes,
                'is_scheduled': task.is_scheduled()
            })
        backup_data['projects'].append(project_data)
    
    # Exportar contactos
    for contact in Contact.objects.filter(user=request.user):
        backup_data['contacts'].append({
            'name': contact.name,
            'phone': contact.phone,
            'email': contact.email,
            'address': contact.address,
            'category': contact.category,
            'notes': contact.notes,
            'photo_url': contact.photo.url if contact.photo else None
        })
    
    # Generar nombre del archivo
    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
    filename = f'agenda_backup_{request.user.username}_{timestamp}.json'
    
    # Crear respuesta JSON
    response = JsonResponse(backup_data, json_dumps_params={'indent': 2, 'ensure_ascii': False})
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    messages.success(request, f'Backup completo creado exitosamente: {filename}')
    return response


@login_required
def restore_from_backup(request):
    """Restaurar datos desde un archivo de backup."""
    import json
    from io import StringIO
    from contacts.models import Contact
    
    if request.method == 'POST':
        if 'backup_file' not in request.FILES:
            messages.error(request, 'No se seleccionó ningún archivo.')
            return redirect('tasks:restore_from_backup')
        
        file = request.FILES['backup_file']
        
        # Verificar que sea JSON
        if not file.name.endswith('.json'):
            messages.error(request, 'El archivo debe ser JSON (.json)')
            return redirect('tasks:restore_from_backup')
        
        try:
            # Leer y parsear el JSON
            data = json.load(file)
            
            # Validar estructura básica
            if 'backup_info' not in data:
                messages.error(request, 'Archivo de backup inválido (falta información de backup).')
                return redirect('tasks:restore_from_backup')
            
            # Opción de borrar datos existentes
            clear_existing = request.POST.get('clear_existing') == 'on'
            
            stats = {
                'categories': 0,
                'tasks': 0,
                'projects': 0,
                'project_tasks': 0,
                'contacts': 0,
                'errors': []
            }
            
            # Si se solicita, borrar datos existentes
            if clear_existing:
                Task.objects.filter(user=request.user).delete()
                # Categorías son globales, no se borran por usuario
                Project.objects.filter(user=request.user).delete()
                Contact.objects.filter(user=request.user).delete()
            
            # Restaurar categorías (son globales, se crean si no existen)
            category_map = {}
            for cat_data in data.get('categories', []):
                try:
                    category, created = Category.objects.get_or_create(
                        short_code=cat_data.get('short_code'),
                        defaults={
                            'name': cat_data.get('name'),
                            'color': cat_data.get('color', '#3498db'),
                            'description': cat_data.get('description', '')
                        }
                    )
                    category_map[cat_data.get('short_code')] = category
                    if created:
                        stats['categories'] += 1
                except Exception as e:
                    stats['errors'].append(f"Error al restaurar categoría {cat_data.get('name')}: {str(e)}")
            
            # Restaurar contactos
            contact_map = {}
            for contact_data in data.get('contacts', []):
                try:
                    contact, created = Contact.objects.get_or_create(
                        user=request.user,
                        name=contact_data.get('name'),
                        defaults={
                            'phone': contact_data.get('phone', ''),
                            'email': contact_data.get('email', ''),
                            'address': contact_data.get('address', ''),
                            'category': contact_data.get('category', 'other'),
                            'notes': contact_data.get('notes', '')
                        }
                    )
                    contact_map[contact_data.get('name')] = contact
                    if created:
                        stats['contacts'] += 1
                except Exception as e:
                    stats['errors'].append(f"Error al restaurar contacto {contact_data.get('name')}: {str(e)}")
            
            # Restaurar tareas
            for task_data in data.get('tasks', []):
                try:
                    # Obtener categoría si existe
                    category = None
                    if task_data.get('category_code'):
                        category = category_map.get(task_data.get('category_code'))
                    
                    task = Task.objects.create(
                        user=request.user,
                        title=task_data.get('title'),
                        description=task_data.get('description', ''),
                        status=task_data.get('status', 'pending'),
                        priority=task_data.get('priority', 'medium'),
                        category=category,
                        start_datetime=task_data.get('start_datetime'),
                        end_datetime=task_data.get('end_datetime'),
                        notes=task_data.get('notes', '')
                    )
                    
                    # Agregar contactos
                    for contact_name in task_data.get('contacts', []):
                        contact = contact_map.get(contact_name)
                        if contact:
                            task.contacts.add(contact)
                    
                    stats['tasks'] += 1
                except Exception as e:
                    stats['errors'].append(f"Error al restaurar tarea {task_data.get('title')}: {str(e)}")
            
            # Restaurar proyectos y sus tareas
            for project_data in data.get('projects', []):
                try:
                    project = Project.objects.create(
                        user=request.user,
                        name=project_data.get('name'),
                        description=project_data.get('description', ''),
                        status=project_data.get('status', 'planning'),
                        priority=project_data.get('priority', 'medium'),
                        start_date=project_data.get('start_date'),
                        end_date=project_data.get('end_date')
                    )
                    stats['projects'] += 1
                    
                    # Restaurar tareas del proyecto
                    for task_data in project_data.get('tasks', []):
                        try:
                            ProjectTask.objects.create(
                                project=project,
                                title=task_data.get('title'),
                                description=task_data.get('description', ''),
                                status=task_data.get('status', 'pending'),
                                priority=task_data.get('priority', 'medium'),
                                order=task_data.get('order', 0),
                                estimated_start_date=task_data.get('estimated_start_date'),
                                estimated_end_date=task_data.get('estimated_end_date'),
                                notes=task_data.get('notes', '')
                            )
                            stats['project_tasks'] += 1
                        except Exception as e:
                            stats['errors'].append(f"Error al restaurar tarea de proyecto {task_data.get('title')}: {str(e)}")
                            
                except Exception as e:
                    stats['errors'].append(f"Error al restaurar proyecto {project_data.get('name')}: {str(e)}")
            
            # Mostrar resultados
            success_msg = f"✅ Backup restaurado: {stats['categories']} categorías, {stats['tasks']} tareas, "
            success_msg += f"{stats['projects']} proyectos ({stats['project_tasks']} tareas de proyecto), "
            success_msg += f"{stats['contacts']} contactos"
            
            messages.success(request, success_msg)
            
            if stats['errors']:
                messages.warning(request, f"⚠️ Se encontraron {len(stats['errors'])} errores durante la restauración.")
            
            return redirect('tasks:backup_dashboard')
            
        except json.JSONDecodeError:
            messages.error(request, 'Error al leer el archivo JSON. Verifique que el formato sea correcto.')
            return redirect('tasks:restore_from_backup')
        except Exception as e:
            messages.error(request, f'Error durante la restauración: {str(e)}')
            return redirect('tasks:restore_from_backup')
    
    return render(request, 'backup/restore.html')


@login_required
def send_whatsapp_task_reminder(request, pk):
    """Envía recordatorio de tarea por WhatsApp a los contactos asociados."""
    from .whatsapp_service import whatsapp_service
    
    task = get_object_or_404(Task, pk=pk, user=request.user)
    
    if not task.contacts.exists():
        messages.warning(request, 'Esta tarea no tiene contactos asociados.')
        return redirect('tasks:task_detail', pk=pk)
    
    if not whatsapp_service.is_enabled():
        messages.error(request, 'WhatsApp no está habilitado. Configura las credenciales en settings.')
        return redirect('tasks:task_detail', pk=pk)
    
    results = []
    for contact in task.contacts.all():
        result = whatsapp_service.send_task_reminder(task, contact)
        results.append({
            'contact': contact,
            'result': result
        })
    
    # Contar éxitos y errores
    success_count = sum(1 for r in results if r['result'].get('success'))
    error_count = len(results) - success_count
    
    if success_count > 0:
        if whatsapp_service.method == 'link':
            # Si es método link, redirigir al primer enlace
            first_link = next((r['result']['link'] for r in results if r['result'].get('success')), None)
            if first_link:
                messages.info(request, f'Abriendo WhatsApp para {success_count} contacto(s)...')
                return redirect(first_link)
        else:
            messages.success(request, f'✅ Recordatorio enviado a {success_count} contacto(s) por WhatsApp.')
    
    if error_count > 0:
        messages.error(request, f'❌ Error al enviar a {error_count} contacto(s).')
    
    return redirect('tasks:task_detail', pk=pk)


@login_required
def send_whatsapp_to_contact(request, pk):
    """Envía mensaje de WhatsApp a un contacto desde su detalle."""
    from contacts.models import Contact
    from .whatsapp_service import whatsapp_service
    
    contact = get_object_or_404(Contact, pk=pk, user=request.user)
    
    if not contact.phone:
        messages.error(request, 'Este contacto no tiene número de teléfono.')
        return redirect('contacts:contact_detail', pk=pk)
    
    if not whatsapp_service.is_enabled():
        messages.error(request, 'WhatsApp no está habilitado. Configura las credenciales en settings.')
        return redirect('contacts:contact_detail', pk=pk)
    
    if request.method == 'POST':
        message = request.POST.get('message', '')
        
        if not message:
            messages.error(request, 'El mensaje no puede estar vacío.')
            return redirect('contacts:contact_detail', pk=pk)
        
        result = whatsapp_service.send_custom_message(contact, message)
        
        if result.get('success'):
            if result.get('method') == 'link':
                # Redirigir al enlace de WhatsApp
                return redirect(result['link'])
            else:
                messages.success(request, f'✅ Mensaje enviado a {contact.name} por WhatsApp.')
        else:
            messages.error(request, f"❌ Error al enviar mensaje: {result.get('error')}")
        
        return redirect('contacts:contact_detail', pk=pk)
    
    # GET: mostrar formulario
    default_message = f"Hola {contact.name}, te escribo desde Agenda Project."
    return render(request, 'whatsapp/send_message.html', {
        'contact': contact,
        'default_message': default_message
    })


@login_required
def assistant_dashboard(request):
    """Dashboard del asistente personal inteligente."""
    from .assistant import PersonalAssistant
    from contacts.models import Contact
    
    # Obtener datos del usuario
    tasks = Task.objects.filter(user=request.user).select_related('category').prefetch_related('contacts')
    projects = Project.objects.filter(user=request.user)
    contacts = Contact.objects.filter(user=request.user)
    
    # Crear instancia del asistente
    assistant = PersonalAssistant(request.user)
    
    # Obtener datos del dashboard
    dashboard_data = assistant.get_dashboard_data(
        tasks=list(tasks),
        projects=list(projects),
        contacts=list(contacts)
    )
    
    return render(request, 'assistant/dashboard.html', {
        'assistant_data': dashboard_data
    })
