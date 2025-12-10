"""
Asistente Personal Inteligente para Agenda Project.
Proporciona recomendaciones, análisis y ayuda contextual al usuario.
"""

from django.utils import timezone
from datetime import timedelta, datetime
from collections import defaultdict
import random


class PersonalAssistant:
    """Asistente personal que analiza y proporciona recomendaciones."""
    
    def __init__(self, user):
        self.user = user
        self.now = timezone.now()
    
    def get_greeting(self):
        """Genera un saludo personalizado según la hora del día."""
        hour = self.now.hour
        
        if 5 <= hour < 12:
            greeting = "Buenos días"
            emoji = "🌅"
        elif 12 <= hour < 18:
            greeting = "Buenas tardes"
            emoji = "☀️"
        elif 18 <= hour < 22:
            greeting = "Buenas noches"
            emoji = "🌆"
        else:
            greeting = "Buenas noches"
            emoji = "🌙"
        
        return f"{emoji} {greeting}, {self.user.username}!"
    
    def analyze_today(self, tasks):
        """Analiza las tareas del día actual."""
        today_tasks = [t for t in tasks if t.start_datetime and t.start_datetime.date() == self.now.date()]
        
        analysis = {
            'total': len(today_tasks),
            'pending': len([t for t in today_tasks if t.status == 'pending']),
            'in_progress': len([t for t in today_tasks if t.status == 'in_progress']),
            'completed': len([t for t in today_tasks if t.status == 'completed']),
            'high_priority': len([t for t in today_tasks if t.priority == 'high']),
            'overdue': len([t for t in today_tasks if t.start_datetime < self.now and t.status == 'pending']),
        }
        
        return analysis
    
    def get_daily_summary(self, tasks):
        """Genera un resumen diario con recomendaciones."""
        analysis = self.analyze_today(tasks)
        
        messages = []
        
        # Mensaje principal
        if analysis['total'] == 0:
            messages.append({
                'type': 'info',
                'icon': '📭',
                'title': 'Sin tareas programadas',
                'message': '¡Perfecto para descansar o planificar nuevas actividades!'
            })
        else:
            if analysis['completed'] == analysis['total']:
                messages.append({
                    'type': 'success',
                    'icon': '🎉',
                    'title': '¡Día completado!',
                    'message': f'Has completado las {analysis["total"]} tareas del día. ¡Excelente trabajo!'
                })
            elif analysis['pending'] > 0:
                messages.append({
                    'type': 'info',
                    'icon': '📋',
                    'title': f'Tienes {analysis["pending"]} tarea(s) pendiente(s)',
                    'message': 'Organiza tu tiempo para completarlas hoy.'
                })
        
        # Alertas de prioridad
        if analysis['high_priority'] > 0:
            messages.append({
                'type': 'warning',
                'icon': '⚠️',
                'title': f'{analysis["high_priority"]} tarea(s) de alta prioridad',
                'message': 'Considera completarlas primero.'
            })
        
        # Tareas atrasadas
        if analysis['overdue'] > 0:
            messages.append({
                'type': 'error',
                'icon': '🚨',
                'title': f'{analysis["overdue"]} tarea(s) atrasada(s)',
                'message': '¡Requieren tu atención inmediata!'
            })
        
        return messages
    
    def suggest_next_task(self, tasks):
        """Sugiere la próxima tarea a realizar."""
        pending_tasks = [t for t in tasks if t.status == 'pending' and t.start_datetime]
        
        if not pending_tasks:
            return None
        
        # Ordenar por prioridad y fecha
        priority_weight = {'high': 3, 'medium': 2, 'low': 1}
        
        def task_score(task):
            # Puntuación basada en prioridad y urgencia
            priority_score = priority_weight.get(task.priority, 1) * 100
            
            # Bonus si es hoy
            if task.start_datetime.date() == self.now.date():
                priority_score += 50
            
            # Bonus si está atrasado
            if task.start_datetime < self.now:
                priority_score += 200
            
            # Penalizar tareas lejanas
            days_until = (task.start_datetime.date() - self.now.date()).days
            priority_score -= days_until * 5
            
            return priority_score
        
        suggested = max(pending_tasks, key=task_score)
        
        return {
            'task': suggested,
            'reason': self._get_suggestion_reason(suggested)
        }
    
    def _get_suggestion_reason(self, task):
        """Genera una razón para la sugerencia."""
        reasons = []
        
        if task.priority == 'high':
            reasons.append("es de alta prioridad")
        
        if task.start_datetime.date() == self.now.date():
            reasons.append("está programada para hoy")
        
        if task.start_datetime < self.now:
            reasons.append("está atrasada")
        
        if not reasons:
            reasons.append("es la próxima en tu agenda")
        
        return " y ".join(reasons)
    
    def analyze_productivity(self, tasks, days=7):
        """Analiza la productividad de los últimos días."""
        start_date = self.now - timedelta(days=days)
        recent_tasks = [t for t in tasks if t.created_at >= start_date]
        
        # Tareas por día
        tasks_by_day = defaultdict(lambda: {'total': 0, 'completed': 0})
        
        for task in recent_tasks:
            day = task.created_at.date()
            tasks_by_day[day]['total'] += 1
            if task.status == 'completed':
                tasks_by_day[day]['completed'] += 1
        
        # Calcular estadísticas
        total_tasks = len(recent_tasks)
        completed_tasks = len([t for t in recent_tasks if t.status == 'completed'])
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Promedio diario
        avg_tasks_per_day = total_tasks / days if days > 0 else 0
        
        return {
            'period_days': days,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': round(completion_rate, 1),
            'avg_per_day': round(avg_tasks_per_day, 1),
            'tasks_by_day': dict(tasks_by_day),
        }
    
    def get_productivity_message(self, tasks):
        """Genera mensaje sobre productividad."""
        stats = self.analyze_productivity(tasks)
        
        if stats['completion_rate'] >= 80:
            return {
                'type': 'success',
                'icon': '🌟',
                'title': '¡Productividad excelente!',
                'message': f'Has completado el {stats["completion_rate"]}% de tus tareas esta semana.'
            }
        elif stats['completion_rate'] >= 60:
            return {
                'type': 'info',
                'icon': '👍',
                'title': 'Buena productividad',
                'message': f'Tasa de completación: {stats["completion_rate"]}%. ¡Sigue así!'
            }
        else:
            return {
                'type': 'warning',
                'icon': '💪',
                'title': 'Puedes mejorar',
                'message': f'Solo has completado el {stats["completion_rate"]}% de tus tareas. ¡Tú puedes más!'
            }
    
    def find_free_slots(self, tasks, date=None):
        """Encuentra huecos libres en un día específico."""
        if date is None:
            date = self.now.date()
        
        day_tasks = [t for t in tasks if t.start_datetime and t.start_datetime.date() == date]
        day_tasks.sort(key=lambda t: t.start_datetime)
        
        free_slots = []
        work_start = timezone.make_aware(datetime.combine(date, datetime.min.time().replace(hour=8)))
        work_end = timezone.make_aware(datetime.combine(date, datetime.min.time().replace(hour=20)))
        
        current_time = work_start
        
        for task in day_tasks:
            if task.start_datetime > current_time:
                # Hay un hueco
                free_slots.append({
                    'start': current_time,
                    'end': task.start_datetime,
                    'duration_minutes': int((task.start_datetime - current_time).total_seconds() / 60)
                })
            
            if task.end_datetime:
                current_time = max(current_time, task.end_datetime)
            else:
                # Asumir 1 hora si no hay hora de fin
                current_time = max(current_time, task.start_datetime + timedelta(hours=1))
        
        # Hueco final hasta el fin del día laboral
        if current_time < work_end:
            free_slots.append({
                'start': current_time,
                'end': work_end,
                'duration_minutes': int((work_end - current_time).total_seconds() / 60)
            })
        
        return free_slots
    
    def get_motivational_quote(self):
        """Devuelve una cita motivacional aleatoria."""
        quotes = [
            ("La productividad no es hacer más cosas, es hacer las cosas correctas.", "🎯"),
            ("Un objetivo sin un plan es solo un deseo.", "📋"),
            ("El éxito es la suma de pequeños esfuerzos repetidos día tras día.", "💪"),
            ("La mejor forma de predecir el futuro es crearlo.", "🚀"),
            ("No esperes el momento perfecto. Toma el momento y hazlo perfecto.", "⭐"),
            ("El secreto para avanzar es comenzar.", "🏃"),
            ("Cada logro comienza con la decisión de intentarlo.", "✨"),
            ("La organización es la clave del éxito.", "🔑"),
            ("Planifica tu trabajo y trabaja tu plan.", "📊"),
            ("El tiempo es lo más valioso que puedes gastar.", "⏰"),
        ]
        
        quote, emoji = random.choice(quotes)
        return {
            'text': quote,
            'emoji': emoji
        }
    
    def get_recommendations(self, tasks, contacts):
        """Genera recomendaciones personalizadas."""
        recommendations = []
        
        # Revisar tareas sin categoría
        uncategorized = [t for t in tasks if not t.category]
        if len(uncategorized) > 3:
            recommendations.append({
                'type': 'info',
                'icon': '🏷️',
                'title': 'Organiza tus tareas',
                'message': f'Tienes {len(uncategorized)} tareas sin categoría. Asignarles una mejorará tu organización.',
                'action': 'Ir a Categorías',
                'url': '/tasks/categories/'
            })
        
        # Tareas sin contactos que podrían necesitarlos
        tasks_without_contacts = [t for t in tasks if not t.contacts.exists() and t.status == 'pending']
        if len(tasks_without_contacts) > 5:
            recommendations.append({
                'type': 'info',
                'icon': '👥',
                'title': 'Conecta tus tareas',
                'message': f'{len(tasks_without_contacts)} tareas podrían beneficiarse de tener contactos asociados.',
                'action': 'Ver Contactos',
                'url': '/contacts/'
            })
        
        # Próxima semana vacía
        next_week_start = self.now + timedelta(days=7)
        next_week_end = next_week_start + timedelta(days=7)
        next_week_tasks = [t for t in tasks if t.start_datetime and 
                          next_week_start <= t.start_datetime <= next_week_end]
        
        if len(next_week_tasks) == 0:
            recommendations.append({
                'type': 'warning',
                'icon': '📅',
                'title': 'Planifica tu próxima semana',
                'message': 'No tienes tareas programadas para la próxima semana. ¡Es momento de planificar!',
                'action': 'Crear Tarea',
                'url': '/tasks/create/'
            })
        
        # Muchas tareas de alta prioridad
        high_priority = [t for t in tasks if t.priority == 'high' and t.status == 'pending']
        if len(high_priority) > 5:
            recommendations.append({
                'type': 'warning',
                'icon': '⚠️',
                'title': 'Demasiadas prioridades altas',
                'message': f'Tienes {len(high_priority)} tareas de alta prioridad. Considera reorganizar prioridades.',
                'action': 'Ver Tareas',
                'url': '/tasks/'
            })
        
        return recommendations
    
    def get_dashboard_data(self, tasks, projects, contacts):
        """Genera todos los datos para el dashboard del asistente."""
        return {
            'greeting': self.get_greeting(),
            'daily_summary': self.get_daily_summary(tasks),
            'next_task': self.suggest_next_task(tasks),
            'productivity': self.get_productivity_message(tasks),
            'quote': self.get_motivational_quote(),
            'recommendations': self.get_recommendations(tasks, contacts),
            'free_slots': self.find_free_slots(tasks),
            'stats': {
                'total_tasks': len(tasks),
                'total_projects': len(projects),
                'total_contacts': len(contacts),
            }
        }
