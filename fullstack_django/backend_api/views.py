from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.decorators import api_view
import requests
from rest_framework.response import Response
from .models import Disease, Symptom, SymptomValue, DiseaseSymptom, DiseaseSymptomValue
from .serializers import (
    DiseaseSerializer,
    SymptomSerializer,
    SymptomValueSerializer,
    DiseaseSymptomSerializer,
    DiseaseSymptomValueSerializer
)

from rest_framework.decorators import action

class DiseaseViewSet(viewsets.ModelViewSet):
    queryset = Disease.objects.all()
    serializer_class = DiseaseSerializer

    @action(detail=True, methods=['get'])
    def symptoms(self, request, pk=None):
        disease = self.get_object()
        links = DiseaseSymptom.objects.filter(disease=disease)
        symptoms = [link.symptom for link in links]
        serializer = SymptomSerializer(symptoms, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='knowledge_check')
    def knowledge_check(self, request):
        data = []
        for disease in Disease.objects.all():
            disease_info = {
                'id': disease.id,
                'name': disease.name,
                'symptoms': []
            }
            symptoms = DiseaseSymptom.objects.filter(disease=disease)
            for ds in symptoms:
                has_values = DiseaseSymptomValue.objects.filter(
                    disease=disease,
                    symptom=ds.symptom
                ).exists()
                disease_info['symptoms'].append({
                    'id': ds.symptom.id,
                    'name': ds.symptom.name,
                    'has_values': has_values
                })
            data.append(disease_info)
        return Response(data)

class SymptomViewSet(viewsets.ModelViewSet):
    queryset = Symptom.objects.all()
    serializer_class = SymptomSerializer

class SymptomValueViewSet(viewsets.ModelViewSet):
    queryset = SymptomValue.objects.all()
    serializer_class = SymptomValueSerializer

    def get_queryset(self):
        if self.request.method == 'GET':
            symptom_id = self.request.query_params.get('symptom')
            if symptom_id:
                return self.queryset.filter(symptom_id=symptom_id)
            return self.queryset.none()
        return self.queryset 

class DiseaseSymptomViewSet(viewsets.ModelViewSet):
    queryset = DiseaseSymptom.objects.all()
    serializer_class = DiseaseSymptomSerializer

    @action(detail=False, methods=['delete'])
    def unlink(self, request):
        disease_id = request.data.get('disease')
        symptom_id = request.data.get('symptom')
        if disease_id and symptom_id:
            try:
                link = DiseaseSymptom.objects.get(disease_id=disease_id, symptom_id=symptom_id)
                link.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
            except DiseaseSymptom.DoesNotExist:
                return Response({'detail': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Missing parameters'}, status=status.HTTP_400_BAD_REQUEST)

    

class DiseaseSymptomValueViewSet(viewsets.ModelViewSet):
    queryset = DiseaseSymptomValue.objects.all()
    serializer_class = DiseaseSymptomValueSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        disease_id = self.request.query_params.get('disease')
        symptom_id = self.request.query_params.get('symptom')
        if disease_id and symptom_id:
            queryset = queryset.filter(disease_id=disease_id, symptom_id=symptom_id)
        return queryset

    @action(detail=False, methods=['delete'], url_path='bulk-delete')
    def bulk_delete(self, request):
        disease_id = request.data.get('disease')
        symptom_id = request.data.get('symptom')
        value_id = request.data.get('value')

        if not (disease_id and symptom_id and value_id):
            return Response({'error': 'disease, symptom и value обязательны'}, status=status.HTTP_400_BAD_REQUEST)

        deleted, _ = DiseaseSymptomValue.objects.filter(
            disease_id=disease_id,
            symptom_id=symptom_id,
            value_id=value_id
        ).delete()

        if deleted:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'error': 'Такое значение не найдено'}, status=status.HTTP_404_NOT_FOUND)
    
@api_view(['POST'])
def diagnose(request):
    inputs = request.data.get('inputs', [])
    from collections import defaultdict
    matches = defaultdict(int)

    for inp in inputs:
        dsv_matches = DiseaseSymptomValue.objects.filter(
            symptom_id=inp['symptom'],
            value_id=inp['value']
        )
        for match in dsv_matches:
            matches[match.disease.name] += 1

    if not matches:
        return Response({'diagnosis': 'Не удалось определить диагноз'})

    probable = sorted(matches.items(), key=lambda x: -x[1])
    return Response({'diagnosis': probable[0][0]})

@api_view(['POST'])
def diagnose(request):
    inputs = request.data.get('inputs', [])
    if not inputs:
        return Response({'error': 'Нет входных данных'}, status=status.HTTP_400_BAD_REQUEST)

    input_set = {(int(i['symptom']), int(i['value'])) for i in inputs}
    all_value_ids = {int(i['value']) for i in inputs}

    absent_value_ids = set(SymptomValue.objects.filter(value__iexact='отсутствует').values_list('id', flat=True))
    all_absent = all_value_ids.issubset(absent_value_ids)

    symptom_names = {s.id: s.name for s in Symptom.objects.all()}
    value_names = {v.id: v.value for v in SymptomValue.objects.all()}

    possible_diseases = list(Disease.objects.all())
    rejected_diseases = []

    for disease in list(possible_diseases):
        disease_knowledge = set(
            DiseaseSymptomValue.objects
            .filter(disease=disease)
            .values_list('symptom_id', 'value_id')
        )

        mismatch_reasons = []

        for symptom_id, value_id in input_set:
            if (symptom_id, value_id) not in disease_knowledge:
                expected_values = DiseaseSymptomValue.objects.filter(
                    disease=disease, symptom_id=symptom_id
                ).select_related('value')

                expected_names = [ev.value.value for ev in expected_values]

                mismatch_reasons.append(
                    f"Признак '{symptom_names.get(symptom_id)}' имеет значение '{value_names.get(value_id)}', "
                    f"но для диагноза '{disease.name}' допустимы: {', '.join(expected_names) or '—'}"
                )

        if mismatch_reasons:
            possible_diseases.remove(disease)
            rejected_diseases.append({
                'disease': disease.name,
                'rejected_by': mismatch_reasons
            })

    if all_absent and not possible_diseases:
        return Response({
            'possible_diseases': ['Здоров'],
            'rejected_diseases': rejected_diseases
        })

    results = {
        'possible_diseases': [d.name for d in possible_diseases],
        'rejected_diseases': rejected_diseases
    }

    return Response(results)

@api_view(['POST'])
def neural_diagnose(request):
    try:
        inputs = request.data.get('inputs', [])

        if not inputs:
            return Response({"error": "Нет входных данных."}, status=status.HTTP_400_BAD_REQUEST)

        # Формируем читаемый текст для нейросети
        symptoms_text = "\n".join(
            f"- {item.get('symptomName', 'Неизвестный признак')}: {item.get('valueName', 'Неизвестное значение')}"
            for item in inputs
        )

        prompt = f"""На основе следующих признаков и их значений, предположи возможные диагнозы:

{symptoms_text}

Ответ должен быть на русском языке и включать возможные диагнозы, а также краткое объяснение причин."""
        
        url = "https://api.intelligence.io.solutions/api/v1/chat/completions"

        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer io-v2-eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJvd25lciI6IjYxNDM1YWMyLWQ3ZmMtNDVjMy1iMDdhLTdjYTdiNzJiZDI3NiIsImV4cCI6NDg5OTUyODQ5OX0.MCOi8uTGbqdjsFYwkg1uV_6zvBpydLpr_amOiry517hHyAqyexJbRZ6m-HLnznw_B2V_2L_SsOF8ivDxhjQhAQ"
        }

        data = {
            "model": "deepseek-ai/DeepSeek-R1-Distill-Qwen-32B",
            "messages": [
                {
                    "role": "system",
                    "content": "Ты медицинский помощник, специализирующийся на диагностике заболеваний по симптомам. Отвечай на русском языке."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ], 
            "temperature": 0.7
        }

        response = requests.post(url, headers=headers, json=data) 
        print(response)

        if response.status_code == 200:
            reply = response.json()
            diagnosis = reply["choices"][0]["message"]["content"]
            info_text = diagnosis.split('</think>\n\n')[1]
            return Response({"diagnosis": info_text}, status=status.HTTP_200_OK)
        else:
            print("Ответ от DeepSeek:", response.text)
            return Response({
                "error": f"Ошибка от DeepSeek API: {response.status_code}",
                "detail": response.text 
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
