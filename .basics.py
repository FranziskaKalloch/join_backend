class TokenBasics():
    pass
    # Die Tokens werden für geschützte API-Anfragen gebraucht, beispielsweise zum Laden oder Erstellen von Aufgaben – auch ohne Neuladen der Seite:
    # Der Access-Token weist nach, welcher Benutzer die Anfrage stellt.
    # Der Refresh-Token ermöglicht einen neuen Access-Token, wenn der bisherige abgelaufen ist.
    
    # Der User wird zuerst gespeichert, damit seine Benutzer-ID feststeht und in den Tokens hinterlegt werden kann.

    #### LOGIN ####
    
    # 1. Das Frontend sendet E-Mail und Passwort des Users per POST an den Login Endpunkt (User A gibt seinen Zugangsdaten ein und klickt auf Login - das Frontend sendet die zugangsdaten an das Backend)
    # 2. Der Server prüft die Zugangsdaten
    #    Django prüft das eingegebene Passwort gegen den gespeicherte Passwort-Hash. Bei falschen Daten wird die ANmeldung abgelehnt
    # 3. Bei ERfolg erzeugt der Server einen Access-Token und einen Refresh-Token
    #    Beide enthalten unter anderem die Benutzer-ID und ein Ablaufdatum. Die Signatur schützt vor unbemerkten Änderungen.
    # 4. Der Server setzt beide TOkens als HttpOnly-Cookies an die Response
    #    Der Access-Token dient für geschützte Anfragen. Der Refresh-Token ermöglicht später einen neuen Access-Token.
    #    Eine „geschützte Anfrage“ ist eine Anfrage, die nur angemeldete Benutzer stellen dürfen, beispielsweise „Gib mir meine Aufgaben“. 
    #    Der Access-Token weist dabei nach, welcher Benutzer die Anfrage stellt.
    # 5. Der Browser speichert die Cookies. Das Frontend zeigt die Summary Seite
    #   JavaScript kann die HttpOnly-Cookies nicht lesen. Die Benutzerdaten kann das Backend separat im Antwortkörper liefern.
    
    ## es werden neue Daten abgerufen
    
    # 1. Das Frontend fordert beispielsweise die Aufgaben (Tasks) an. 
    # 2. Der Browser sendet den passenden Access-Cookie mit.
    #    Bei Anfragen zwischen unterschiedlichen Origins muss das Frontend Cookies ausdrücklich zulassen.
    # 3. Unsere Cookie-Authentifizierung liest den Access-Token aus.
    # 4. SimpleJWT prüft Signatur, Ablaufdatum und Tokentyp und ermittelt den Benutzer.
    #    Ein vorhandener Cookie allein beweist noch keine gültige Anmeldung.
    # 5. Das Backend prüft die Zugriffsrechte.
    #    Beim Gast dürfen nur Aufgaben aus seinem eigenen Bereich zurückgegeben werden. Auch sein Kontoablauf muss berücksichtigt werden.
    # 6. Der Server liefert die erlaubten Daten als JSON zurück.
    #    Bei Änderungen wie POST, PATCH oder DELETE prüfen wir zusätzlich den CSRF-Schutz, weil der Browser Cookies automatisch mitsendet.
    
    ## Access Token erneuern
    
    # 1. Eine geschützte Anfrage wird wegen eines abgelaufenen Access-Tokens abgelehnt.
    # 2. Das Frontend sendet eine POST-Anfrage an den Refresh-Endpunkt.
    #    Der Browser sendet den Refresh-Cookie mit.
    # 3. Das Backend liest und prüft den Refresh-Token.
    #    Er muss gültig und darf nicht gesperrt sein. Ein abgelaufenes Gastkonto darf ebenfalls keinen neuen Zugang erhalten.
    # 4. Das Backend erzeugt einen neuen Access-Token.
    #    Durch unsere aktivierte Rotation entsteht außerdem ein neuer Refresh-Token; der bisherige wird gesperrt.
    # 5. Die Response ersetzt beide Cookies im Browser.
    # 6. Das Frontend wiederholt die ursprüngliche Anfrage.
    #    Ist auch der Refresh-Token ungültig, muss sich der Benutzer erneut anmelden.

    #### Logout
    # 1. Das Frontend sendet eine POST-Anfrage an den Logout-Endpunkt.
    # 2. Das Backend sperrt den aktuellen Refresh-Token über die Blacklist.
    #    Damit kann er keine neuen Access-Tokens mehr beschaffen.
    # 3. Bei einem Gast löscht das Backend dessen temporäre Daten und Gastkonto.
    #    Zusätzlich brauchen wir die automatische Bereinigung für Gäste, die nur den Tab schließen.
    # 4. Die Response weist den Browser an, beide Cookies zu löschen.
    # 5. Das Frontend leert seine gespeicherten Benutzerdaten und Aufgaben und zeigt die Login-Seite.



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
    
class BasicSerializerKnowledge():
    pass
    ### Ablauf Registrierung
    
    # wenn man vollständige Objektinstanzen auf Grund der validierten Daten zurückgeben möchte, muss eine oder beide Methoden implementiert werden-> create() und update()
        
    #request.data sind die Daten, der der Parser von Django von einer JSON Datei in Python Daten umwandelt.
    # Der Serializer prüft und verarbeitet diese Daten: Sind Pflichtfelder vorhanden, ist die E-Mail gültig, stimmen die Passwörter überein
    # Die Prüfung erfolgt in der validate() Methode, die durch is_valid() aufgerufen wird! 
    # Mit raise_exception=True wird bei diesem Fehler eine Ausnahme ausgelöst. Die View gibt HTTP 400 zurück, damit wird save() und create() nicht mehr ausgeführt
    # nach erfolgreichen is_valid() stehe die geprüften Werte in validated_data
    # erst der Aufruf von save() führt bei einem neuen Objekt die create() Methode aus un erstellt einen Benutzer
        
    ### Deserialisieren bedeutet, eingehende Daten in interne, geprüfte Werte umzuwandeln
        
    ### Serialisieren ist die Gegenrichtung: ein Benutzerobjekt wird in einfache Python-Daten für die Antwort umgewandelt. Der Renderer erzeugt daraus anschließend JSON
    
    # Ein einfacher serializer.Serializer übernimmt keine Felder automatisch, wenn im Serializer keine Felder angegeben wurden,
    # das macht nur der ModelSerializer
    
    # Wenn der LoginSerializer keine EIngabefelder hat und eine leere Anfrage erhält, enthält validated_data nach erfolgreicher Validierung ein leeres Dictonary {}
    # in create() muss festgelegt werden, welche Werte das neue Konto bekommt. Der UserManager prüft beim Erstellen zusätzlich die Modelregeln.
    # 
    
    