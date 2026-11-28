from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone

from .models import EmployeeProfile, LeaveRequest


# Calculate leave days excluding Sundays
def calculate_leave_days(from_date, to_date):

    total_days = 0

    current_date = from_date

    while current_date <= to_date:

        # weekday() returns 6 for Sunday
        if current_date.weekday() != 6:
            total_days += 1

        current_date += timezone.timedelta(days=1)

    return total_days


# Employee and manager dashboard
@login_required
def dashboard(request):

    # Manager dashboard
    if request.user.is_staff:

        return redirect('manager_dashboard')

    # Create employee profile if it does not exist
    profile, created = EmployeeProfile.objects.get_or_create(
        user=request.user
    )

    leave_requests = LeaveRequest.objects.filter(
        employee=request.user
    ).order_by('-created_at')

    return render(request, 'leaves/employee_dashboard.html', {
        'profile': profile,
        'leave_requests': leave_requests
    })


# Apply leave
@login_required
def apply_leave(request):

    # Manager cannot apply for leave
    if request.user.is_staff:
        return redirect('manager_dashboard')

    if request.method == 'POST':

        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')
        reason = request.POST.get('reason')

        if not from_date or not to_date or not reason:

            messages.error(request, 'Please fill all fields.')

            return redirect('apply_leave')

        from_date = timezone.datetime.strptime(
            from_date, '%Y-%m-%d'
        ).date()

        to_date = timezone.datetime.strptime(
            to_date, '%Y-%m-%d'
        ).date()

        today = timezone.localdate()

        # Check past dates
        if from_date < today:

            messages.error(request, 'Past dates are not allowed.')

            return redirect('apply_leave')

        # Check date order
        if to_date < from_date:

            messages.error(request, 'Invalid date range.')

            return redirect('apply_leave')

        # Calculate leave days excluding Sundays
        days = calculate_leave_days(from_date, to_date)

        # Check overlapping requests
        overlapping = LeaveRequest.objects.filter(
            employee=request.user,
            status__in=['Pending', 'Approved'],
            from_date__lte=to_date,
            to_date__gte=from_date
        )

        if overlapping.exists():

            messages.error(
                request,
                'Leave dates overlap with an existing request.'
            )

            return redirect('apply_leave')

        # Create leave request
        LeaveRequest.objects.create(
            employee=request.user,
            from_date=from_date,
            to_date=to_date,
            reason=reason,
            days=days
        )

        messages.success(request, 'Leave applied successfully.')

        return redirect('dashboard')

    return render(request, 'leaves/apply_leave.html')


# Manager dashboard
@login_required
def manager_dashboard(request):

    if not request.user.is_staff:

        messages.error(request, 'Manager access only.')

        return redirect('dashboard')

    pending_requests = LeaveRequest.objects.filter(
        status='Pending'
    ).order_by('created_at')

    all_requests = LeaveRequest.objects.all().order_by('-created_at')

    return render(request, 'leaves/manager_dashboard.html', {
        'pending_requests': pending_requests,
        'all_requests': all_requests
    })


# Approve leave
@login_required
def approve_leave(request, leave_id):

    if not request.user.is_staff:

        return redirect('dashboard')

    leave = get_object_or_404(
        LeaveRequest,
        id=leave_id,
        status='Pending'
    )

    profile, created = EmployeeProfile.objects.get_or_create(
        user=leave.employee
    )

    # Check available balance
    if leave.days > profile.leave_balance:

        messages.error(
            request,
            f"Insufficient leave balance for {leave.employee.username}."
        )

        return redirect('manager_dashboard')

    # Deduct leave balance
    profile.leave_balance -= leave.days

    profile.save()

    # Approve leave
    leave.status = 'Approved'

    leave.save()

    messages.success(request, 'Leave approved successfully.')

    return redirect('manager_dashboard')


# Reject leave
@login_required
def reject_leave(request, leave_id):

    if not request.user.is_staff:

        return redirect('dashboard')

    leave = get_object_or_404(
        LeaveRequest,
        id=leave_id,
        status='Pending'
    )

    leave.status = 'Rejected'

    leave.save()

    messages.success(request, 'Leave rejected successfully.')

    return redirect('manager_dashboard')