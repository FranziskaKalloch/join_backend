from django.db import models
from django.conf import settings
from django.core.validators import RegexValidator

class Contact(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="contact") # SET_NULL: Wird das Benutzerkonto gelöscht, bleibt der Kontakt erhalten. null=True: Ein Kontakt darf ohne Benutzerverknüpfung gespeichert werden.
    first_name = models.CharField(max_length=150, blank=False, null=False)
    last_name = models.CharField(max_length=150, blank=False, null=False)
    email = models.EmailField(unique=True)
    phone = models.CharField(
        max_length=30,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"\A(?=(?:[0-9] ?){6,20}\Z)[0-9]+(?: [0-9]+)*\Z",
                message=(
                    "Phone number must contain 6 to 20 digits. "
                    "Only single spaces between digit groups are allowed."
                ),
            ),
        ],
    )
    
    def __str__(self):
        '''Return the contact's full name.'''
        return f"{self.first_name} {self.last_name}"

#Die Regel prüft:
# - 6 bis 20 Ziffern
# - Nur Ziffern und einzelne Leerzeichen zwischen Zifferngruppen
# - Keine führenden oder abschließenden Leerzeichen
# - Keine Buchstaben, Pluszeichen oder sonstigen Sonderzeichen