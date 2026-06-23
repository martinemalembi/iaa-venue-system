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
    
    name = models.CharField(max_length=100)
    building = models.CharField(max_length=100, blank=True)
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
    
    def __str__(self):
        return f"{self.module_name} - {self.venue.name} - {self.day} {self.start_time}"
    
    class Meta:
        ordering = ['day', 'start_time']
        verbose_name_plural = "Timetable Entries"


class ClassCancellation(models.Model):
    timetable_entry = models.ForeignKey(TimetableEntry, on_delete=models.CASCADE, related_name='cancellations')
    cancelled_date = models.DateField()
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_uncancelled = models.BooleanField(default=False)
    uncancelled_at = models.DateTimeField(null=True, blank=True)
    uncancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='uncancelled_classes')
    
    class Meta:
        unique_together = ['timetable_entry', 'cancelled_date']
        ordering = ['-cancelled_date']
    
    def __str__(self):
        return f"{self.timetable_entry.module_name} - {self.cancelled_date}"


# Venue Requests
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


# User Profile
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
    program = models.CharField(max_length=50, blank=True, null=True, help_text="Student's program (e.g., BAF I, BCS I)")
    # Add these fields inside the UserProfile class
    failed_login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


# Notifications
class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('info', 'Information'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('danger', 'Error'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    class Meta:
        ordering = ['-created_at']