from rest_framework import serializers

from ..models import Contact


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ('id', 'first_name', 'last_name', 'email', 'phone', 'user_id')
        read_only_fields = ('id', 'user_id')
        
   