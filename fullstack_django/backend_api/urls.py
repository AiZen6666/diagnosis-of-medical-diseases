from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SymptomViewSet, SymptomValueViewSet, DiseaseViewSet, DiseaseSymptomViewSet, DiseaseSymptomValueViewSet
from .views import diagnose
from .views import neural_diagnose

router = DefaultRouter()
router.register(r'symptoms', SymptomViewSet)
router.register(r'symptom-values', SymptomValueViewSet)
router.register(r'diseases', DiseaseViewSet)
router.register(r'disease-symptoms', DiseaseSymptomViewSet)
router.register(r'disease-symptom-values', DiseaseSymptomValueViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('diagnose/', diagnose), 
    path('neural-diagnose/', neural_diagnose),
]