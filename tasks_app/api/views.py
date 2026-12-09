from rest_framework.views import APIView
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response

from ..models import Task, Subtask
from .serializers import TaskListSerializer, TaskDetailSerializer, TaskCreateSerializer

class TasksListCreateView(APIView):
    ''''''
    permission_classes = [IsAuthenticated]
    
    def get(self, request): # Ablauf: Tasks laden → serialisieren → Daten zurückgeben
        ''' Returns all tasks for authenticated users '''
        tasks = Task.objects.all() # ein QuerySet mit Task-Instanzen aus der Datenbank.
        serializer = TaskListSerializer(tasks, many=True) # Die Serializer Instanz wandelt Task in ausgebbare Datena aus
        return Response(serializer.data, status=status.HTTP_200_OK) # Die Serializer Daten müssen übergeben werden
    
    def post(self, request): # beim erstellen müssen keine tasks geladen werden!
        ''' Validates the submitted data, creates a task, and returns it.'''
        serializer = TaskCreateSerializer(data=request.data) # Dem Serializer data=request.data übergeben. Ohne diese Daten hat er keine Eingaben zum Validieren.
        serializer.is_valid(raise_exception=True) 
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
class TaskRetrieveUpdateDeleteView(RetrieveUpdateDestroyAPIView): # Die Basisklasse RetrieveUpdateDestroyAPIView übernimmt bereits das Laden, Validieren, Speichern und Löschen.
    '''Retrieves, updates, or deletes a task for authenticated users.'''
    permission_classes = [IsAuthenticated]
    serializer_class = TaskDetailSerializer # legt fest welcher Serializer die Ausgabe und Eingabe verarbeiten soll
    queryset = Task.objects.all()
    lookup_url_kwarg = "id"
    lookup_field = "id"