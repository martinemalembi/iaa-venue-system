from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('request/', views.request_venue, name='request_venue'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('cancel-request/<int:request_id>/', views.cancel_request, name='cancel_request'),
    path('room-schedule/', views.room_schedule, name='room_schedule'),
    path('student-schedule/', views.student_schedule, name='student_schedule'),
    path('notifications/', views.notifications, name='notifications'),
    path('mark-notification-read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    path('lab-manager/', views.lab_manager_dashboard, name='lab_manager_dashboard'),
    path('lecturer/', views.lecturer_dashboard, name='lecturer_dashboard'),
    path('release/<int:entry_id>/', views.release_room, name='release_room'),
    path('uncancel-room/<int:cancellation_id>/', views.uncancel_room, name='uncancel_room'),  # <-- ADD THIS
    path('availability/', views.venue_availability, name='availability'),
    path('import-timetable/', views.import_timetable, name='import_timetable'),
    path('import-venues/', views.import_venues, name='import_venues'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('approve/<int:request_id>/', views.approve_request, name='approve_request'),
    path('reject/<int:request_id>/', views.reject_request, name='reject_request'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
]