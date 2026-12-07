from rest_framework import serializers

import re # re prüft den Wert mit re.fullmatch()
from ..models import Contact


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ('id', 'first_name', 'last_name', 'email', 'phone')
        
    def validate_phone(self, value): # These methods take a single argument, which is the field value that requires validation. | value enthält die übermittelte Telefonnummer
        '''Validates the phone number format and digit count.'''
        
        numbers = value.replace(" ", "") # alle Leerzeichen entfernen
        
        
   # Your validate_<field_name> methods should return the validated value or raise a serializers.ValidationError. For example:     