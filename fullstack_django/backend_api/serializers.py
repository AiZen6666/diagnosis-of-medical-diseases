from rest_framework import serializers
from .models import Disease, Symptom, SymptomValue, DiseaseSymptom, DiseaseSymptomValue

class DiseaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Disease
        fields = ['id', 'name']

class SymptomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Symptom
        fields = ['id', 'name']

class SymptomValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = SymptomValue
        fields = ['id', 'symptom', 'value', 'is_normal']

class DiseaseSymptomSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiseaseSymptom
        fields = ['id', 'disease', 'symptom']

class DiseaseSymptomValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiseaseSymptomValue
        fields = ['id', 'disease', 'symptom', 'value']