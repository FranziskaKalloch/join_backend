from uuid import uuid4 # 
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from contact_app.models import Contact
from django.utils.crypto import get_random_string

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer

from ..models import User

# im Frontend wird name (full_name) angenommen

class SignUpSerializer(serializers.ModelSerializer):
    """Validates registration data and creates a new user."""
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=6)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=6)
    full_name = serializers.CharField(max_length=255, write_only=True)
    privacy_policy = serializers.BooleanField(required=True, write_only=True)
    class Meta:
        model = User
        fields = ('full_name', 'email', 'password', 'confirm_password', 'privacy_policy')
        
    
    def validate(self, data):
        ''' Checks that the password and confirmation match and returns the validated data. '''
        if data['confirm_password']!= data['password']:
            raise serializers.ValidationError("Die Passwörter stimmen nicht überein")
        
        if len(data['full_name'].split()) < 2:
             raise serializers.ValidationError({"full_name": "Bitte gib Vor- und Nachnamen ein"})
        
        first_name, last_name = data["full_name"].split(maxsplit=1) # maxsplit=1 - höchstens einmal aufteilen
        if len(first_name) > 150:
            raise serializers.ValidationError({
                "first_name": "Der Vorname darf maximal 150 Zeichen haben"
            })
        
        if len(last_name) > 150:
            raise serializers.ValidationError({
                "last_name": "Der Nachname darf maximal 150 Zeichen haben"
                })
        
        privacy_policy = data['privacy_policy']
        if privacy_policy != True:
            raise serializers.ValidationError({
                "privacy_policy": "Privacy Policy muss ausgewählt werden"
                })
        
        return data
    
    def validate_email(self, value):
        """Reject addresses already used by a user or a demo contact."""
        email = value.strip().lower()
        if (User.objects.filter(email__iexact=email).exists()
                or Contact.objects.filter(email__iexact=email).exists()):
            raise serializers.ValidationError("This email address is already in use.")
        return email

    def create(self, data):
        """Create the user and linked contact together or roll back both."""
        first_name, last_name = data['full_name'].split(maxsplit=1)
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    email=data['email'], password=data['password'],
                    first_name=first_name, last_name=last_name,
                )
                Contact.objects.create(
                    user=user, first_name=first_name, last_name=last_name,
                    email=user.email, phone="",
                )
        except IntegrityError:
            raise serializers.ValidationError({
                "email": "Registration could not be completed. The email may already be in use."
            })
        return user


class CurrentUserSerializer(serializers.ModelSerializer):
    """Expose the authenticated user's profile without credentials or tokens."""
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    contact_id = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'full_name', 'is_guest', 'contact_id')
        read_only_fields = fields

    def get_contact_id(self, user) -> int | None:
        """Return the linked contact ID, including None for guests or older accounts."""
        return Contact.objects.filter(user=user).values_list('id', flat=True).first()


class LoginSerializer(TokenObtainPairSerializer):
    '''  '''
    def validate(self, data):
        response_data = super().validate(data)
        
        response_data['user'] = {
            "id": self.user.id,
            "full_name": self.user.get_full_name()
        }
        
        return response_data
    
class GuestLoginSerializer(serializers.Serializer):

    def create(self, validated_data):
        ''' Creates and returns a temporary guest user with an unusable password and a 24-hour expiry. '''
         
        expires_at = timezone.now() + timedelta(hours=24) # enthält einen zeitpunkt der 24h in der Zukunft liegt
        guest_uuid = uuid4().hex # generiert eine zufällige UUID | .hex -> liefert die UUID als Text | str() wäre eine weitere Möglichkeit, da würden aber die Bindestriche erhalten bleiben
        guest_email = f"Guest_{guest_uuid}@example.invalid" #f-Strings dürfen Leerzeichen enthalten. In dieser E-Mail-Adresse dürfen keine stehen, weil sie mit übernommen werden
    
        guest_user = User.objects.create_user(
            email= guest_email,
            first_name= "Guest",
            last_name= "User",
            password=None, # damit wird über den manager in set_password ein unbenutzbares Password gesetzt
            is_guest=True,
            expires_at=expires_at,
        )
    
        return guest_user

    # In create() legt man die Werte fest und diese werden an den UserManager übergeben, der das Gastkonto erstellt und speichert
    # Hier stammen die Werte aus der Backend-Logik statt aus den validated_data: feste Namen, eine zufällige erzeugte E-Mail Addresse, die Gastkennzeichnung und eine berechneter Ablaufzeitpunkt
    
    # wenn man vollständige Objektinstanzen auf Grund der validierten Daten zurückgeben möchte, muss eine oder beide Methoden implementiert werden-> create() und update()
    
    #request.data sind die Daten, der der Parser von Django von einer JSON Datei in Python Daten umwandelt.
    # Der Serializer prüft und verarbeitet diese Daten: Sind Pflichtfelder vorhanden, ist die E-Mail gültig, stimmen die Passwörter überein
    # Die Prüfung erfolgt in der validate() Methode, die durch is_valid() aufgerufen wird! 
    # Mit raise_exception=True wird bei diesem Fehler eine Ausnahme ausgelöst. Die View gibt HTTP 400 zurück, damit wird save() und create() nicht mehr ausgeführt
    # nach erfolgreichen is_valid() stehe die geprüften Werte in validated_data
    # erst der Aufruf von save() führt bei einem neuen Objekt die create() Methode aus un erstellt einen Benutzer
    
    # Deserialisieren bedeutet, eingehende Daten in interne, geprüfte Werte umzuwandeln
    
    # Serialisieren ist die Gegenrichtung: ein Benutzerobjekt wird in einfache Python-Daten für die Antwort umgewandelt. Der Renderer erzeugt daraus anschließend JSON