from django import forms
from .models import VenueRequest, Venue

class VenueRequestForm(forms.ModelForm):
    cr_code = forms.CharField(
        max_length=50, 
        required=False, 
        label='CR Code (if you are a Class Representative)',
        help_text='Enter your unique CR code to auto-approve your request'
    )
    
    class Meta:
        model = VenueRequest
        fields = ['venue', 'date', 'start_time', 'end_time', 'purpose']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'purpose': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Why do you need this venue?'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['venue'].queryset = Venue.objects.filter(is_active=True)
        self.fields['venue'].widget.attrs.update({'class': 'form-select'})