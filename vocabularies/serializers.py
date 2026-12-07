from rest_framework import serializers
from .models import VocabularyItem

class VocabularySerializer(serializers.ModelSerializer):
    class Meta:
        model = VocabularyItem
        fields = '__all__'