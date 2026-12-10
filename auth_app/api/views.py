from django.shortcuts import render
from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.utils import timezone
from django.conf import settings # über settings greift man auf das selbst definierte Dictionary zu
from rest_framework_simplejwt.settings import api_settings # SimpleJWTs api_settings kombiniert die Einstellungen mit den Standardwerten der Bibliothek
# es prüft also zuerst meine eigenen Einträge für das jeweilige Dict und nutzt sonst die automatischen Standardwerte
# Anahnd der Lautzeit:
# django.conf.settings liest das Dictonary "SIMPLE_JWT", wenn ein Eintrag fehlt wird nichts geliefert [KEyError]
# api_settings liest meine vorgenommenen Einstellungen, ansonsten der SimpleJWT Standard, dann wird hier die Standardlaufzeit geliefert

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.generics import GenericAPIView, RetrieveAPIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed, TokenError, InvalidToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from .serializers import SignUpSerializer, LoginSerializer, GuestLoginSerializer, CurrentUserSerializer
from ..models import User
from .authentication import CookieJWTAuthentication


@method_decorator(never_cache, name="dispatch")
class CsrfTokenView(APIView):
    """Issue a CSRF cookie and masked token before the first write request."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        """Return a token even when no login or a stale access cookie exists."""
        return Response({"csrfToken": get_token(request)})


class SignUpView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    
    def post(self, request):
        ''' Validates registration data, creates a user, and returns HTTP 201. '''
        serializer = SignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        full_name = user.get_full_name()
        return Response({"full_name": full_name, "email": user.email}, status=status.HTTP_201_CREATED)

class CurrentUserView(RetrieveAPIView):
    """Return the profile of the user authenticated by the access cookie."""
    permission_classes = [IsAuthenticated]
    serializer_class = CurrentUserSerializer

    def get_object(self):
        """Use the authenticated user instead of accepting a user ID."""
        return self.request.user


class LoginView(TokenObtainPairView):
    ''' Authenticates a user and stores JWT tokens as HttpOnly cookies. '''
    serializer_class = LoginSerializer
    authentication_classes = []
    # die geerbte View nimmt bereits E-Mail und Passwort entgegen
    # Der LoginSerializer prüft über die Elternklasse die Zugangsdaten
    # Er ergänzt die Antwort um Benutzer ID und Namen 
    # Die View gibt Tokens und Benutzerdaten zurück
    
    def post(self, request, *args, **kwargs):
        ''' Runs the inherited login and adds authentication cookies. '''
        response = super().post(request, *args, **kwargs) # super().post(...) führt den vorhandenen Login aus.
        
        if response.status_code == status.HTTP_200_OK: # response enthält die erfolgreiche Antwort. Darin befinden sich zunächst access, refresh und die von deinem Serializer ergänzten Benutzerdaten.
            access_token = response.data.pop("access") # pop() liest einen Wert und entfernt seinen Eintrag aus dem Dictionary. nur aus dem JSON-Antwortkörper. Die geerbte Login-Methode liefert die Tokens zunächst im JSON.
            refresh_token = response.data.pop("refresh")
            rotate_token(request)
            response.data["csrfToken"] = get_token(request)
            
            response.set_cookie(
                key="access", 
                value=access_token,
                max_age=api_settings.ACCESS_TOKEN_LIFETIME.total_seconds(),
                httponly=True,
                samesite="Lax",
                secure=True,
            )

            response.set_cookie(
                key="refresh",
                value=refresh_token,
                max_age=api_settings.REFRESH_TOKEN_LIFETIME.total_seconds(),
                httponly=True,
                samesite="Lax",
                secure=True,
            )

        return response
    

class GuestLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny] # gives an unrestricted access 
    
    def post(self, request):
        '''Creates a temporary guest user and sets access and refresh tokens as HttpOnly cookies.'''
        serializer = GuestLoginSerializer(data=request.data) # Serializer Instanz wird erstellt und ihm werden die Daten des Benutzers übergeben. Hier wird ein leeres Dictonary übergeben, weil der Gast nichts ausfüllt
        serializer.is_valid(raise_exception=True) # danach werden die Daten vom Serializer validiert und in validated_data gespeichert, bei einem Validierungsfehler wird HTTP 400 ausgegeben
        user = serializer.save() # die Save Methode wird aufgerufen, damit wird die create() Methode aufgereufen, die den Gast erstellt, speichert und zurückgibt
        # Die Varialbe User enthält nun den gespeicherten Gastnutzer samt ID 
        
        refresh = RefreshToken.for_user(user) # Er erzeugt ein Refresh-Token-Objekt für deinen Gastbenutzer. | Das Objekt bringt die Eigenschaft access_token mit
        access = refresh.access_token # access enthält jetzt das Access-Token-Objekt für den Gast.
        
        rotate_token(request)
        response = Response({"csrfToken": get_token(request)}, status=status.HTTP_201_CREATED)
        
        response.set_cookie( # Die Settings liefern eine Zeitspanne, der Cookie braucht eine Sekundenanzahl.
            key="refresh",
            value=str(refresh),
            max_age=api_settings.REFRESH_TOKEN_LIFETIME.total_seconds(), #max_age erwartet die Dauer in Sekunden # es wird die Refresh konfigurierte Laufzeit in sekunden umgerechnet
            httponly=True, # verhindert das Auslesen der Cookies per JavaScript.
            samesite='Lax', # bestimmt, ob der Browser einen Cookie auch bei Anfragen mitsendet, die von einer anderen Website ausgehen.
            secure=True, # Soll der Browser den Cookie ausschließlich über HTTPS senden
        )
        response.set_cookie(
            key="access",
            value=str(access), # gibt den Token als Text zurück
            max_age=api_settings.ACCESS_TOKEN_LIFETIME.total_seconds(),
            httponly=True,
            samesite='Lax', # schränkt das Mitsenden bei Anfragen von fremden Websites ein.
            secure=True, # beschränkt die Übertragung auf HTTPS.
        )
        
        return response 
          

# Guests use the shared demo. Logout removes only their temporary account.

class RefreshTokenView(GenericAPIView): # die View fordert neue Tokens an. 
    permission_classes = [AllowAny]
    serializer_class = TokenRefreshSerializer # Diese View soll den TokenRefreshSerializer verwenden, dabei entsteht noch kein Serializer Objekt
    authentication_classes = []
    
    def post(self, request):
        ''' Validates the refresh token from its cookie and sets new access and refresh tokens as HttpOnly cookies. '''
        refresh_token = request.COOKIES.get("refresh") # hier wird der bishereige Refresh-Token aus der Anfrage geholt
        
        if not refresh_token:
            raise NotAuthenticated("Token nicht vorhanden")
        
        serializer = self.get_serializer(data={"refresh": refresh_token}) # „Erstelle jetzt eine Instanz der zuvor eingestellten Serializer-Klasse.“
         
        try: # Fehlerbehandlung - ein abgelaufener oder gesperrte Token kann einen SimpleJWT TokenError auslösen
            refresh_token_object = RefreshToken(refresh_token)
            user_id = refresh_token_object.get(api_settings.USER_ID_CLAIM)
            user = User.objects.filter(id=user_id).first() # first() liefert den gefundenen Benutzer oder None, falls das Konto bereits gelöscht wurde.
            
            if user is None:
                raise AuthenticationFailed("Benutzer nicht gefunden")
            
            if user.expires_at is not None and user.is_guest and user.expires_at <= timezone.now():
                raise AuthenticationFailed("Der Gastzugang ist abgelaufen")
            
            serializer.is_valid(raise_exception=True)
        except TokenError:
            raise InvalidToken({"detail": "Refresh-Token ist ungültig oder abgelaufen"})
        
        access_token = serializer.validated_data['access'] # Wir holen den neuen Access-Token, den der Serializer nach erfolgreicher Prüfung erzeugt hat.
        new_refresh_token = serializer.validated_data['refresh'] # 
        
        response = Response({"detail": "Access token wurde erneuert"}, status=status.HTTP_200_OK)
        
        response.set_cookie(
            key="access",
            value=access_token, 
            max_age=api_settings.ACCESS_TOKEN_LIFETIME.total_seconds(),
            httponly=True,
            samesite='Lax', 
            secure=True, 
        )
        
        response.set_cookie(
            key="refresh",
            value=new_refresh_token, 
            max_age=api_settings.REFRESH_TOKEN_LIFETIME.total_seconds(),
            httponly=True,
            samesite='Lax', 
            secure=True,
        )
        
        return response
        
       
class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def post(self, request):
        ''' Blacklists a valid refresh token, deletes the associated guest account, and clears authentication cookies. '''
        refresh_token = request.COOKIES.get("refresh") or request.data.get("refresh") # refresh Token aus dem Cookie lesen
        
        if refresh_token:
            try: # versuche diese Anweisung auszuführen, falls dabei ein Fehler auftritt wird der except Block ausgeführt
                refresh_token_object = RefreshToken(refresh_token) # prüft den empfangenen Token und erstellt daraus ein Python-Objekt. Es erzeugt keinen neuen Token.
                refresh_token_object.blacklist() # refresh token sperren, damit kein neuer angefordert werden kann
                user_id = refresh_token_object.get(api_settings.USER_ID_CLAIM) # Das liest die Benutzer-ID aus dem geprüften Token.
                guest_users = User.objects.filter(id=user_id, is_guest=True) # liefert  ein QuerySet, also eine Ergebnismenge.
                guest_users.delete() # das gefundene Gastkonto wird gelöscht
            except TokenError: # behandelt nur Tokenfehler, nicht jeden möglichen Fehler.
                pass
        
        response = Response({
            "detail": "Erfolgreich abgemeldet"
            },status=status.HTTP_200_OK)
        
        response.delete_cookie("access") # beide cookies über response löschen
        response.delete_cookie("refresh")
        
        return response