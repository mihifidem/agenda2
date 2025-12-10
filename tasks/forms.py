from django import forms
from .models import Category, Task, Project, ProjectTask
from contacts.models import Contact


class CategoryForm(forms.ModelForm):
    """Formulario para el modelo Category."""
    
    class Meta:
        model = Category
        fields = ['name', 'short_code', 'color', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la categoría'
            }),
            'short_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: WORK, HOME, etc.',
                'maxlength': '10'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color',
                'placeholder': '#3498db'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la categoría (opcional)'
            }),
        }


class TaskForm(forms.ModelForm):
    """Formulario para el modelo Task."""
    
    class Meta:
        model = Task
        fields = ['category', 'title', 'description', 'start_datetime', 'end_datetime', 
                  'status', 'priority', 'notes', 'contacts',
                  'recurrence_type', 'recurrence_interval', 'recurrence_end_date', 'recurrence_count']
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título de la tarea'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la tarea'
            }),
            'start_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-control'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales'
            }),
            'contacts': forms.CheckboxSelectMultiple(attrs={
                'class': 'contacts-checkbox-list'
            }),
            'recurrence_type': forms.Select(attrs={
                'class': 'form-control',
                'id': 'id_recurrence_type'
            }),
            'recurrence_interval': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'value': '1',
                'id': 'id_recurrence_interval'
            }),
            'recurrence_end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'id': 'id_recurrence_end_date'
            }),
            'recurrence_count': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'id': 'id_recurrence_count'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filtrar contactos por usuario si se proporciona
        if user:
            self.fields['contacts'].queryset = Contact.objects.filter(user=user)
        
        # Hacer que el campo de categoría no sea obligatorio en el formulario
        self.fields['category'].required = False
        self.fields['contacts'].required = False
        
        # Formatear fechas para datetime-local (formato ISO sin timezone)
        if self.instance and self.instance.pk:
            if self.instance.start_datetime:
                # Convertir a timezone local y formatear como YYYY-MM-DDTHH:MM
                from django.utils import timezone
                local_dt = timezone.localtime(self.instance.start_datetime)
                self.initial['start_datetime'] = local_dt.strftime('%Y-%m-%dT%H:%M')
            
            if self.instance.end_datetime:
                local_dt = timezone.localtime(self.instance.end_datetime)
                self.initial['end_datetime'] = local_dt.strftime('%Y-%m-%dT%H:%M')
    
    def clean(self):
        """Validación personalizada del formulario."""
        cleaned_data = super().clean()
        start_datetime = cleaned_data.get('start_datetime')
        end_datetime = cleaned_data.get('end_datetime')
        recurrence_type = cleaned_data.get('recurrence_type')
        recurrence_end_date = cleaned_data.get('recurrence_end_date')
        recurrence_count = cleaned_data.get('recurrence_count')
        
        # Validar solo si AMBAS fechas están presentes
        if start_datetime and end_datetime:
            if start_datetime >= end_datetime:
                raise forms.ValidationError(
                    'La fecha y hora de inicio debe ser anterior a la fecha y hora de fin.'
                )
        
        # Validar recurrencia
        if recurrence_type and recurrence_type != 'none':
            if not start_datetime:
                raise forms.ValidationError(
                    'Debe especificar una fecha de inicio para crear una tarea recurrente.'
                )
            
            # Debe tener al menos un criterio de finalización
            if not recurrence_end_date and not recurrence_count:
                raise forms.ValidationError(
                    'Debe especificar una fecha de fin de repetición O un número de repeticiones.'
                )
            
            # Si se especifica fecha de fin, validar que sea posterior al inicio
            if recurrence_end_date and start_datetime:
                if recurrence_end_date <= start_datetime.date():
                    raise forms.ValidationError(
                        'La fecha de fin de repetición debe ser posterior a la fecha de inicio.'
                    )
        
        return cleaned_data


class ProjectForm(forms.ModelForm):
    """Formulario para el modelo Project."""
    
    class Meta:
        model = Project
        fields = ['name', 'description', 'status', 'priority', 'start_date', 'end_date']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del proyecto'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descripción del proyecto'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-control'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def clean(self):
        """Validar que la fecha de inicio sea anterior a la fecha de fin."""
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise forms.ValidationError(
                'La fecha de inicio debe ser anterior a la fecha de fin.'
            )
        
        return cleaned_data


class ProjectTaskForm(forms.ModelForm):
    """Formulario para el modelo ProjectTask."""
    
    class Meta:
        model = ProjectTask
        fields = ['title', 'description', 'status', 'priority', 'order', 
                  'estimated_start_date', 'estimated_end_date', 'notes']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título de la tarea'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la tarea'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-control'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'Orden (0, 1, 2...)'
            }),
            'estimated_start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'estimated_end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales'
            }),
        }
    
    def clean(self):
        """Validar fechas estimadas."""
        cleaned_data = super().clean()
        start_date = cleaned_data.get('estimated_start_date')
        end_date = cleaned_data.get('estimated_end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise forms.ValidationError(
                'La fecha estimada de inicio debe ser anterior a la fecha estimada de fin.'
            )
        
        return cleaned_data


class ScheduleProjectTaskForm(forms.ModelForm):
    """Formulario para programar una tarea de proyecto en el calendario."""
    
    class Meta:
        model = Task
        fields = ['category', 'start_datetime', 'end_datetime', 'notes', 'contacts']
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'start_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales para el calendario'
            }),
            'contacts': forms.CheckboxSelectMultiple(),
        }
    
    def clean(self):
        """Validar que la fecha de inicio sea anterior a la fecha de fin."""
        cleaned_data = super().clean()
        start_datetime = cleaned_data.get('start_datetime')
        end_datetime = cleaned_data.get('end_datetime')
        
        if start_datetime and end_datetime and start_datetime >= end_datetime:
            raise forms.ValidationError(
                'La fecha y hora de inicio debe ser anterior a la fecha y hora de fin.'
            )
        
        return cleaned_data
