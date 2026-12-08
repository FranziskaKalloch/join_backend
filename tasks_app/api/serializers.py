from rest_framework import serializers

from ..models import Task, Subtask
class SubtaskListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subtask
        field = ('id', 'title', 'done') # soll nur die Felder ausgeben; die Verknüpfung zu task entsteht im Task Serializer; die ID dient für die Aktualisierung, damit das Backend weiß welcher Subtask abgehakt wurde
        

class TaskListSerializer(serializers.ModelSerializer):
    subtask = SubtaskListSerializer(many=True)
    class Meta:
        model = Task
        field = ('title', 'description', 'due_date', 'priority', 'category', 'assigned_to')