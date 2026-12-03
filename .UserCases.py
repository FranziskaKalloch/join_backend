



class GuestLogin():
    pass
    ### Architektur-Konzept:
    
    # Kein Passwort/Keine E-Mail Verifizierung: Der Account wird beim Klick on the fly generiert
    # Rollenbasierte Rechte (role: guest) Bestimmte Endpunkte (z.B. Profil löschen, Zahlungsdaten ändern) werden über die normale Rechteprüfung gesperrt
    # Ablaufdatum (expiresAt): Nach z.B. 24h wird der Account samt zugehöriger Dummy Daten gelöscht
    
    ### MODEL
    
    # is_guest - Boolean - default: False
    # expiresAt - Date / Timestamp - Zeitpunkt, ab dem der Account ungültig ist und gelöscht werden darf (nullable)
    # email bei dir ein Pflichtfeld ist, generiere eine eindeutige Fake-Adresse wie guest_<uuid>@example.local.)
    
    ### Ablauf im BACKEND
    
    # es wird ein POST Endpunkt erstellt (POST /api/auth/guest)
    # es wird eine eindeutige UUID generiert (z.B. crypto.randomUUID)
    # Gast-User wird angelegt: speichere einen neuen User mit zufälligen Namen (z.B. Guest_8642, is_guest=True, role=Guest und expiresAt: now + 24h)
    # Dummy Daten verknüpfen: Falls die App ohne Startdaten leer aussieht (z. B. ein Projekt-Board oder Warenkorb), kopiere jetzt vordefinierte Template-Daten aus einer JSON-Datei und weise sie der neuen userId zu.
    # Token erzeugen: einen JWT TOken erstellen
    
class Basics():
    pass

### UUID       ->  Universally Unique Identifier 

## ist eine 128 Bit Kennung  (oft als 36-stellige Zeichenfolge aus Buchstaben, Zahlen und Bindestrichen dargestellt),
## sie dient dazu, Daten, GEräte oder Objekte weltweit eindeutig zu kennzeichnen.
# in Datenbanken dient sie als Primärschlüssel, wenn Daten aus verschiedenen Quellen zusammengeführt werden.
# Unterschied zur ID:
### die normale ID ist meist eine fortlaufende Zahl und wird von der Datenbank hochgezählt. Funktioniert wie ein Ticketautomat im Bürgeramt (1,2,3), jeder muss bei dem Automaten eine Nummer ziehen, damit keine Nummer doppelt vergeben wird
## Wenn aber ein System wächst und man plötzlich 5 Server in verschiedenen Ländern hat, müssen alle ständig bei der zentralen Datenbank abfragen, welche Nummer gerade dran ist. Das bremst das System aus
### während die UUID eine gigantische Zufallskombination ist, die überall sofort und ohne Absprache erzeugt werden kann
## eder Server oder jedes Smartphone würfelt sich einfach selbst eine extrem lange Nummer aus. Weil es so astronomisch viele Möglichkeiten gibt, zieht garantiert niemand dieselbe Nummer wie ein anderer – ganz ohne zentrale Absprache.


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


class GuestLoginSerializer():
    pass
    # is_guest wird auf True gesetzt - das reicht aber nicht aus, 
    # ... da ein gespeicherter User mit eigener ID benötigt wird, dem dann später die Tokens und die temporären Tasks/Kontakte zugewiesen werden können
    # access und refresh token wird erzeugt
    # tokens und benutzerdaten werden zurückgegeben
    # Das Usermodell verlangt E-Mail und Name - weil es im Model als Pflichtfelder angegeben wurde!
    # Serializer braucht daher keine EingabeFElder
    
    # Beim Klick auf "Guest Login" erstellt das Backend einen neuen benutzer in der Datenbank, dabei wird automatische gesetzt:
    # E-Mail - eine eindeutige technische Adresse - das ist ein automatisch erzeugter Platzhalter, der das Pflichtfeld des Models erfüllt | .invalid kennzeichnet dabei absichtlich eine nicht zustellbare Adresse
    # Vor- und Nachnamen - Platzhalter für den Gast
    # is_guest = True
    # Passwort: unbenutzbar
    # Die ID erzeugt Django beim Speichern automatisch
    
    # Es werden Dummy Daten erstellt 
    # Wenn sich mehrere Gäste gleichzeitig anmelden, dann wird bei jeder Anfrage eine uuid4() erneut aufgerufen
    # dadurch bekommt jeder Gast eine eigene technische E-Mail Adresse und beim Speichern eine eigene ID
    # Beispiel:
    # Gast A → guest-a81f…@example.invalid → Benutzer-ID 12
    # Gast B → guest-b92e…@example.invalid → Benutzer-ID 13
    # Die Namen dürfen bei beiden „Guest User“ sein, weil sie nicht eindeutig sein müssen
    # Eine UUID-Kollision ist extrem unwahrscheinlich. Zusätzlich verhindert unique=True in der Datenbank doppelte E-Mail-Adressen.