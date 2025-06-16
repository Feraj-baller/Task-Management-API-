from django.shortcuts import render, get_object_or_404 
from django.http import HttpResponse, JsonResponse
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated


from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string

from django.utils import timezone
from django.utils.dateparse import parse_datetime
from datetime import datetime
from .models import Task


#NO 1
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def invite_staff(request):
    if request.user.is_staff:
        return Response({
            "message": "Only admins are allowed to add staffs"
        })
    
    email = request.data.get("email")

    if not email:
        return Response({
            "message" : "Email has not been inputed"
        }, status = 403)
    
    token = get_random_string(32)

    registration_link = f"http://your-domain.com/register/?token={token}"

    send_mail(
        subject="You're Invited!",
        message=f"Click this link to register: {registration_link}",
        from_email="admin@yourdomain.com",
        recipient_list=[email],
    )

    return Response({'msg': 'Invitation111111111 sent!'}, status=200)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def promote_staff(request):
    if not request.user.is_superuser:
        return Response({
            "message": "Only admins are allowed to promote staff"
        })
    try:
        username = request.data.get("username")
        user = User.objects.get(username= username)
        user.is_superuser = True
        user.save()
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)
    
# NO 2

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_task(request):
    if not request.user.is_staff:
        return Response({"message": "Only admins can create tasks"}, status=403)
    
    title = request.data.get("title")
    description = request.data.get("description", "")
    assigned_to_username = request.data.get("assigned_to")
    deadline_str = request.data.get("deadline")
    priority = request.data.get("priority", "medium")
    
    # Validation
    if not title:
        return Response({"message": "Title is required"}, status=400)
    if not assigned_to_username:
        return Response({"message": "assigned_to username is required"}, status=400)
    if not deadline_str:
        return Response({"message": "Deadline is required"}, status=400)
    
    # Validate assigned user
    try:
        assigned_user = User.objects.get(username=assigned_to_username)
    except User.DoesNotExist:
        return Response({"message": "Assigned user not found"}, status=404)
    
    # Parse deadline
    try:
        deadline = parse_datetime(deadline_str)
        if not deadline:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d")
            deadline = timezone.make_aware(deadline)
    except ValueError:
        return Response({
            "message": "Invalid deadline format. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"
        }, status=400)
    
    # Validate priority
    valid_priorities = ['low', 'medium', 'high', 'urgent']
    if priority not in valid_priorities:
        return Response({
            "message": f"Priority must be one of: {', '.join(valid_priorities)}"
        }, status=400)
    
    # Create task
    task = Task.objects.create(
        title=title,
        description=description,
        assigned_to=assigned_user,
        created_by=request.user,
        deadline=deadline,
        priority=priority
    )
    
    return Response({
        "message": "Task created successfully",
        "task": {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "assigned_to": task.assigned_to.username,
            "created_by": task.created_by.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "created_at": task.created_at.isoformat(),
            "is_overdue": task.is_overdue()
        }
    }, status=201)

#GET ALL TASKS WITH ADVANCED FILTERING
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_tasks(request):
    # ADMIN VIEW: Can see all tasks
    # STAFF VIEW: Can only see their assigned tasks
    if request.user.is_staff:
        tasks = Task.objects.all()
        user_role = "admin"
    else:
        tasks = Task.objects.filter(assigned_to=request.user)
        user_role = "staff"
    
    # FILTERING OPTIONS
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        valid_statuses = ['pending', 'in_progress', 'completed', 'cancelled']
        if status_filter in valid_statuses:
            tasks = tasks.filter(status=status_filter)
    
    # Filter by priority
    priority_filter = request.GET.get('priority')
    if priority_filter:
        valid_priorities = ['low', 'medium', 'high', 'urgent']
        if priority_filter in valid_priorities:
            tasks = tasks.filter(priority=priority_filter)
    
    # Filter by assigned user (Admin only)
    assigned_to_filter = request.GET.get('assigned_to')
    if assigned_to_filter and request.user.is_staff:
        tasks = tasks.filter(assigned_to__username=assigned_to_filter)
    
    # Filter by creator (Admin only)
    created_by_filter = request.GET.get('created_by')
    if created_by_filter and request.user.is_staff:
        tasks = tasks.filter(created_by__username=created_by_filter)
    
    # Filter by deadline range
    deadline_from = request.GET.get('deadline_from')
    deadline_to = request.GET.get('deadline_to')
    if deadline_from:
        try:
            from_date = parse_datetime(deadline_from)
            if not from_date:
                from_date = datetime.strptime(deadline_from, "%Y-%m-%d")
                from_date = timezone.make_aware(from_date)
            tasks = tasks.filter(deadline__gte=from_date)
        except ValueError:
            pass
    
    if deadline_to:
        try:
            to_date = parse_datetime(deadline_to)
            if not to_date:
                to_date = datetime.strptime(deadline_to, "%Y-%m-%d")
                to_date = timezone.make_aware(to_date)
            tasks = tasks.filter(deadline__lte=to_date)
        except ValueError:
            pass
    
    # Filter overdue tasks
    overdue_filter = request.GET.get('overdue')
    if overdue_filter and overdue_filter.lower() == 'true':
        overdue_tasks = []
        for task in tasks:
            if task.is_overdue():
                overdue_tasks.append(task.id)
        tasks = tasks.filter(id__in=overdue_tasks)
    
    # Filter by date created
    created_from = request.GET.get('created_from')
    created_to = request.GET.get('created_to')
    if created_from:
        try:
            from_date = parse_datetime(created_from)
            if not from_date:
                from_date = datetime.strptime(created_from, "%Y-%m-%d")
                from_date = timezone.make_aware(from_date)
            tasks = tasks.filter(created_at__gte=from_date)
        except ValueError:
            pass
    
    if created_to:
        try:
            to_date = parse_datetime(created_to)
            if not to_date:
                to_date = datetime.strptime(created_to, "%Y-%m-%d")
                to_date = timezone.make_aware(to_date)
            tasks = tasks.filter(created_at__lte=to_date)
        except ValueError:
            pass
    
    # Sorting
    sort_by = request.GET.get('sort_by', 'created_at')
    sort_order = request.GET.get('sort_order', 'desc')
    
    valid_sort_fields = ['created_at', 'updated_at', 'deadline', 'priority', 'status', 'title']
    if sort_by in valid_sort_fields:
        if sort_order == 'asc':
            tasks = tasks.order_by(sort_by)
        else:
            tasks = tasks.order_by(f'-{sort_by}')
    
    # Build task list
    task_list = []
    for task in tasks:
        task_list.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "assigned_to": task.assigned_to.username,
            "assigned_to_email": task.assigned_to.email,
            "created_by": task.created_by.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "is_overdue": task.is_overdue()
        })
    
    return Response({
        "tasks": task_list, 
        "count": len(task_list),
        "user_role": user_role,
        "applied_filters": {
            "status": status_filter,
            "priority": priority_filter,
            "assigned_to": assigned_to_filter if request.user.is_staff else None,
            "created_by": created_by_filter if request.user.is_staff else None,
            "deadline_from": deadline_from,
            "deadline_to": deadline_to,
            "overdue": overdue_filter,
            "created_from": created_from,
            "created_to": created_to,
            "sort_by": sort_by,
            "sort_order": sort_order
        }
    })

#GET SINGLE TASK
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_task(request, task_id):
    try:
        task = Task.objects.get(id=task_id)
    except Task.DoesNotExist:
        return Response({"message": "Task not found"}, status=404)
    
    if not request.user.is_staff and task.assigned_to != request.user:
        return Response({"message": "Permission denied"}, status=403)
    
    return Response({
        "task": {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "assigned_to": task.assigned_to.username,
            "assigned_to_email": task.assigned_to.email,
            "created_by": task.created_by.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "is_overdue": task.is_overdue()
        }
    })

#UPDATE TASK
@api_view(["PUT", "PATCH"])
@permission_classes([IsAuthenticated])
def update_task(request, task_id):
    try:
        task = Task.objects.get(id=task_id)
    except Task.DoesNotExist:
        return Response({"message": "Task not found"}, status=404)
    
    if not request.user.is_staff and task.assigned_to != request.user:
        return Response({"message": "Permission denied"}, status=403)
    
    # Admin can update everything, users can only update status
    if "title" in request.data:
        if not request.user.is_staff:
            return Response({"message": "Only admins can update title"}, status=403)
        task.title = request.data["title"]
    
    if "description" in request.data:
        if not request.user.is_staff:
            return Response({"message": "Only admins can update description"}, status=403)
        task.description = request.data["description"]
    
    if "assigned_to" in request.data:
        if not request.user.is_staff:
            return Response({"message": "Only admins can reassign tasks"}, status=403)
        try:
            assigned_user = User.objects.get(username=request.data["assigned_to"])
            task.assigned_to = assigned_user
        except User.DoesNotExist:
            return Response({"message": "Assigned user not found"}, status=404)
    
    if "status" in request.data:
        valid_statuses = ['pending', 'in_progress', 'completed', 'cancelled']
        if request.data["status"] not in valid_statuses:
            return Response({
                "message": f"Status must be one of: {', '.join(valid_statuses)}"
            }, status=400)
        
        old_status = task.status
        task.status = request.data["status"]
        
        if task.status == 'completed' and old_status != 'completed':
            task.completed_at = timezone.now()
        elif task.status != 'completed' and old_status == 'completed':
            task.completed_at = None
    
    if "priority" in request.data:
        if not request.user.is_staff:
            return Response({"message": "Only admins can update priority"}, status=403)
        valid_priorities = ['low', 'medium', 'high', 'urgent']
        if request.data["priority"] not in valid_priorities:
            return Response({
                "message": f"Priority must be one of: {', '.join(valid_priorities)}"
            }, status=400)
        task.priority = request.data["priority"]
    
    if "deadline" in request.data:
        if not request.user.is_staff:
            return Response({"message": "Only admins can update deadline"}, status=403)
        try:
            deadline = parse_datetime(request.data["deadline"])
            if not deadline:
                deadline = datetime.strptime(request.data["deadline"], "%Y-%m-%d")
                deadline = timezone.make_aware(deadline)
            task.deadline = deadline
        except ValueError:
            return Response({
                "message": "Invalid deadline format"
            }, status=400)
    
    task.save()
    
    return Response({
        "message": "Task updated successfully",
        "task": {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "assigned_to": task.assigned_to.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "updated_at": task.updated_at.isoformat(),
            "is_overdue": task.is_overdue()
        }
    })

#DELETE TASK (Admin Only)
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_task(request, task_id):
    if not request.user.is_staff:
        return Response({"message": "Only admins can delete tasks"}, status=403)
    
    try:
        task = Task.objects.get(id=task_id)
        task.delete()
        return Response({"message": "Task deleted successfully"})
    except Task.DoesNotExist:
        return Response({"message": "Task not found"}, status=404)

#MY TASKS
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_tasks(request):
    tasks = Task.objects.filter(assigned_to=request.user)
    
    status_filter = request.GET.get('status')
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    
    task_list = []
    for task in tasks:
        task_list.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "created_by": task.created_by.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "created_at": task.created_at.isoformat(),
            "is_overdue": task.is_overdue()
        })
    
    return Response({"my_tasks": task_list, "count": len(task_list)})

#ADMIN DASHBOARD (Admin Only)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_dashboard(request):
    if not request.user.is_staff:
        return Response({"message": "Admin access required"}, status=403)
    
    all_tasks = Task.objects.all()
    overdue_count = sum(1 for task in all_tasks if task.is_overdue())
    
    # Get all users with assigned tasks
    users_with_tasks = User.objects.filter(assigned_tasks__isnull=False).distinct()
    user_task_breakdown = []
    
    for user in users_with_tasks:
        user_tasks = all_tasks.filter(assigned_to=user)
        user_overdue = sum(1 for task in user_tasks if task.is_overdue())
        
        user_task_breakdown.append({
            "username": user.username,
            "email": user.email,
            "total_tasks": user_tasks.count(),
            "pending": user_tasks.filter(status='pending').count(),
            "in_progress": user_tasks.filter(status='in_progress').count(),
            "completed": user_tasks.filter(status='completed').count(),
            "overdue": user_overdue
        })
    
    dashboard_data = {
        "overview": {
            "total_tasks": all_tasks.count(),
            "pending_tasks": all_tasks.filter(status='pending').count(),
            "in_progress_tasks": all_tasks.filter(status='in_progress').count(),
            "completed_tasks": all_tasks.filter(status='completed').count(),
            "cancelled_tasks": all_tasks.filter(status='cancelled').count(),
            "overdue_tasks": overdue_count,
        },
        "priority_breakdown": {
            "low": all_tasks.filter(priority='low').count(),
            "medium": all_tasks.filter(priority='medium').count(),
            "high": all_tasks.filter(priority='high').count(),
            "urgent": all_tasks.filter(priority='urgent').count(),
        },
        "user_task_breakdown": user_task_breakdown,
        "recent_tasks": []
    }
    
    # Get 5 most recent tasks
    recent_tasks = all_tasks[:5]
    for task in recent_tasks:
        dashboard_data["recent_tasks"].append({
            "id": task.id,
            "title": task.title,
            "assigned_to": task.assigned_to.username,
            "status": task.status,
            "priority": task.priority,
            "deadline": task.deadline.isoformat(),
            "is_overdue": task.is_overdue()
        })
    
    return Response(dashboard_data)

#OVERDUE TASKS
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def overdue_tasks(request):
    if request.user.is_staff:
        tasks = Task.objects.all()
    else:
        tasks = Task.objects.filter(assigned_to=request.user)
    
    overdue_task_list = []
    for task in tasks:
        if task.is_overdue():
            overdue_task_list.append({
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "assigned_to": task.assigned_to.username,
                "created_by": task.created_by.username,
                "status": task.status,
                "priority": task.priority,
                "deadline": task.deadline.isoformat(),
                "created_at": task.created_at.isoformat(),
                "days_overdue": (timezone.now() - task.deadline).days
            })
    
    return Response({
        "overdue_tasks": overdue_task_list,
        "count": len(overdue_task_list)
    })

#URGENT TASKS
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def urgent_tasks(request):
    if request.user.is_staff:
        tasks = Task.objects.filter(priority='urgent').exclude(status='completed')
    else:
        tasks = Task.objects.filter(assigned_to=request.user, priority='urgent').exclude(status='completed')
    
    urgent_task_list = []
    for task in tasks:
        urgent_task_list.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "assigned_to": task.assigned_to.username,
            "status": task.status,
            "deadline": task.deadline.isoformat(),
            "created_at": task.created_at.isoformat(),
            "is_overdue": task.is_overdue()
        })
    
    return Response({
        "urgent_tasks": urgent_task_list,
        "count": len(urgent_task_list)
    })

#TASK STATISTICS
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def task_statistics(request):
    if request.user.is_staff:
        tasks = Task.objects.all()
        view_type = "admin"
    else:
        tasks = Task.objects.filter(assigned_to=request.user)
        view_type = "staff"
    
    overdue_count = sum(1 for task in tasks if task.is_overdue())
    
    stats = {
        "view_type": view_type,
        "total_tasks": tasks.count(),
        "status_breakdown": {
            "pending": tasks.filter(status='pending').count(),
            "in_progress": tasks.filter(status='in_progress').count(),
            "completed": tasks.filter(status='completed').count(),
            "cancelled": tasks.filter(status='cancelled').count(),
        },
        "priority_breakdown": {
            "low": tasks.filter(priority='low').count(),
            "medium": tasks.filter(priority='medium').count(),
            "high": tasks.filter(priority='high').count(),
            "urgent": tasks.filter(priority='urgent').count(),
        },
        "overdue_tasks": overdue_count,
        "completion_rate": round((tasks.filter(status='completed').count() / tasks.count() * 100), 2) if tasks.count() > 0 else 0
    }
    
    return Response(stats)

#FILTER OPTIONS 
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def filter_options(request):
    """Get available filter options for the frontend"""
    
    if request.user.is_staff:
        tasks = Task.objects.all()
        # Get all users who have been assigned tasks
        assigned_users = User.objects.filter(assigned_tasks__isnull=False).distinct().values_list('username', flat=True)
        created_by_users = User.objects.filter(created_tasks__isnull=False).distinct().values_list('username', flat=True)
    else:
        tasks = Task.objects.filter(assigned_to=request.user)
        assigned_users = [request.user.username]
        created_by_users = []
    
    filter_options = {
        "statuses": ['pending', 'in_progress', 'completed', 'cancelled'],
        "priorities": ['low', 'medium', 'high', 'urgent'],
        "assigned_users": list(assigned_users) if request.user.is_staff else [],
        "created_by_users": list(created_by_users) if request.user.is_staff else [],
        "sort_fields": ['created_at', 'updated_at', 'deadline', 'priority', 'status', 'title'],
        "sort_orders": ['asc', 'desc']
    }
    
    return Response(filter_options)





# Create your views here.
