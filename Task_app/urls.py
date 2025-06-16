from django.urls import path
from . import views
from rest_framework.authtoken.views import obtain_auth_token


urlpatterns = [
    path('login/', obtain_auth_token, name='api_token_auth'),
    path("invite-staff/", views.invite_staff, name = 'invite_staff'),
    path("promote/", views.promote_staff, name = 'promote_staff'),
    path('tasks/', views.get_tasks, name='get_tasks'),
    path('tasks/create/', views.create_task, name='create_task'),
    path('tasks/<int:task_id>/', views.get_task, name='get_task'),
    path('tasks/<int:task_id>/update/', views.update_task, name='update_task'),
    path('tasks/<int:task_id>/delete/', views.delete_task, name='delete_task'),
    path('tasks/statistics/', views.task_statistics, name='task_statistics'),
    path('tasks/overdue/', views.overdue_tasks, name='overdue_tasks'),
    path('tasks/urgent/', views.urgent_tasks, name='urgent_tasks'),
    path('tasks/filter-options/', views.filter_options, name='filter_options'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('my-tasks/', views.my_tasks, name='my_tasks'),
]