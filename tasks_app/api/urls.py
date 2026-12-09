from django.urls import path

from .views import TasksListCreateView, TaskRetrieveUpdateDeleteView

urlpatterns = [
    path('tasks/', TasksListCreateView.as_view(), name="tasks"), # GET und POST
    path('tasks/<int:id>/', TaskRetrieveUpdateDeleteView.as_view(), name="detail-task"), # GET, PATCH und DELETE
]
