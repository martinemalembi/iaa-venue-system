from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Venues (Classrooms and Labs)
class Venue(models.Model):
    VENUE_TYPES = [
        ('classroom', 'Classroom'),
        ('lab', 'Computer Lab'),
        ('hall', 'Lecture Hall'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100)  # e.g., "CH3", "NYATI LAB"
    building = models.CharField(max_length=100, blank=True)  # e.g., "Papa Building"
    capacity = models.IntegerField(default=0)
    venue_type = models.CharField(max_length=20, choices=VENUE_TYPES, default='classroom')
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']


# Timetable (Scheduled classes from the PDF)
class TimetableEntry(models.Model):
    DAYS = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
    ]
    
    SESSION_TYPES = [
        ('lecture', 'Lecture'),
        ('tutorial', 'Tutorial'),
        ('practical', 'Practical'),
        ('other', 'Other'),
    ]
    
    day = models.CharField(max_length=10, choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    module_name = models.CharField(max_length=200)
    module_code = models.CharField(max_length=50, blank=True)
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name='timetable_entries')
    lecturer_name = models.CharField(max_length=200, blank=True)
    groups = models.CharField(max_length=200, blank=True)
    session_type = models.CharField(max_length=20, choices=SESSION_TYPES, default='lecture')
    
    is_cancelled = models.BooleanField(default=False)
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.module_name} - {self.venue.name} - {self.day} {self.start_time}"
    
    class Meta:
        ordering = ['day', 'start_time']
        verbose_name_plural = "Timetable Entries"


# Venue Requests (Students/Reps requesting a room)
class VenueRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    REQUEST_TYPES = [
        ('classroom', 'Classroom'),
        ('lab', 'Computer Lab'),
    ]
    
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='venue_requests')
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE)
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    purpose = models.TextField(blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.requester.username} - {self.venue.name} - {self.date} ({self.status})"
    
    class Meta:
        ordering = ['-created_at']


# Logs for tracking all venue activity
class VenueLog(models.Model):
    ACTION_TYPES = [
        ('cancelled', 'Class Cancelled'),
        ('released', 'Room Released'),
        ('requested', 'Room Requested'),
        ('approved', 'Request Approved'),
        ('rejected', 'Request Rejected'),
        ('occupied', 'Room Occupied'),
        ('freed', 'Room Freed'),
    ]
    
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE)
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.venue.name} - {self.action} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = "Venue Logs"


# User Profile - extends the built-in User model
class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('lab_manager', 'Lab Manager'),
        ('lecturer', 'Lecturer'),
        ('representative', 'Representative'),
        ('student', 'Student'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    registration_number = models.CharField(max_length=50, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    cr_code = models.CharField(max_length=50, blank=True, null=True, help_text="Unique code for Class Representatives")
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"