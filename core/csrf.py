from functools import wraps # wraps übernimmt Metadaten einer Funktion für eine Wrapper-Funktion

from django.http import JsonResponse # erstellt eine HTTP Antwort mit JSON Inhalt
from django.middleware.csrf import CsrfViewMiddleware # Djangos vorhandene Implementierung des CSRF-Schutzes.
from django.views.csrf import csrf_failure as django_csrf_failure


class ApiCsrfViewMiddleware(CsrfViewMiddleware): # Es wird von der vorhandenen CSRF Logik von Django geerbt
    """Apply Django's CSRF checks to all API views, including DRF views."""

    def process_view(self, request, callback, callback_args, callback_kwargs): # Django ruft diese View auf, nachdem die passende View ermittelt wurde, aber bevor diese View ausgeführt wird!
        """Require CSRF verification even when DRF exempts its view callback.""" # request: die eingehende HTTP Anfrage, callback: die aufrufbare View
        if request.path_info.startswith("/api/"): #  # Die Sonderbehandlung gilt nur für Pfade unter /api/.
            original_callback = callback # # Wir merken uns die ursprüngliche View.

            @wraps(original_callback) # # Wir erstellen eine eigene Hülle um diese View.  # wraps übernimmt dabei ihre Metadaten und Attribute.
            def protected_callback(*args, **kwargs):
                return original_callback(*args, **kwargs)

            protected_callback.csrf_exempt = False
            callback = protected_callback
        return super().process_view(request, callback, callback_args, callback_kwargs)


def csrf_failure(request, reason=""):
    """Return a JSON error for API clients and Django's default page elsewhere."""
    if request.path_info.startswith("/api/"):
        return JsonResponse({
            "detail": "CSRF verification failed. Obtain a fresh token and try again.",
            "code": "csrf_failed",
        }, status=403)
    return django_csrf_failure(request, reason=reason)


############## ERKLÄRUNG #############

## Die Datei sorgt dafür, dass Django auch diese DRF API vor gefälschten Browseranfragen schützt.
# Zusätzlich liefert sie bei einem CSRF-Fehler eine JSON-Antwort, die Angular auswerten kann.

### Was ist CSRF und warum braucht ihr diesen Schutz? ###

# CSRF bedeutet Cross-Site Request Forgery, also eine über eine andere Website ausgelöste, gefälschte Anfrage.
# Beispiel:
# 1. Du bist bei Join angemeldet. Dein Browser besitzt das Cookie mit deinem Access-Token.
# 2. Du öffnest eine schädliche Website.
# 3. Diese versucht, deinen Browser eine Anfrage an Join senden zu lassen, beispielsweise zum Löschen einer Aufgabe.
# 4. Wenn die Cookie-Regeln das erlauben, schickt der Browser dein Login-Cookie mit.

# Die Anfrage könnte dadurch wie eine berechtigte Aktion von dir aussehen. Der Angreifer muss dein Cookie dafür nicht auslesen können. 
# Deshalb verhindert HttpOnly allein keinen CSRF-Angriff.

# Als zusätzlichen Nachweis verlangt Django bei schreibenden Anfragen einen CSRF-Token. 
# In diesem Projekt wird dieser typischerweise im Header X-XSRF-TOKEN übermittelt und gegen das CSRF-Cookie geprüft. 
# Eine fremde Website kann diesen Token normalerweise nicht auslesen. Django prüft außerdem die Herkunft der Anfrage. Django: CSRF-Schutz

### Was ist Middleware? ###

# Middleware ist eine Verarbeitungsschicht zwischen einer eingehenden Anfrage und der View. 
# Sie kann eine Anfrage prüfen und frühzeitig ablehnen. 
# Middleware kann auch Antworten bearbeiten, bevor sie an den Browser zurückgehen. Django: Middleware

## Ablauf ##

# 1. Browser sendet eine Anfrage
# 2. CSRF Middlware prüft die Anfrage
# 3. Bei Fehler: sofortige Antwort mit HTTP 403
# 4. Bei Erfolg: weitere Verabeitung bis zur View