from django.db import models
from django.conf import settings

class Contact(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="contact") # SET_NULL: Wird das Benutzerkonto gelöscht, bleibt der Kontakt erhalten. null=True: Ein Kontakt darf ohne Benutzerverknüpfung gespeichert werden.
    first_name = models.CharField(max_length=150, blank=False, null=False)
    last_name = models.CharField(max_length=150, blank=False, null=False)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30)