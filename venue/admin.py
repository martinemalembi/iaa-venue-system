from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path
from django.contrib import messages
from django.utils import timezone
from .models import Venue, TimetableEntry, VenueRequest, VenueLog, UserProfile

@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ['name', 'building', 'capacity', 'venue_type', 'is_active']
    list_filter = ['venue_type', 'is_active']
    search_fields = ['name', 'building']

@admin.register(TimetableEntry)
class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ['module_name', 'venue', 'day', 'start_time', 'end_time', 'session_type', 'is_cancelled']
    list_filter = ['day', 'session_type', 'is_cancelled']
    search_fields = ['module_name', 'module_code', 'lecturer_name', 'groups']
    list_editable = ['is_cancelled']

class VenueRequestAdmin(admin.ModelAdmin):
    list_display = ['requester', 'venue', 'date', 'start_time', 'end_time', 'status']
    list_filter = ['status', 'request_type', 'date']
    search_fields = ['requester__username', 'venue__name', 'purpose']
    
    actions = ['approve_requests', 'reject_requests']
    
    def approve_requests(self, request, queryset):
        for venue_request in queryset:
            venue_request.status = 'approved'
            venue_request.reviewed_by = request.user
            venue_request.reviewed_at = timezone.now()
            venue_request.save()
            
            VenueLog.objects.create(
                venue=venue_request.venue,
                action='approved',
                user=request.user,
                details=f"Approved request by {venue_request.requester.username} for {venue_request.venue.name}"
            )
        self.message_user(request, f"{queryset.count()} request(s) approved successfully.")
    approve_requests.short_description = "Approve selected requests"
    
    def reject_requests(self, request, queryset):
        for venue_request in queryset:
            venue_request.status = 'rejected'
            venue_request.reviewed_by = request.user
            venue_request.reviewed_at = timezone.now()
            venue_request.save()
            
            VenueLog.objects.create(
                venue=venue_request.venue,
                action='rejected',
                user=request.user,
                details=f"Rejected request by {venue_request.requester.username} for {venue_request.venue.name}"
            )
        self.message_user(request, f"{queryset.count()} request(s) rejected successfully.")
    reject_requests.short_description = "Reject selected requests"

admin.site.register(VenueRequest, VenueRequestAdmin)

@admin.register(VenueLog)
class VenueLogAdmin(admin.ModelAdmin):
    list_display = ['venue', 'action', 'user', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['venue__name', 'user__username']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'registration_number', 'phone_number', 'cr_code']
    list_filter = ['role']
    search_fields = ['user__username', 'registration_number', 'cr_code']