from django.db import models
from django.contrib.auth.models import User

class Task(models.Model):

    STATUS = [
        ("pending", "Pending"),
        ("in_status", "In_Status"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled")
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    title = models.CharField(max_length=100)
    description = models.CharField(max_length = 100)
    published_date = models.DateField(auto_now_add=True)
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length = 20, choices = STATUS, default = "pending")
    priority = models.CharField(max_length = 20, choices=PRIORITY_CHOICES, default = "medium")
    deadline = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    




# Create your models here.
