from django.db import models
from django.contrib.auth.models import User


class EmployeeProfile(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE)

    leave_balance = models.IntegerField(default=12)

    def __str__(self):
        return self.user.username


class LeaveRequest(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    employee = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    from_date = models.DateField()

    to_date = models.DateField()

    reason = models.TextField()

    days = models.IntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.username} - {self.status}"