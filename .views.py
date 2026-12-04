class APIView():
    pass
# 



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
