from django.db import transaction
from rest_framework import serializers

from ..models import Task, Subtask
from contact_app.models import Contact
class SubtaskListSerializer(serializers.ModelSerializer):
    '''Serializes subtask IDs, titles, and completion states. '''
    id = serializers.IntegerField(required=False) # hier angeben, damit sie bei PATCH in validated_data landet
    class Meta:
        model = Subtask
        fields = ('id', 'title', 'done') # soll nur die Felder ausgeben; die Verknüpfung zu task entsteht im Task Serializer; die ID dient für die Aktualisierung, damit das Backend weiß welcher Subtask abgehakt wurde

class SubtaskCreateSerializer(serializers.ModelSerializer):
    '''Serializes new subtasks and returns their saved state.'''
    class Meta:
        model = Subtask
        fields = ('id', 'title', 'done')
        read_only_fields = ('id', 'done')

class TaskListSerializer(serializers.ModelSerializer):
    '''Serializes tasks with assigned contact IDs and nested subtasks.'''
    subtasks = SubtaskListSerializer(many=True, read_only=True) # das Model verwendet related_name="subtasks". Über diesen Namen findet der Serializer die zugehörigen Subtasks.
    class Meta:
        model = Task
        fields = ('id','title', 'description', 'due_date', 'priority', 'category', 'assigned_to', 'subtasks', 'created_at', 'status')

class TaskCreateSerializer(serializers.ModelSerializer):
    '''Validates and creates tasks with contact assignments and subtasks.'''
    subtasks = SubtaskCreateSerializer(many=True, required=False)
    class Meta:
        model = Task
        fields = (
            'id',
            'title',
            'description',
            'due_date',
            'priority',
            'category',
            'assigned_to',
            'subtasks',
            'created_at',
            'status',
        )
        read_only_fields = ('id', 'created_at')

    def validate_assigned_to(self, value):
        '''Validates that assigned contacts have a linked non-guest account.'''
        for contact in value:
            if contact.user_id is None:
                raise serializers.ValidationError(
                    "Assigned contacts must have a linked user account."
                )

            if contact.user.is_guest:
                raise serializers.ValidationError(
                    "Tasks cannot be assigned to guests."
                )

        return value

    @transaction.atomic
    def create(self, validated_data):
        """Creates a task, its contact assignments, and its subtasks atomically."""
        subtasks_data = validated_data.pop('subtasks', [])
        assigned_to_data = validated_data.pop('assigned_to', [])

        task = Task.objects.create(**validated_data)
        task.assigned_to.set(assigned_to_data)

        for subtask_data in subtasks_data:
            Subtask.objects.create(
                task=task,
                title=subtask_data['title'],
                done=False,
            )

        return task        

class TaskDetailSerializer(serializers.ModelSerializer):
    ''' Serializes task details and supports updates to task fields and subtask.'''
    subtasks = SubtaskListSerializer(many=True)
    class Meta:
        model = Task
        fields = ('id','title', 'description', 'due_date', 'priority', 'category', 'assigned_to', 'subtasks', 'created_at', 'status')
    
    @transaction.atomic # transaction.atomic() sorgt dafür, dass Task und Subtask-Änderungen gemeinsam gespeichert werden. Schlägt ein Schritt mit einer Exception fehl, werden die Änderungen innerhalb der Transaktion zurückgerollt.
    def update(self, instance, validated_data): # aktualisiert den bestehenden Datensatz (instance) mit validierten Daten, sobald serializer.save() aufgerufen wird, instance ist dabei der Task
        ''' Updates the task and submitted subtask completion states within a single transaction.'''
          # validated_data enthält die gerpüften Daten für den gesamten Task, darin steckt auch die Liste der Subtasks!!
          # Diese Liste müssen wir aus validated_data extrahieren, um auf die Subtasks zugreifen zu können. In subtasks_data ist nun eine Liste aller Subtasks. Jeder Subtask ist ein Dictonary. Mit einer Schleife können wir auf jeweils einen Eintrag aus dieser Liste zugreifen. Jeder Eintrag ist dann ein Dictonary!
        subtasks_data = validated_data.pop('subtasks', None) # Mit validated_data.pop() zieht man die verschachtelten Daten heraus, None, falls bei PATCH nicht mitgesendet)
        assigned_to_data = validated_data.pop('assigned_to', None)
      
        instance.title = validated_data.get('title', instance.title) # Verwende den übermittelten Titel. Wenn kein Titel übermittelt wurde, behalte den bisherigen.
        instance.description = validated_data.get('description', instance.description)
        instance.due_date = validated_data.get('due_date', instance.due_date)
        instance.priority = validated_data.get('priority', instance.priority)
        instance.category = validated_data.get('category', instance.category)
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        
        if assigned_to_data is not None: # assigned_to: Eine Many-to-many-Beziehung wird separat über ihren Beziehungsmanager verändert.
            instance.assigned_to.set(assigned_to_data)
        
        if subtasks_data is not None:
            self._update_subtasks(instance, subtasks_data)
                
        return instance
    
    def _update_subtasks(self, instance, subtasks_data):
        ''' Create and update submitted subtasks and delete those omitted from the list. '''
        retained_subtask = [] # Collect the IDs of all subtasks that should remain.
                    
        for subtask_data in subtasks_data: # Die Schleife verarbeitet zuerst das Dictionary mit ID 3, danach das mit ID 8.
            subtask_id = subtask_data.get("id") # Read the ID. A missing ID identifies a new subtask.
                        
            if subtask_id is None:
                if "title" not in subtask_data: # New subtasks must include a title.
                     raise serializers.ValidationError({"subtasks": "A new subtask must include a title."}) 
                            
                new_subtask = Subtask.objects.create( # Create the subtask and link it to the task being edited.
                    task = instance, # Zuordnung zum Task, im Model heisst die Verbindung zum übergeordneten Task "task", dass ist das Verknüpfungsfeld und rechts die instance, also der bestehende Task
                    title = subtask_data.get("title"),
                    done = subtask_data.get('done', False)
                )
                            
                retained_subtask.append(new_subtask.id) # Keep the newly created subtask when deleting omitted entries.
                            
                continue # The new subtask is saved. Continue with the next list entry.
                  
            try:  # Only look for existing subtasks belonging to this task.
                subtask = instance.subtasks.get(pk=subtask_id) # Sucht den gespeicherten Subtask mit dieser ID — ausschließlich unter den Subtasks des aktuellen Tasks. pk bezeichnet dessen Primärschlüssel, hier die ID.
            except Subtask.DoesNotExist:
                raise serializers.ValidationError({
                    "subtasks": f'Subtask {subtask_id} does not belong to this task'
                    })
            # Update submitted fields and preserve omitted values.
            subtask.done = subtask_data.get('done', subtask.done) # Übernimmt den übermittelten Erledigt-Status. Fehlt done, bleibt der bisherige Wert bestehen.
            subtask.title = subtask_data.get('title', subtask.title)
          
            subtask.save(update_fields=['done', 'title']) # update_fields ist ein Argument der Methode save(). Es legt fest, welche Felder in Django in der Datenbank aktualisiert wird
            retained_subtask.append(subtask.id) # Keep the existing subtask because it was included in the submitted list.
            
        instance.subtasks.exclude(id__in=retained_subtask).delete() # Lösche die Subtasks aus der Instance Task, deren IDs nicht in der Liste ist
        # id__in ist Djangos Schreibweise für „ID ist in dieser Liste“. Durch exclude() wählen wir diejenigen aus, deren IDs nicht darin stehen.
    
    def validate_assigned_to(self, value):
        ''' Validates that assigned contacts have a linked non-guest user account. '''
        for contact in value: # value enthält die ausgewählten Contact-Objekte. 
            if contact.user_id is None: # Bedeutung: „Hat dieser Kontakt kein Benutzerkonto?“ Falls ja, wird deine erste Fehlermeldung ausgelöst.
                raise serializers.ValidationError("Assigned contacts must have a linked user account.")
            if contact.user.is_guest: # Bedeutung: „Ist das Benutzerkonto dieses Kontakts ein Gastkonto?“ Falls ja, wird deine zweite Fehlermeldung ausgelöst.
                raise serializers.ValidationError("Tasks cannot be assigned to guests.")
            
        return value
    
# Fehlt dem Kontakt ein Benutzerkonto? | Prüfung in Python -> contact.user_id is None
# Ist das vorhandene Konto ein Gastkonto? | Prüfung on Python -> contact.user.is_guest
