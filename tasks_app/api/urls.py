from django.urls import path

from .views import TasksListCreateView, ContactRetrieveUpdateDeleteView

urlpatterns = [
    path('tasks/', TasksListCreateView.as_view(), name="tasks"), # GET und POST
    path('tasks/<int:id>/', ContactRetrieveUpdateDeleteView.as_view(), name="detail-task"), # GET, PATCH und DELETE
]
