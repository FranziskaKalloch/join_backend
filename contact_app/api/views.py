from django.shortcuts import get_object_or_404

from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView, ListCreateAPIView, UpdateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import ContactSerializer
from ..models import Contact
    
class ContactListCreateView(ListCreateAPIView): # übernimmt den Ablauf für eine GET & POST Anfrage: Daten ausgeben, ggf filtern oder paginieren
    ''' Lists contacts and allows authenticated users to create contacts. '''
    permission_classes = [IsAuthenticated]
    serializer_class = ContactSerializer
    queryset = Contact.objects.all()
      # Beim Aufruf des Endpunkts für den GET ABlauf
        # contacts = self.get_queryset()
        # serializer = self.get_serializer(contacts, many=True) # erstellt eine Instanz des eingestellten ContactSerializers, many=True bedeutet das mehrere Kontakte geladen werden
        # return Response(serializer.data)

class ContactRetrieveUpdateView(RetrieveUpdateAPIView): # übernimmt GEt and PATCH  für einen bestimmten Contact
    ''' Retrieves and updates an existing contact. PATCH changes only the provided fields and leaves all other fields unchanged. '''
    permission_classes = [IsAuthenticated]
    serializer_class = ContactSerializer
    queryset = Contact.objects.all()
    lookup_url_kwarg = "id" # Name des URL Parameter
    lookup_field = "id" # Name des suchfelds im Model, nicht der Wert
    # lookup_url_kwarg benennt den URL-Parameter; lookup_field benennt das Suchfeld im Model. Beide Angaben müssen Strings sein.
    # lookup_field bestimmt, in welchem Feld gesucht wird.
    # RetrieveUpdateAPIView kann somit einen einzelnen Kontakt abrufen und bearbeiten.
    

''' ANFANG der Erklärung
    CustomUpdateView wird nicht benutzt! Ist nur für das Verstädnis geschrieben, anstelle von der ContactUpdateView '''
class CustomUpdateView(APIView):
    def patch(self, request, id): # self ist die View Instanz, request enthält die Anfrage, bspw die Eingabefelder; id enthält den WErt aus dem URL Parameter z.B. 7
        contact = get_object_or_404(Contact, id=id) # Contact ist das Model; links id ist da Modelfeld und rechts Variable aus der URL (7)
        serializer = ContactSerializer(contact, data=request.data, partial=True) # partial=True erlaubt, einzelne Felder wegzulassen; data=request.data übergibt die eingegangenen Änderungen. Es muss contact übergeben werden, damit der Serializer weiß, welchen Datensatz er ändern muss
        serializer.is_valid(raise_exception=True) # Serializer prüft die Eingaben und bei Erfolg werden sie unter serializer.validated_data gespeichert
        serializer.save() # Jetzt werden die geprüften Änderungen gespeichert und die updated() Methode wird aufgerufen, der Modelserializer bringt sie bereits mit
        return Response(serializer.data, status=status.HTTP_200_OK) # API Antwort, serializer.data: den aktualisierten Kontaktdaten gemäß deiner fields-Auswahl, einschließlich ID.
# contact -> der bestehende Kontakt, der geändert werden soll
# data=request.data -> die gewünschten änderungen
''' ENDE der Erklärung'''