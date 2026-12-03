from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import SignUpSerializer, LoginSerializer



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
    
    



class GuestLoginView():
    pass
# Jeder Gast sieht nur seine eigenen Aufgaben
# Der Gast hat vollen Funktionsumfang innerhalb seines eigenen Bereichs -
# ... 
# Der Gast darf alles ausprobieren: anlegen, zuweisen und löschen
# Zum start bekommt er ein paar Beispieldaten, damit Board und Summary direkt etwas anzeigen
# Beim Logout wird wird sein Gastkonto und die zugehörigen Tasks gelöscht
# Es wird eine automatische Bereinigung benötigt, die nach einer festgelegten Zeit stattfindet - 
## ... da viele User einfach den Tab schließen. Damit findet kein zuverlässiger Logout statt, und die Daten würden sonst liegen bleiben
