from django.contrib import admin
from .models import Disease, Symptom, SymptomValue, DiseaseSymptom, DiseaseSymptomValue

admin.site.register(Disease)
admin.site.register(Symptom)
admin.site.register(SymptomValue)
admin.site.register(DiseaseSymptom)
admin.site.register(DiseaseSymptomValue)