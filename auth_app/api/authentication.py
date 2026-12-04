# Beispiel: Der Gast öffnet das Board. Er braucht keine neuen Tokens, sondern seine Aufgaben. 
# Die Cookie-Authentifizierung prüft seinen vorhandenen Access-Token und erkennt ihn.

from rest_framework_simplejwt.authentication import JWTAuthentication
# die klasse kann bereits TOken prüfen
# den zugeörigen Benutzer ermitteln
# Benutzer und geprüften Token zurückgeben

from django.utils import timezone
from rest_framework_simplejwt.exceptions import AuthenticationFailed

class CookieJWTAuthentication(JWTAuthentication):

    def authenticate(self, request):
        '''Reads the access token from its cookie and returns the authenticated user and validated token, or None if no cookie is present.'''
        access_token = request.COOKIES.get("access")
        
        if access_token is None:
            return None
        else:
            token = self.get_validated_token(access_token)
            user = self.get_user(token)
        # Prüfung lehnt einen Gast ab, wenn sein Ablaufdatum erreicht oder überschritten ist.
        if user.expires_at is not None and user.is_guest and user.expires_at <= timezone.now():  # Ein Ablaufdatum ist eingetragen; user ist Gast und seine Ablaufzeit ist überschritten
            raise AuthenticationFailed 
            
        return user, token