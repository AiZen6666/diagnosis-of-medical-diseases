from django.db import models

class Disease(models.Model):
    name = models.CharField(max_length=255, unique=True)
    
    def __str__(self):
        return self.name

class Symptom(models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.name

class SymptomValue(models.Model):
    symptom = models.ForeignKey(Symptom, on_delete=models.CASCADE, related_name='values')
    value = models.CharField(max_length=255)
    is_normal = models.BooleanField(default=False) 

    def __str__(self):
        return f"{self.symptom.name}: {self.value}"

class DiseaseSymptom(models.Model):
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE)
    symptom = models.ForeignKey(Symptom, on_delete=models.CASCADE)
    
    class Meta:
        unique_together = ('disease', 'symptom')

    def __str__(self):
        return f"{self.disease.name} ↔ {self.symptom.name}"

class DiseaseSymptomValue(models.Model):
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE)
    symptom = models.ForeignKey(Symptom, on_delete=models.CASCADE)
    value = models.ForeignKey(SymptomValue, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('disease', 'symptom', 'value')

    def __str__(self):
        return f"{self.disease.name} ↔ {self.symptom.name}: {self.value.value}"
