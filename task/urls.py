from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from . import views

urlpatterns = [
    # JWT endpoints
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("register-user/", views.register_user, name = "create_new_staff"),
    path("get-all-staffs/", views.get_all_staffs, name= "get_all_staffs"),
    path("create-task/", views.create_tasks, name = "create_tasks"),
    path("get-all-tasks/<int:id>/", views.get_all_tasks, name="get-all-staffs" ),
    path("filter-tasks/", views.filter_tasks, name="filter_tasks"),
    path("performance/self/", views.self_performance, name="self-performance"),
    path("performance/staff/<int:staff_id>/", views.staff_performance, name="staff-performance")

]
