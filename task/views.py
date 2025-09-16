from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse, JsonResponse
from .serializers import TaskSerializer, UserSerializer
from .models import User, Task
from rest_framework.response import Response

from django.utils.timezone import now
from django.db.models import Count, Avg, F, ExpressionWrapper, DurationField
from datetime import timedelta

from django.db.models import Q


from django.core.mail import send_mail
from django.core.management.base import BaseCommand

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

def send_task_email(user, subject, message):
    send_mail(
        subject,
        message,
        "noreply@taskmanager.com",
        [user.email],
        fail_silently=False,
    )

def get_time_filtered_tasks(tasks, range_value):
    """Helper function to filter tasks by timeframe"""
    today = now().date()

    if range_value == "week":
        start_date = today - timedelta(days=7)
    elif range_value == "month":
        start_date = today - timedelta(days=30)
    elif range_value == "year":
        start_date = today - timedelta(days=365)
    else:
        # default to all tasks
        return tasks

    return tasks.filter(created_at__gte=start_date)


@api_view(["POST"])
def register_user(request):
    serializer = UserSerializer(data = request.data)
    if serializer.is_valid():
        user = serializer.save()
        return JsonResponse(UserSerializer(user).data, status = 200)
    return JsonResponse(serializer.errors, status = 400)

'''
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_all_staffs(request):
    print("User:", request.user.username)
    print("Is Superuser:", request.user.is_superuser)
    print("Is Admin:", getattr(request.user, "is_admin", None))
    print("Is Staff:", request.user.is_staff)

    return Response({"msg": "Debug test"})'''


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_all_staffs(request):
    if request.user.is_superuser:
        user = User.objects.filter(is_staff = True)
        serializer = UserSerializer(user, many=True)
        return JsonResponse(serializer.data, safe=False, status = 200)
    else:
        return JsonResponse({
            "error": "Only admins are allowed to access the info of all staffs"
        }, status = 400)
    

        
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_tasks(request):
    if request.user.is_superuser:
        serializer = TaskSerializer(data = request.data)
        if serializer.is_valid():
            serializer.save()
            return JsonResponse(serializer.data, status=200)
        return JsonResponse(serializer.errors, status = 400)
    

    else:
        return JsonResponse({
            "error": "Only admins are allowed to create tasks"
        }, status = 400)
    


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_all_tasks(request, id):
    try:
        user = User.objects.get(id = id)

        if request.user != user:
            return Response({
                "error": "Token does not match staff id"
                })
        if request.user.is_superuser:
            return Response({
                "error": "No superuser is assigned a task!"
                })
    except User.DoesNotExist:
        return Response({
            "error": "User does not exist!"
        }, status=400)
    task = Task.objects.filter(assigned_to = user)

    
    serializer = TaskSerializer(task, many=True)
    return Response(serializer.data, status=200)




@api_view(["GET"])
@permission_classes([IsAuthenticated])
def filter_tasks(request):
    status = request.query_params.get("status")
    priority = request.query_params.get("priority")
    deadline = request.query_params.get("deadline")  # YYYY-MM-DD

    # Base query: admin sees all, staff sees only theirs
    if request.user.is_superuser:
        tasks = Task.objects.all()
    else:
        tasks = Task.objects.filter(assigned_to=request.user)

    # Apply filters if provided
    if status:
        tasks = tasks.filter(status=status)
    if priority:
        tasks = tasks.filter(priority=priority)
    if deadline:
        tasks = tasks.filter(deadline=deadline)

    serializer = TaskSerializer(tasks, many=True)
    return Response(serializer.data, status=200)









@api_view(["GET"])
@permission_classes([IsAuthenticated])
def self_performance(request):
    """Staff can view their own performance"""
    range_value = request.GET.get("range", None)
    tasks = Task.objects.filter(assigned_to=request.user)

    # filter by timeframe
    tasks = get_time_filtered_tasks(tasks, range_value)

    total = tasks.count()
    completed = tasks.filter(status="completed").count()
    overdue = tasks.filter(deadline__lt=now(), status__in=["pending", "in_status"]).count()

    avg_time = tasks.filter(status="completed").annotate(
        duration=ExpressionWrapper(F("completed_at") - F("created_at"), output_field=DurationField())
    ).aggregate(Avg("duration"))["duration__avg"]

    return Response({
        "user": request.user.username,
        "range": range_value or "all_time",
        "tasks_assigned": total,
        "tasks_completed": completed,
        "completion_rate": f"{(completed / total * 100) if total else 0:.2f}%",
        "avg_completion_time": str(avg_time) if avg_time else "N/A",
        "overdue_tasks": overdue
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def staff_performance(request, staff_id):
    """Admins can view staff performance"""
    if not request.user.is_superuser:
        return Response({"error": "Only admins can view staff performance"}, status=403)

    try:
        staff = User.objects.get(id=staff_id, is_staff=True)
    except User.DoesNotExist:
        return Response({"error": "Staff not found"}, status=404)

    range_value = request.GET.get("range", None)
    tasks = Task.objects.filter(assigned_to=staff)

    # filter by timeframe
    tasks = get_time_filtered_tasks(tasks, range_value)

    total = tasks.count()
    completed = tasks.filter(status="completed").count()
    overdue = tasks.filter(deadline__lt=now(), status__in=["pending", "in_status"]).count()

    avg_time = tasks.filter(status="completed").annotate(
        duration=ExpressionWrapper(F("completed_at") - F("created_at"), output_field=DurationField())
    ).aggregate(Avg("duration"))["duration__avg"]

    return Response({
        "staff": staff.username,
        "range": range_value or "all_time",
        "tasks_assigned": total,
        "tasks_completed": completed,
        "completion_rate": f"{(completed / total * 100) if total else 0:.2f}%",
        "avg_completion_time": str(avg_time) if avg_time else "N/A",
        "overdue_tasks": overdue
    })





@receiver(post_save, sender=Task)
def notify_task_assignment(sender, instance, created, **kwargs):
    if created and instance.assigned_to:
        subject = f"New Task Assigned: {instance.title}"
        message = f"""
Hello {instance.assigned_to.username},

You have been assigned a new task:
- Title: {instance.title}
- Priority: {instance.priority}
- Deadline: {instance.deadline}

Please log in to your dashboard to view details.
        """
        send_task_email(instance.assigned_to, subject, message)


@receiver(pre_save, sender=Task)
def notify_task_status_change(sender, instance, **kwargs):
    if not instance.pk:
        return  # skip for new tasks

    old_task = Task.objects.get(pk=instance.pk)
    if old_task.status != instance.status and instance.assigned_to:
        subject = f"Task Status Updated: {instance.title}"
        message = f"""
Hello {instance.assigned_to.username},

The status of your task has changed:
- Task: {instance.title}
- Old Status: {old_task.status}
- New Status: {instance.status}

Keep up the good work!
        """
        send_task_email(instance.assigned_to, subject, message)


class Command(BaseCommand):
    help = "Send reminders for tasks nearing deadline"

    def handle(self, *args, **kwargs):
        today = now()
        reminder_date = today + timedelta(days=1)  # tasks due tomorrow
        tasks = Task.objects.filter(deadline__date=reminder_date.date(), status__in=["pending", "in_status"])

        for task in tasks:
            if task.assigned_to:
                subject = f"Reminder: Task '{task.title}' deadline approaching"
                message = f"""
Hello {task.assigned_to.username},

This is a reminder that your task is due soon:
- Task: {task.title}
- Deadline: {task.deadline}

Please complete it before the deadline.
                """
                send_task_email(task.assigned_to, subject, message)





# Create your views here.
