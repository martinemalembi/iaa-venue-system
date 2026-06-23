from django import forms
from django.contrib.auth.models import User
from .models import VenueRequest, Venue, UserProfile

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


class RegistrationForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8,
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    program = forms.ChoiceField(
        label='Select your Program',
        choices=[
            ('', '-- Select your program --'),
            ('BAF I', 'BAF I'),
            ('BAF III', 'BAF III'),
            ('BBM I', 'BBM I'),
            ('BBM III', 'BBM III'),
            ('BCNT I', 'BCNT I'),
            ('BCS I', 'BCS I'),
            ('BECS I', 'BECS I'),
            ('BEF II', 'BEF II'),
            ('BEPM I', 'BEPM I'),
            ('BEPM II', 'BEPM II'),
            ('BET II', 'BET II'),
            ('BFB I', 'BFB I'),
            ('BFB III', 'BFB III'),
            ('BFI I', 'BFI I'),
            ('BHRM I', 'BHRM I'),
            ('BIT I', 'BIT I'),
            ('BMMC II', 'BMMC II'),
            ('BMPR II', 'BMPR II'),
            ('BPLM II', 'BPLM II'),
            ('BRIM II', 'BRIM II'),
            ('BTCA-IT', 'BTCA-IT'),
            ('BTCFB', 'BTCFB'),
            ('BTCRIM', 'BTCRIM'),
            ('BTH APPR III', 'BTH APPR III'),
            ('BTHAPPR I', 'BTHAPPR I'),
            ('ODA IT II', 'ODA IT II'),
            ('ODA-IT I', 'ODA-IT I'),
            ('ODA I', 'ODA I'),
            ('ODA II', 'ODA II'),
            ('ODBM I', 'ODBM I'),
            ('ODBM II', 'ODBM II'),
            ('ODBMC I', 'ODBMC I'),
            ('ODBMC II', 'ODBMC II'),
            ('ODCN II', 'ODCN II'),
            ('ODEF I', 'ODEF I'),
            ('ODEF II', 'ODEF II'),
            ('ODFB I', 'ODFB I'),
            ('ODIT II (M I)', 'ODIT II (M I)'),
            ('ODLIS I', 'ODLIS I'),
            ('ODLIS II', 'ODLIS II'),
            ('ODMAD II', 'ODMAD II'),
            ('ODMPR I', 'ODMPR I'),
            ('ODRIM II', 'ODRIM II'),
            ('MA', 'MA'),
            ('MAF', 'MAF'),
            ('MBA-CM', 'MBA-CM'),
            ('MBA-PDE', 'MBA-PDE'),
            ('MBA-PSM', 'MBA-PSM'),
            ('MEF', 'MEF'),
            ('MFI', 'MFI'),
            ('MHRM', 'MHRM'),
            ('MIS', 'MIS'),
            ('MPM', 'MPM'),
            ('MPPM', 'MPPM'),
            ('MSc.-FB', 'MSc.-FB'),
            ('BSYC I', 'BSYC I'),
            ('BSCs III', 'BSCs III'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False,
        help_text='Select your program to see your personalized timetable'
    )

    class Meta:
        model = User
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Enter your registration number'})
        self.fields['email'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Enter your email'})

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
            # Create or update UserProfile
            program = self.cleaned_data.get('program')
            profile, created = UserProfile.objects.get_or_create(user=user)
            if program:
                profile.program = program
            profile.save()
        return user