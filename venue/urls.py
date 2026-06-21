from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('request/', views.request_venue, name='request_venue'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('cancel-request/<int:request_id>/', views.cancel_request, name='cancel_request'),
    path('room-schedule/', views.room_schedule, name='room_schedule'),  # <-- ADD THIS
    path('lab-manager/', views.lab_manager_dashboard, name='lab_manager_dashboard'),
    path('lecturer/', views.lecturer_dashboard, name='lecturer_dashboard'),
    path('availability/', views.venue_availability, name='availability'),
    path('import-timetable/', views.import_timetable, name='import_timetable'),
    path('import-venues/', views.import_venues, name='import_venues'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('approve/<int:request_id>/', views.approve_request, name='approve_request'),
    path('reject/<int:request_id>/', views.reject_request, name='reject_request'),
    path('release/<int:entry_id>/', views.release_room, name='release_room'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
]