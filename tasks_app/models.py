from django.db import models
from django.conf import settings


class Task(models.Model):
    class Priority(models.TextChoices): # mir class Priority(...) definiert man verfügbare Auswahlwerte. Dadurch entsteht noch kein Datenbankfeld. 
        URGENT = "urgent", "Urgent" # URGENT: Name der Choices im Python Code (Zugriff: Task.Priority.URGENT); "urgent": technischer Wert, der wird im Feld priority in der Datenbank gespeichert; "Urgend": Lesbare Bezeichnung, bsw. in einem Auswahlfeld im Django Admin
        MEDIUM = "medium", "Medium",
        LOW = "low", "Low"
        #     Datenbankwert, Anzeigewert | Zugriff: Task.Priority.URGENT
    
    class Category(models.TextChoices):
        TECHNICAL_TASK = "technicalTask", "Technical Task",
        USER_STORY = "userStory", "User Story"
        
    class Status(models.TextChoices):
        TODO = "todo", "To do", # gespeicherter Wert und ANzeigewert
        IN_PROGRESS = "inProgress", "in progress",
        AWAIT_FEEDBACK = "awaitFeedback","Await feedback",
        DONE = "done","Done"
    
    title = models.CharField(max_length=255, blank=False, null=False) 
    description = models.TextField(blank=True)
    due_date = models.DateField(blank=False, null=False)
    priority = models.CharField(choices=Priority.choices, max_length=6, default=Priority.MEDIUM)
    category = models.CharField(choices=Category.choices, blank=False, max_length=15)
    assigned_to = models.ManyToManyField("contact_app.Contact", blank=True, related_name="assigned_tasks") # related_name="assigned_tasks" legt den Namen für den zweiten Zugriff fest. 
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(choices=Status.choices, default=Status.TODO, max_length=13)
    # subtask = models.CharField(max_length=255) # wird nicht benötigt, da es im Subtask Model verbunden wurde
    
    def __str__(self):
        '''returns task title'''
        return f"{self.title}"
    
class Subtask(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="subtasks") #Jeder subtask gehört genau zu einem Task. 
    title = models.CharField(max_length=255)
    done = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.title}"
    
# Zugriff:

# task.assigned_to.all() liefert damit Kontakte, und contact.assigned_tasks.all() deren Aufgaben.

# task.subtasks.all() - Auf alle Subtasks eines Tasks zugreifen
# subtask.task        - Der Task eines Subtask

# Was bedeutet -> related_name="assigned_task" :  also vom Benutzer zu seinem Task!

# Das ist der Name für den Zugriff in die Gegenrichtung, also vom Benutzer zu seinem Tasks:
# - task.assigned_to.all()  -> Benutzer dieses Tasks
# - user.assigned_task.all() -> Tasks dieses Benutzers