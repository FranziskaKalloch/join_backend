class APIView():
    pass

# Methode	Ablauf
# GET -> Liste	Alle Objekte laden → mit many=True serialisieren → serializer.data zurückgeben (200)
# GET Detail	Ein Objekt anhand der ID laden oder 404 → serialisieren → serializer.data zurückgeben (200)
# POST	Serializer mit data=request.data erstellen → validieren → speichern → serializer.data zurückgeben (201)
# PATCH	Bestehendes Objekt laden oder 404 → Serializer mit Objekt, data=request.data und partial=True erstellen → validieren → speichern → aktualisierte Daten zurückgeben (200)
# PUT	Wie PATCH, aber ohne partial=True: Alle erforderlichen beschreibbaren Felder müssen vorhanden sein
# DELETE	Bestehendes Objekt laden oder 404 → löschen → leere Antwort zurückgeben (204)

# Der wichtigste Unterschied beim Serializer:
# - Nur ein bestehendes Objekt übergeben: Daten ausgeben.
# - Nur Eingabedaten übergeben: Beim Speichern ein Objekt erstellen.
# - Bestehendes Objekt und Eingabedaten übergeben: Beim Speichern dieses Objekt aktualisieren.



class GenericAPIView():
    pass

# die GenericAPIView ist eine Erweiterung der APIView. 
# Sie bringt zusätzliche Hilfsmethoden mit, wie zum Beispiel get_queryset()
# 
# In der API VIew:              hier wird der Serilizer direkt über seine Klasse erstellt
# in der Generic API View:      die Serializer Klasse wird in serializer_class hinterlegt
#
# dabei ist serializer_class eine Einstellung & get_serializer eine Methode, die diese Einstellung verwendet

# serializer_class legt fest: „Welche Serializer-Klasse soll diese View benutzen?“
# Bei uns wäre das GuestLoginSerializer. Hier wird noch kein Serializer-Objekt erstellt.

# get_serializer() bedeutet: „Erstelle jetzt ein Objekt dieser Klasse.“
# Die Methode liest die hinterlegte Klasse und erstellt daraus eine Instanz. Dabei kannst du ihr die Eingabedaten übergeben.

# weitere Hilfsmethoden:
# queryset gibt ein Objekt für diese View zurück
# get_queryset() 
