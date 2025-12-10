"""
Utilidades para generación de calendarios y gestión de fechas.
"""

from datetime import datetime, timedelta
from calendar import monthcalendar, month_name, day_name
import locale

# Configurar locale para español
try:
    locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_TIME, 'Spanish_Spain.1252')
    except:
        pass  # Si no se puede configurar, usar el idioma por defecto


def get_month_calendar(year, month):
    """
    Genera un calendario mensual con información detallada.
    
    Args:
        year (int): Año del calendario
        month (int): Mes del calendario (1-12)
    
    Returns:
        dict: Diccionario con información del calendario mensual
    """
    # Obtener matriz del calendario (semanas con días)
    cal = monthcalendar(year, month)
    
    # Primer y último día del mes
    first_day = datetime(year, month, 1)
    if month == 12:
        last_day = datetime(year, month, 31)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(days=1)
    
    # Nombre del mes
    month_name_str = first_day.strftime('%B %Y')
    
    # Días de la semana
    weekdays = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
    
    return {
        'year': year,
        'month': month,
        'month_name': month_name_str,
        'first_day': first_day,
        'last_day': last_day,
        'calendar': cal,
        'weekdays': weekdays,
        'total_weeks': len(cal),
    }


def get_week_calendar(date):
    """
    Genera un calendario semanal (lunes a domingo) para la fecha dada.
    
    Args:
        date (datetime): Fecha de referencia
    
    Returns:
        dict: Diccionario con información de la semana
    """
    # Encontrar el lunes de la semana
    monday = date - timedelta(days=date.weekday())
    
    # Generar lista de días de la semana
    week_days = []
    for i in range(7):
        day = monday + timedelta(days=i)
        week_days.append({
            'date': day,
            'day_number': day.day,
            'day_name': day.strftime('%A'),
            'day_short': day.strftime('%a'),
            'is_today': day.date() == datetime.now().date(),
            'is_weekend': day.weekday() >= 5,
        })
    
    # Semana del mes y del año
    week_of_month = (monday.day - 1) // 7 + 1
    week_of_year = monday.isocalendar()[1]
    
    return {
        'monday': monday,
        'sunday': monday + timedelta(days=6),
        'week_days': week_days,
        'week_of_month': week_of_month,
        'week_of_year': week_of_year,
        'month_name': monday.strftime('%B %Y'),
    }


def get_day_calendar(date):
    """
    Genera información detallada para un día específico.
    
    Args:
        date (datetime): Fecha específica
    
    Returns:
        dict: Diccionario con información del día
    """
    # Información del día
    is_today = date.date() == datetime.now().date()
    is_weekend = date.weekday() >= 5
    
    # Día anterior y siguiente
    previous_day = date - timedelta(days=1)
    next_day = date + timedelta(days=1)
    
    return {
        'date': date,
        'day_number': date.day,
        'month': date.month,
        'year': date.year,
        'day_name': date.strftime('%A'),
        'day_short': date.strftime('%a'),
        'month_name': date.strftime('%B'),
        'full_date': date.strftime('%d de %B de %Y'),
        'is_today': is_today,
        'is_weekend': is_weekend,
        'previous_day': previous_day,
        'next_day': next_day,
        'week_of_year': date.isocalendar()[1],
    }


def get_time_slots(start_hour=0, end_hour=24, interval_minutes=30):
    """
    Genera ranuras de tiempo para un día.
    
    Args:
        start_hour (int): Hora de inicio (0-23)
        end_hour (int): Hora de fin (1-24)
        interval_minutes (int): Intervalo en minutos entre ranuras
    
    Returns:
        list: Lista de diccionarios con ranuras de tiempo
    """
    time_slots = []
    current_time = datetime.now().replace(hour=start_hour, minute=0, second=0, microsecond=0)
    end_time = datetime.now().replace(hour=end_hour, minute=0, second=0, microsecond=0)
    
    while current_time < end_time:
        time_slots.append({
            'time': current_time.strftime('%H:%M'),
            'hour': current_time.hour,
            'minute': current_time.minute,
            'datetime': current_time,
        })
        current_time += timedelta(minutes=interval_minutes)
    
    return time_slots


def get_month_boundaries(year, month):
    """
    Obtiene las fechas de inicio y fin de un mes.
    
    Args:
        year (int): Año
        month (int): Mes (1-12)
    
    Returns:
        tuple: (fecha_inicio, fecha_fin)
    """
    first_day = datetime(year, month, 1)
    if month == 12:
        last_day = datetime(year, 12, 31, 23, 59, 59)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)
    
    return (first_day, last_day)


def get_week_boundaries(date):
    """
    Obtiene las fechas de inicio y fin de una semana (lunes a domingo).
    
    Args:
        date (datetime): Fecha de referencia
    
    Returns:
        tuple: (fecha_inicio_lunes, fecha_fin_domingo)
    """
    monday = date - timedelta(days=date.weekday())
    monday_start = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    
    sunday = monday + timedelta(days=6)
    sunday_end = sunday.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    return (monday_start, sunday_end)


def get_day_boundaries(date):
    """
    Obtiene las fechas de inicio y fin de un día.
    
    Args:
        date (datetime): Fecha específica
    
    Returns:
        tuple: (fecha_inicio_dia, fecha_fin_dia)
    """
    day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = date.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    return (day_start, day_end)


def get_tasks_by_month(tasks_queryset, year, month):
    """
    Filtra tareas por mes.
    
    Args:
        tasks_queryset: QuerySet de tareas
        year (int): Año
        month (int): Mes
    
    Returns:
        QuerySet: Tareas filtradas por mes
    """
    start_date, end_date = get_month_boundaries(year, month)
    return tasks_queryset.filter(
        start_datetime__gte=start_date,
        start_datetime__lte=end_date
    )


def get_tasks_by_week(tasks_queryset, date):
    """
    Filtra tareas por semana.
    
    Args:
        tasks_queryset: QuerySet de tareas
        date (datetime): Fecha de referencia
    
    Returns:
        QuerySet: Tareas filtradas por semana
    """
    start_date, end_date = get_week_boundaries(date)
    return tasks_queryset.filter(
        start_datetime__gte=start_date,
        start_datetime__lte=end_date
    )


def get_tasks_by_day(tasks_queryset, date):
    """
    Filtra tareas por día.
    
    Args:
        tasks_queryset: QuerySet de tareas
        date (datetime): Fecha específica
    
    Returns:
        QuerySet: Tareas filtradas por día
    """
    start_date, end_date = get_day_boundaries(date)
    return tasks_queryset.filter(
        start_datetime__gte=start_date,
        start_datetime__lte=end_date
    )


def group_tasks_by_day(tasks_queryset):
    """
    Agrupa tareas por día.
    
    Args:
        tasks_queryset: QuerySet de tareas
    
    Returns:
        dict: Diccionario con fechas como claves y listas de tareas como valores
    """
    tasks_by_day = {}
    
    for task in tasks_queryset:
        if task.start_datetime:
            date_key = task.start_datetime.date()
            if date_key not in tasks_by_day:
                tasks_by_day[date_key] = []
            tasks_by_day[date_key].append(task)
    
    return tasks_by_day


def get_next_month(year, month):
    """
    Obtiene el año y mes siguientes.
    
    Args:
        year (int): Año actual
        month (int): Mes actual
    
    Returns:
        tuple: (año_siguiente, mes_siguiente)
    """
    if month == 12:
        return (year + 1, 1)
    return (year, month + 1)


def get_previous_month(year, month):
    """
    Obtiene el año y mes anteriores.
    
    Args:
        year (int): Año actual
        month (int): Mes actual
    
    Returns:
        tuple: (año_anterior, mes_anterior)
    """
    if month == 1:
        return (year - 1, 12)
    return (year, month - 1)


def format_date_range(start_date, end_date):
    """
    Formatea un rango de fechas de manera legible.
    
    Args:
        start_date (datetime): Fecha de inicio
        end_date (datetime): Fecha de fin
    
    Returns:
        str: Rango de fechas formateado
    """
    if start_date.date() == end_date.date():
        # Mismo día
        return f"{start_date.strftime('%d de %B de %Y')} ({start_date.strftime('%H:%M')} - {end_date.strftime('%H:%M')})"
    elif start_date.month == end_date.month and start_date.year == end_date.year:
        # Mismo mes
        return f"{start_date.day} - {end_date.day} de {start_date.strftime('%B de %Y')}"
    elif start_date.year == end_date.year:
        # Mismo año
        return f"{start_date.strftime('%d de %B')} - {end_date.strftime('%d de %B de %Y')}"
    else:
        # Años diferentes
        return f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"
