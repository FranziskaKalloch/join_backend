# join_backend

## Benutzer und Kontakte

- `POST /api/sign-up/` erstellt Benutzer und verknüpften Kontakt gemeinsam in einer Transaktion. Die bisherige Antwort mit `full_name` und `email` bleibt erhalten. Bei bereits verwendeter E-Mail (Benutzer oder Kontakt, unabhängig von Groß-/Kleinschreibung) wird HTTP 400 zurückgegeben; vorhandene Kontakte werden nicht automatisch verknüpft oder verändert.
- `GET /api/auth/user/` liefert für die aktuelle Cookie-Anmeldung `id`, `email`, `first_name`, `last_name`, `full_name`, `is_guest` und `contact_id`. Ohne gültige Anmeldung antwortet der Endpunkt mit HTTP 401. Er akzeptiert keine Änderungen. Gäste und ältere Konten ohne Kontakt erhalten `contact_id: null`; es erfolgt keine automatische Nachverknüpfung alter Konten.
- `GET/POST /api/contact/` und `GET/PUT/PATCH /api/contact/<id>/` verwalten die gemeinsame Kontaktliste. `user_id` wird ausschließlich lesend ausgegeben. Kontaktdaten sind Adressbuchdaten: Ihre Bearbeitung ändert keine Anmeldedaten des verknüpften Benutzerkontos.
- Telefonnummern sind optional. Für angegebene Nummern gilt weiterhin die vorhandene Validierung.
- Aufgaben dürfen allen bestehenden Demo-Kontakten zugewiesen werden, auch ohne Benutzerkonto. Unbekannte Kontakt-IDs werden weiterhin abgelehnt.
- Kontaktlöschen erfolgt nur lokal in Angular. Es gibt keinen Kontakt-DELETE-Endpunkt (HTTP 405); erneutes Laden zeigt den Kontakt wieder. Benutzerkonto und Aufgaben-Zuweisungen bleiben erhalten.
- Gäste verwenden dieselbe Demo und Kontaktliste. Ihr Logout entfernt ihr temporäres Konto, keine Demo-Kontakte.

### Lokale Einrichtung und Prüfung

```sh
python manage.py migrate
python manage.py test
```

Die Migration `contact_app/0003_allow_optional_phone.py` macht Telefonnummern optional. Sie löscht keine Kontakte. Die Angular-Anbindung und die Echtzeit-Synchronisierung sind separate Arbeitspakete.


## CSRF-Schutz

Alle schreibenden Anfragen unter `/api/` werden vor der Verarbeitung durch Djangos CSRF-Prüfung geschützt, einschließlich Registrierung, Login, Gastlogin, Refresh und Logout. Die Middleware `core.csrf.ApiCsrfViewMiddleware` erweitert die vorhandene Django-Middleware und erzwingt die Prüfung auch für die von DRF normalerweise ausgenommenen APIViews. Normale Django-Ansichten wie das Admin-Login behalten den Standard-CSRF-Schutz.

### Ablauf für Angular oder einen API-Client

1. Vor dem ersten schreibenden Aufruf `GET /api/auth/csrf/` abrufen und Cookies übernehmen. Die Antwort enthält `csrfToken` und setzt den lesbaren Cookie `XSRF-TOKEN`. Dieser Endpunkt funktioniert auch ohne Anmeldung oder mit abgelaufenem Access-Cookie und darf nicht gecacht werden.
2. Bei `POST`, `PUT`, `PATCH` und `DELETE` den Header `X-XSRF-TOKEN` mitsenden. Als Wert ist der Cookie-Inhalt oder das maskierte `csrfToken` aus der JSON-Antwort gültig. Der zugehörige CSRF-Cookie muss ebenfalls übertragen werden.
3. Nach erfolgreichem Login oder Gastlogin wird das CSRF-Geheimnis gewechselt. Die Antwort enthält den neuen Cookie und ein neues `csrfToken`. Anschließende Anfragen müssen den aktuellen Wert verwenden; Refresh rotiert weiterhin die JWTs, aber nicht das CSRF-Geheimnis.
4. Fehlende, ungültige oder nicht passende CSRF-Tokens sowie unzulässige Origins führen zu HTTP 403 mit `code: "csrf_failed"`. Die angeforderte Änderung findet dabei nicht statt. Nicht pauschal jede 403-Antwort als CSRF-Fehler behandeln.

Die JWT-Cookies `access` und `refresh` bleiben HttpOnly. Das CSRF-Token ist separat und darf vom Frontend gelesen werden. Lesende Anfragen benötigen keinen CSRF-Header; ihre bestehenden Anmeldeanforderungen bleiben bestehen.

Die Cookie- und Headernamen entsprechen Angular HttpClient. Bei relativen API-Adressen über dieselbe Origin (zum Beispiel über einen Entwicklungsproxy) kann dessen XSRF-Unterstützung den Header setzen. Die tatsächliche Angular-Anbindung ist noch umzusetzen. Bei getrennten Origins müssen Cookie-Übertragung und das gezielte Setzen des Headers zusätzlich eingerichtet werden; CORS wird durch diese Änderung nicht aktiviert. Tokens nur an das eigene Backend senden.

### Konfiguration

- `CSRF_COOKIE_SECURE=True` ist der Standard: Der Cookie wird über HTTPS übertragen. Nur für lokale HTTP-Entwicklung kann ausdrücklich `CSRF_COOKIE_SECURE=False` gesetzt werden. Die Secure-Einstellung der JWT-Cookies bleibt davon unberührt.
- `CSRF_TRUSTED_ORIGINS` ist standardmäßig leer. Falls das Frontend eine andere Origin nutzt, diese explizit mit Schema und Port in der Umgebung angeben, beispielsweise `http://localhost:4200`. Mehrere Origins werden durch Kommas getrennt. Das ersetzt keine CORS-Konfiguration und keine Tokenprüfung.
- Unter HTTPS prüft Django zusätzlich die Origin beziehungsweise, falls sie fehlt, den Referer. API-Clients sollen eine passende Origin oder einen passenden Referer mitsenden.

### Tests

```sh
python manage.py test auth_app.test_csrf
python manage.py test
```

Die CSRF-Integrationstests verwenden `APIClient(enforce_csrf_checks=True)`. Sie prüfen erfolgreiche Abläufe und Ablehnungen einschließlich Datenbestand und Gastlogout. Die übrigen Tests prüfen weiterhin ihre fachlichen Funktionen mit dem Standard-Testclient.
