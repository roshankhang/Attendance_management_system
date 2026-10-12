from django import forms
from .models import Batch, Stream, Student

_INPUT = (
    'bg-gray-50 border-gray-200 border rounded-lg p-3 text-gray-800 w-full '
    'focus:ring-1 focus:ring-orange-500 outline-none transition-colors'
)
_INPUT_ICON = (
    'bg-gray-50 border-gray-200 border rounded-lg p-3 pl-12 text-gray-800 w-full '
    'focus:ring-1 focus:ring-orange-500 outline-none transition-colors'
)


class ProgramForm(forms.ModelForm):
    class Meta:
        model  = Stream
        fields = ['name', 'code']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'e.g., Bachelor of Information Technology',
                'class': 'form-control',
            }),
            'code': forms.TextInput(attrs={
                'placeholder': 'e.g., BIT',
                'class': 'form-control',
            }),
        }


class BatchForm(forms.ModelForm):
    class Meta:
        model  = Batch
        fields = ['stream', 'name', 'code', 'year']
        widgets = {
            'stream': forms.Select(attrs={'class': 'form-control'}),
            'name':   forms.TextInput(attrs={'placeholder': 'e.g., Morning Section A', 'class': 'form-control'}),
            'code':   forms.TextInput(attrs={'placeholder': 'e.g., BATCH-2024-01',      'class': 'form-control'}),
            'year':   forms.TextInput(attrs={'placeholder': 'e.g., 2024', 'class': 'form-control', 'type': 'number'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['stream'].empty_label = "Select Stream"


class StudentForm(forms.ModelForm):
    class Meta:
        model  = Student
        fields = [
            'stream', 'batch', 'semester',
            'student_id', 'registration_number',
            'first_name', 'last_name',
            'dob',
            'email', 'contact_no',
            'photo',
        ]
        widgets = {
            'stream':   forms.Select(attrs={'class': _INPUT}),
            'batch':    forms.Select(attrs={'class': _INPUT}),
            'semester': forms.Select(attrs={'class': _INPUT}),
            'student_id': forms.TextInput(attrs={
                'placeholder': 'e.g. BIT001',
                'class': _INPUT,
            }),
            'registration_number': forms.TextInput(attrs={
                'placeholder': 'e.g. 2024-BIT-0123',
                'class': _INPUT,
            }),
            'first_name': forms.TextInput(attrs={'placeholder': 'First name',  'class': _INPUT}),
            'last_name':  forms.TextInput(attrs={'placeholder': 'Last name',   'class': _INPUT}),
            'dob': forms.DateInput(attrs={
                'type':  'date',
                'class': _INPUT,
            }),
            'email':      forms.EmailInput(attrs={'placeholder': 'student@university.edu', 'class': _INPUT_ICON}),
            'contact_no': forms.TextInput(attrs={'placeholder': '+977 98XXXXXXXX',         'class': _INPUT_ICON}),
            'photo': forms.FileInput(attrs={
                'class':  'hidden',
                'id':     'photo-upload',
                'accept': 'image/*',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['stream'].empty_label   = 'Select Stream'
        self.fields['batch'].empty_label    = 'Select Batch'
        self.fields['registration_number'].required = False
        self.fields['dob'].required                 = False
        self.fields['photo'].required               = False