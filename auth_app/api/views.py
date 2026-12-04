from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from .serializers import SignUpSerializer, LoginSerializer, GuestLoginSerializer 



class SignUpView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        ''' Validates registration data, creates a user, and returns HTTP 201. '''
        serializer = SignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        full_name = user.get_full_name()
        return Response({"full_name": full_name, "email": user.email}, status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    ''' Authenticates a user and returns JWT tokens with user details. '''
    serializer_class = LoginSerializer
    # die geerbte View nimmt bereits E-Mail und Passwort entgegen
    # Der LoginSerializer prüft über die Elternklasse die Zugangsdaten
    # Er ergänzt die Antwort um Benutzer ID und Namen 
    # Die View gibt Tokens und Benutzerdaten zurück
    
    

class GuestLoginView(APIView):
    '''  '''
    permission_classes = [AllowAny] # gives an unrestricted access 
    
    def post(self, request):
        ''' '''
        serializer = GuestLoginSerializer(data=request.data) # Serializer Instanz wird erstellt und ihm werden die Daten des Benutzers übergeben. Hier wird ein leeres Dictonary übergeben, weil der Gast nichts ausfüllt
        serializer.is_valid(raise_exception=True) # danach werden die Daten vom Serializer validiert und in validated_data gespeichert, bei einem Validierungsfehler wird HTTP 400 ausgegeben
        user = serializer.save() # die Save Methode wird aufgerufen, damit wird die create() Methode aufgereufen, die den Gast erstellt, speichert und zurückgibt
        # Die Varialbe User enthält nun den gespeicherten Gastnutzer samt ID 
        
        refresh = RefreshToken.for_user(user) # Er erzeugt ein Refresh-Token-Objekt für deinen Gastbenutzer. | Das Objekt bringt die Eigenschaft access_token mit
        access = refresh.access_token # access enthält jetzt das Access-Token-Objekt für den Gast.
        
        response = Response(status=status.HTTP_201_CREATED)
        
        response.set_cookie(
            key="refresh",
            value=str(refresh),
            max_age=None,
            httponly=True,
            samesite=None
        )
        response.set_cookie(
            key="access",
            value=str(access), # gibt den Token als Text zurück
            max_age=None,
            httponly=True,
            samesite=None
        )
        
        return response 
          
    
    
# Jeder Gast sieht nur seine eigenen Aufgaben
# Der Gast hat vollen Funktionsumfang innerhalb seines eigenen Bereichs -
# ... 
# Der Gast darf alles ausprobieren: anlegen, zuweisen und löschen
# Zum start bekommt er ein paar Beispieldaten, damit Board und Summary direkt etwas anzeigen
# Beim Logout wird wird sein Gastkonto und die zugehörigen Tasks gelöscht
# Es wird eine automatische Bereinigung benötigt, die nach einer festgelegten Zeit stattfindet - 
## ... da viele User einfach den Tab schließen. Damit findet kein zuverlässiger Logout statt, und die Daten würden sonst liegen bleiben
