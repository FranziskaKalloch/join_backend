from django.shortcuts import render

from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import ContactSerializer
from ..models import Contact


class ContactListView(ListAPIView): # übernimmt den Ablauf für eine GET Anfrage: Daten ausgeben, ggf filtern oder paginieren
    '''Returns all contacts for authenticated users.''' 
    permission_classes = [IsAuthenticated]
    serializer_class = ContactSerializer # hier wird nur festgelegt, welchen SErializer wir verwenden
    queryset = Contact.objects.all()
    
    # Beim Aufruf des Endpunkts für LISTAPIView vereinfacht diesen Ablauf:
    #
    # contacts = self.get_queryset()
    # serializer = self.get_serializer(contacts, many=True) # erstellt eine Instanz des eingestellten ContactSerializers, many=True bedeutet das mehrere Kontakte geladen werden
    # return Response(serializer.data)