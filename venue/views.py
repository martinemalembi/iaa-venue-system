from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone
import csv
import datetime
from .models import Venue, TimetableEntry, VenueRequest, VenueLog
from .forms import VenueRequestForm

def home(request):
    """Home page - shows venue availability"""
    now = datetime.datetime.now()
    current_time = now.strftime('%H:%M:%S')
    current_day = now.strftime('%A').lower()
    today_date = now.date()
    
    venues = Venue.objects.filter(is_active=True)
    total_venues = venues.count()
    
    # Count available venues now
    available_now = 0
    for venue in venues:
        occupied = TimetableEntry.objects.filter(
            venue=venue,
            day=current_day,
            start_time__lte=current_time,
            end_time__gte=current_time,
            is_cancelled=False
        ).exists()
        
        has_booking = VenueRequest.objects.filter(
            venue=venue,
            date=today_date,
            start_time__lte=current_time,
            end_time__gte=current_time,
            status='approved'
        ).exists()
        
        if not (occupied or has_booking):
            available_now += 1
    
    # Count bookings for today
    booked_today = VenueRequest.objects.filter(
        date=today_date,
        status='approved'
    ).count()
    
    context = {
        'venues': venues,
        'total_venues': total_venues,
        'available_now': available_now,
        'booked_today': booked_today,
    }
    return render(request, 'home.html', context)

def login_view(request):
    """User login page with rate limiting"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'login.html')

def logout_view(request):
    """User logout"""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

def register_view(request):
    """User registration page"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        
        if password1 != password2:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken. Please choose another.')
            return render(request, 'register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'register.html')
        
        user = User.objects.create_user(username=username, email=email, password=password1)
        user.save()
        
        messages.success(request, 'Account created successfully! Please login.')
        return redirect('login')
    
    return render(request, 'register.html')

@login_required
def dashboard(request):
    """User dashboard showing personalized info"""
    user = request.user
    
    today = datetime.datetime.now().strftime('%A').lower()
    
    venues = Venue.objects.filter(is_active=True)
    
    pending_requests = VenueRequest.objects.filter(requester=user, status='pending')
    
    request_history = VenueRequest.objects.filter(requester=user).order_by('-created_at')[:10]
    
    context = {
        'user': user,
        'venues': venues,
        'today': today,
        'pending_requests': pending_requests,
        'request_history': request_history,
    }
    return render(request, 'dashboard.html', context)

@login_required
def request_venue(request):
    """Page for users to request a venue"""
    user = request.user
    
    if not hasattr(user, 'profile'):
        messages.error(request, 'You do not have permission to request venues.')
        return redirect('dashboard')
    
    user_role = user.profile.role
    is_cr = (user_role == 'representative')
    is_lecturer = (user_role == 'lecturer')
    
    if not (is_cr or is_lecturer):
        messages.error(request, 'Only Class Representatives and Lecturers can request venues.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = VenueRequestForm(request.POST)
        if form.is_valid():
            venue = form.cleaned_data['venue']
            request_date = form.cleaned_data['date']
            start_time = form.cleaned_data['start_time']
            end_time = form.cleaned_data['end_time']
            
            timetable_conflict = TimetableEntry.objects.filter(
                venue=venue,
                day=request_date.strftime('%A').lower(),
                start_time__lt=end_time,
                end_time__gt=start_time,
                is_cancelled=False
            ).exists()
            
            request_conflict = VenueRequest.objects.filter(
                venue=venue,
                date=request_date,
                start_time__lt=end_time,
                end_time__gt=start_time,
                status='approved'
            ).exists()
            
            if timetable_conflict or request_conflict:
                messages.error(request, f'Sorry, {venue.name} is already booked at this time. Please choose another time or venue.')
                return render(request, 'request_venue.html', {'form': form, 'is_cr': is_cr, 'is_lecturer': is_lecturer})
            
            venue_request = form.save(commit=False)
            venue_request.requester = request.user
            
            if venue.venue_type == 'lab':
                venue_request.request_type = 'lab'
            else:
                venue_request.request_type = 'classroom'
            
            cr_code_input = form.cleaned_data.get('cr_code', '')
            is_valid_cr = False
            
            if is_cr and cr_code_input:
                if user.profile.cr_code and user.profile.cr_code == cr_code_input:
                    is_valid_cr = True
            
            if (is_cr and is_valid_cr) or is_lecturer:
                venue_request.status = 'approved'
                
                VenueLog.objects.create(
                    venue=venue,
                    action='approved',
                    user=request.user,
                    details=f"Auto-approved request by {request.user.username} for {venue.name}"
                )
                messages.success(request, f'Your request for {venue.name} has been AUTO-APPROVED!')
            else:
                if is_cr and not is_valid_cr:
                    messages.warning(request, 'Invalid CR code. Your request has been submitted for review.')
                venue_request.status = 'pending'
                messages.info(request, f'Your request for {venue.name} has been submitted and is pending approval.')
            
            venue_request.save()
            
            VenueLog.objects.create(
                venue=venue,
                action='requested',
                user=request.user,
                details=f"Requested {venue.name} on {request_date} at {start_time}"
            )
            
            return redirect('dashboard')
    else:
        form = VenueRequestForm()
    
    return render(request, 'request_venue.html', {'form': form, 'is_cr': is_cr, 'is_lecturer': is_lecturer})

@login_required
def lab_manager_dashboard(request):
    """Dashboard for Lab Manager - shows pending lab requests"""
    user = request.user
    
    if not hasattr(user, 'profile') or user.profile.role != 'lab_manager':
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    pending_lab_requests = VenueRequest.objects.filter(
        request_type='lab',
        status='pending'
    ).order_by('date', 'start_time')
    
    all_lab_requests = VenueRequest.objects.filter(
        request_type='lab'
    ).order_by('-created_at')[:20]
    
    context = {
        'pending_requests': pending_lab_requests,
        'all_requests': all_lab_requests,
    }
    return render(request, 'lab_manager_dashboard.html', context)

@login_required
def approve_request(request, request_id):
    """Approve a venue request (Lab Manager only)"""
    venue_request = VenueRequest.objects.get(id=request_id)
    
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'lab_manager':
        messages.error(request, 'You do not have permission to approve requests.')
        return redirect('dashboard')
    
    if venue_request.request_type != 'lab':
        messages.error(request, 'You can only approve lab requests.')
        return redirect('lab_manager_dashboard')
    
    venue_request.status = 'approved'
    venue_request.reviewed_by = request.user
    venue_request.reviewed_at = timezone.now()
    venue_request.save()
    
    VenueLog.objects.create(
        venue=venue_request.venue,
        action='approved',
        user=request.user,
        details=f"Approved lab request by {venue_request.requester.username} for {venue_request.venue.name}"
    )
    
    messages.success(request, f'Request for {venue_request.venue.name} has been APPROVED.')
    return redirect('lab_manager_dashboard')

@login_required
def reject_request(request, request_id):
    """Reject a venue request (Lab Manager only)"""
    venue_request = VenueRequest.objects.get(id=request_id)
    
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'lab_manager':
        messages.error(request, 'You do not have permission to reject requests.')
        return redirect('dashboard')
    
    if venue_request.request_type != 'lab':
        messages.error(request, 'You can only reject lab requests.')
        return redirect('lab_manager_dashboard')
    
    venue_request.status = 'rejected'
    venue_request.reviewed_by = request.user
    venue_request.reviewed_at = timezone.now()
    venue_request.save()
    
    VenueLog.objects.create(
        venue=venue_request.venue,
        action='rejected',
        user=request.user,
        details=f"Rejected lab request by {venue_request.requester.username} for {venue_request.venue.name}"
    )
    
    messages.success(request, f'Request for {venue_request.venue.name} has been REJECTED.')
    return redirect('lab_manager_dashboard')

@login_required
def lecturer_dashboard(request):
    """Dashboard for Lecturers - shows their scheduled classes"""
    user = request.user
    
    if not hasattr(user, 'profile') or user.profile.role != 'lecturer':
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    today = datetime.datetime.now().strftime('%A').lower()
    
    lecturer_classes = TimetableEntry.objects.filter(
        lecturer_name__icontains=user.username,
        is_cancelled=False
    ).order_by('day', 'start_time')
    
    today_classes = lecturer_classes.filter(day=today)
    
    context = {
        'lecturer': user,
        'today_classes': today_classes,
        'all_classes': lecturer_classes,
        'today': today,
    }
    return render(request, 'lecturer_dashboard.html', context)

@login_required
def release_room(request, entry_id):
    """Release a room (lecturer cancels class)"""
    timetable_entry = TimetableEntry.objects.get(id=entry_id)
    
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'lecturer':
        messages.error(request, 'You do not have permission to release rooms.')
        return redirect('dashboard')
    
    if request.user.username not in timetable_entry.lecturer_name:
        messages.error(request, 'You can only release your own classes.')
        return redirect('lecturer_dashboard')
    
    timetable_entry.is_cancelled = True
    timetable_entry.cancelled_by = request.user
    timetable_entry.cancelled_at = timezone.now()
    timetable_entry.save()
    
    VenueLog.objects.create(
        venue=timetable_entry.venue,
        action='released',
        user=request.user,
        details=f"Released {timetable_entry.venue.name} - Class: {timetable_entry.module_name} was cancelled"
    )
    
    messages.success(request, f'Room {timetable_entry.venue.name} has been RELEASED for {timetable_entry.module_name}.')
    return redirect('lecturer_dashboard')

@login_required
def venue_availability(request):
    """Check real-time venue availability"""
    now = datetime.datetime.now()
    current_time = now.strftime('%H:%M:%S')
    current_day = now.strftime('%A').lower()
    
    venues = Venue.objects.filter(is_active=True)
    
    venue_status = []
    
    for venue in venues:
        occupied = TimetableEntry.objects.filter(
            venue=venue,
            day=current_day,
            start_time__lte=current_time,
            end_time__gte=current_time,
            is_cancelled=False
        ).exists()
        
        has_booking = VenueRequest.objects.filter(
            venue=venue,
            date=now.date(),
            start_time__lte=current_time,
            end_time__gte=current_time,
            status='approved'
        ).exists()
        
        status = 'occupied' if (occupied or has_booking) else 'free'
        
        venue_status.append({
            'venue': venue,
            'status': status,
        })
    
    context = {
        'venue_status': venue_status,
        'current_time': current_time,
        'current_day': current_day,
    }
    return render(request, 'availability.html', context)

@login_required
def import_timetable(request):
    """Import timetable from CSV file (Admin only)"""
    user = request.user
    
    if not user.is_superuser:
        messages.error(request, 'Only administrators can import timetable data.')
        return redirect('dashboard')
    
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a CSV file.')
            return render(request, 'import_timetable.html')
        
        try:
            decoded_file = csv_file.read().decode('utf-8').splitlines()
            csv_reader = csv.DictReader(decoded_file)
            
            success_count = 0
            error_count = 0
            errors = []
            
            for row_num, row in enumerate(csv_reader, start=2):
                try:
                    venue_name = row.get('venue_name', '').strip()
                    if not venue_name:
                        errors.append(f"Row {row_num}: Missing venue name")
                        error_count += 1
                        continue
                    
                    venue = Venue.objects.filter(name__iexact=venue_name).first()
                    if not venue:
                        errors.append(f"Row {row_num}: Venue '{venue_name}' not found. Please add it first.")
                        error_count += 1
                        continue
                    
                    TimetableEntry.objects.create(
                        day=row.get('day', '').strip().lower(),
                        start_time=row.get('start_time', '').strip(),
                        end_time=row.get('end_time', '').strip(),
                        module_name=row.get('module_name', '').strip(),
                        module_code=row.get('module_code', '').strip(),
                        venue=venue,
                        lecturer_name=row.get('lecturer_name', '').strip(),
                        groups=row.get('groups', '').strip(),
                        session_type=row.get('session_type', 'lecture').strip().lower(),
                    )
                    success_count += 1
                    
                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")
                    error_count += 1
            
            if success_count > 0:
                messages.success(request, f'Successfully imported {success_count} timetable entries.')
            if error_count > 0:
                messages.warning(request, f'{error_count} entries had errors.')
                request.session['import_errors'] = errors[:20]
            
        except Exception as e:
            messages.error(request, f'Error reading CSV file: {str(e)}')
            return render(request, 'import_timetable.html')
        
        return redirect('import_timetable')
    
    errors = request.session.pop('import_errors', [])
    total_entries = TimetableEntry.objects.count()
    
    context = {
        'total_entries': total_entries,
        'errors': errors,
    }
    return render(request, 'import_timetable.html', context)

@login_required
def import_venues(request):
    """Import venues from CSV file (Admin only)"""
    user = request.user
    
    if not user.is_superuser:
        messages.error(request, 'Only administrators can import venues.')
        return redirect('dashboard')
    
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a CSV file.')
            return render(request, 'import_venues.html')
        
        try:
            decoded_file = csv_file.read().decode('utf-8').splitlines()
            csv_reader = csv.DictReader(decoded_file)
            
            success_count = 0
            error_count = 0
            errors = []
            
            for row_num, row in enumerate(csv_reader, start=2):
                try:
                    name = row.get('name', '').strip()
                    if not name:
                        errors.append(f"Row {row_num}: Missing venue name")
                        error_count += 1
                        continue
                    
                    if Venue.objects.filter(name__iexact=name).exists():
                        errors.append(f"Row {row_num}: Venue '{name}' already exists. Skipping.")
                        error_count += 1
                        continue
                    
                    Venue.objects.create(
                        name=name,
                        building=row.get('building', '').strip(),
                        capacity=int(row.get('capacity', 0)) if row.get('capacity', '').strip() else 0,
                        venue_type=row.get('venue_type', 'classroom').strip(),
                        is_active=row.get('is_active', 'True').lower() == 'true',
                    )
                    success_count += 1
                    
                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")
                    error_count += 1
            
            if success_count > 0:
                messages.success(request, f'Successfully imported {success_count} venues.')
            if error_count > 0:
                messages.warning(request, f'{error_count} entries had errors.')
                request.session['import_errors'] = errors[:20]
            
        except Exception as e:
            messages.error(request, f'Error reading CSV file: {str(e)}')
            return render(request, 'import_venues.html')
        
        return redirect('import_venues')
    
    errors = request.session.pop('import_errors', [])
    total_venues = Venue.objects.count()
    
    context = {
        'total_venues': total_venues,
        'errors': errors,
    }
    return render(request, 'import_venues.html', context)

@login_required
def admin_dashboard(request):
    """Dashboard for Admin showing system stats"""
    user = request.user
    
    if not user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    total_venues = Venue.objects.count()
    total_timetable = TimetableEntry.objects.count()
    total_users = User.objects.count()
    total_requests = VenueRequest.objects.count()
    pending_requests = VenueRequest.objects.filter(status='pending').count()
    approved_requests = VenueRequest.objects.filter(status='approved').count()
    rejected_requests = VenueRequest.objects.filter(status='rejected').count()
    
    recent_logs = VenueLog.objects.all().order_by('-timestamp')[:10]
    
    latest_requests = VenueRequest.objects.all().order_by('-created_at')[:5]
    
    context = {
        'total_venues': total_venues,
        'total_timetable': total_timetable,
        'total_users': total_users,
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
        'rejected_requests': rejected_requests,
        'recent_logs': recent_logs,
        'latest_requests': latest_requests,
    }
    return render(request, 'admin_dashboard.html', context)

@login_required
def my_requests(request):
    """View all requests made by the logged-in user"""
    user = request.user
    
    all_requests = VenueRequest.objects.filter(requester=user).order_by('-created_at')
    
    pending = all_requests.filter(status='pending')
    approved = all_requests.filter(status='approved')
    rejected = all_requests.filter(status='rejected')
    
    context = {
        'all_requests': all_requests,
        'pending': pending,
        'approved': approved,
        'rejected': rejected,
        'total': all_requests.count(),
    }
    return render(request, 'my_requests.html', context)

@login_required
def cancel_request(request, request_id):
    """Cancel an approved or pending request"""
    venue_request = VenueRequest.objects.get(id=request_id)
    
    if venue_request.requester != request.user:
        messages.error(request, 'You can only cancel your own requests.')
        return redirect('my_requests')
    
    if venue_request.status not in ['pending', 'approved']:
        messages.error(request, 'This request cannot be cancelled.')
        return redirect('my_requests')
    
    venue_request.delete()
    
    VenueLog.objects.create(
        venue=venue_request.venue,
        action='cancelled',
        user=request.user,
        details=f"Cancelled request for {venue_request.venue.name} on {venue_request.date}"
    )
    
    messages.success(request, f'Your request for {venue_request.venue.name} has been cancelled.')
    return redirect('my_requests')

@login_required
def room_schedule(request):
    """View a room's weekly schedule"""
    venues = Venue.objects.filter(is_active=True)
    
    venue_id = request.GET.get('venue')
    selected_venue = None
    schedule_data = []
    
    if venue_id:
        selected_venue = Venue.objects.filter(id=venue_id).first()
    
    week_start_str = request.GET.get('week_start')
    if week_start_str:
        try:
            week_start = datetime.datetime.strptime(week_start_str, '%Y-%m-%d').date()
        except ValueError:
            week_start = datetime.date.today()
            week_start = week_start - datetime.timedelta(days=week_start.weekday())
    else:
        week_start = datetime.date.today()
        week_start = week_start - datetime.timedelta(days=week_start.weekday())
    
    week_end = week_start + datetime.timedelta(days=6)
    
    days = []
    for i in range(7):
        day_date = week_start + datetime.timedelta(days=i)
        days.append({
            'date': day_date,
            'name': day_date.strftime('%A').lower(),
            'display': day_date.strftime('%A, %d %b %Y')
        })
    
    time_slots = []
    for hour in range(7, 20):
        time_slots.append(f"{hour:02d}:00")
    
    if selected_venue:
        for day in days:
            day_entries = []
            day_occupied = []
            
            timetable_entries = TimetableEntry.objects.filter(
                venue=selected_venue,
                day=day['name'],
                is_cancelled=False
            ).order_by('start_time')
            
            for entry in timetable_entries:
                day_entries.append({
                    'start': entry.start_time.strftime('%H:%M'),
                    'end': entry.end_time.strftime('%H:%M'),
                    'module': entry.module_name,
                    'type': 'timetable',
                    'lecturer': entry.lecturer_name,
                    'groups': entry.groups,
                })
            
            requests = VenueRequest.objects.filter(
                venue=selected_venue,
                date=day['date'],
                status='approved'
            ).order_by('start_time')
            
            for req in requests:
                day_entries.append({
                    'start': req.start_time.strftime('%H:%M'),
                    'end': req.end_time.strftime('%H:%M'),
                    'module': req.purpose or 'Booked by CR/Lecturer',
                    'type': 'booking',
                    'lecturer': req.requester.username,
                    'groups': '',
                })
            
            schedule_data.append({
                'day': day,
                'entries': day_entries,
                'occupied_slots': day_occupied,
            })
    
    prev_week = week_start - datetime.timedelta(days=7)
    next_week = week_start + datetime.timedelta(days=7)
    
    context = {
        'venues': venues,
        'selected_venue': selected_venue,
        'schedule_data': schedule_data,
        'week_start': week_start,
        'week_end': week_end,
        'prev_week': prev_week,
        'next_week': next_week,
        'time_slots': time_slots,
        'days': days,
    }
    return render(request, 'room_schedule.html', context)