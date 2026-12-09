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

Die Migration `contact_app/0003_allow_optional_phone.py` macht Telefonnummern optional. Sie löscht keine Kontakte. Die Angular-Anbindung, der CSRF-Schutz und die Echtzeit-Synchronisierung sind separate Arbeitspakete.
