import time
import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .serializers import QuestionSerializer, AnswerSerializer
from .utils import openai_service


logger = logging.getLogger(__name__)


@swagger_auto_schema(
    method='post',
    request_body=QuestionSerializer,
    responses={
        200: AnswerSerializer,
        400: 'Error en la solicitud',
        401: 'No autorizado',
        500: 'Error interno del servidor'
    },
    operation_description="Endpoint para hacer preguntas sobre el manual de Fedecacao usando GPT",
    operation_summary="Pregunta al manual de Fedecacao",
    tags=['GPT Assistant']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ask_question(request):
    """
    Endpoint para hacer preguntas sobre el manual de Fedecacao.
    
    Recibe una pregunta del usuario y retorna una respuesta generada por GPT
    basada en el manual de usuario de Fedecacao.
    """
    print("\n" + "="*50)
    print("=== ENDPOINT ASK_QUESTION LLAMADO ===")
    print(f"Usuario: {request.user.id_usuario}")
    print(f"Datos recibidos: {request.data}")
    
    try:
        start_time = time.time()
        print(f"Tiempo de inicio: {start_time}")
        
        # Validar datos de entrada
        print("Validando datos de entrada...")
        serializer = QuestionSerializer(data=request.data)
        if not serializer.is_valid():
            print(f"❌ Datos inválidos: {serializer.errors}")
            return Response(
                {"error": "Datos inválidos", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        question = serializer.validated_data['question']
        max_tokens = serializer.validated_data['max_output_tokens']
        print(f"✅ Datos validados - Pregunta: {question[:50]}..., Max tokens: {max_tokens}")
        
        logger.info(f"Usuario {request.user.id_usuario} pregunta: {question[:100]}...")
        
        # Realizar consulta a OpenAI
        print("Llamando a openai_service.ask_question...")
        try:
            answer, sources = openai_service.ask_question(question, max_tokens)
            print(f"✅ Respuesta de OpenAI recibida - Longitud: {len(answer)} chars, Fuentes: {len(sources)}")
        except Exception as e:
            print(f"❌ ERROR en OpenAI: {str(e)}")
            print(f"Tipo de error: {type(e)}")
            logger.error(f"Error en OpenAI: {str(e)}")
            return Response(
                {"error": "Error al procesar la pregunta. Inténtalo de nuevo más tarde."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        processing_time = time.time() - start_time
        print(f"Tiempo de procesamiento: {processing_time:.2f}s")
        
        # Preparar respuesta
        print("Preparando respuesta...")
        response_data = {
            "answer": answer,
            "sources": sources,
            "processing_time": round(processing_time, 2)
        }
        
        # Validar respuesta
        print("Validando respuesta...")
        response_serializer = AnswerSerializer(data=response_data)
        if response_serializer.is_valid():
            print("✅ Respuesta validada exitosamente")
            logger.info(f"Respuesta generada en {processing_time:.2f}s para usuario {request.user.id_usuario}")
            return Response(response_serializer.validated_data, status=status.HTTP_200_OK)
        else:
            print(f"❌ Error validando respuesta: {response_serializer.errors}")
            logger.error(f"Error validando respuesta: {response_serializer.errors}")
            return Response(
                {"error": "Error interno al procesar la respuesta"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    except Exception as e:
        print(f"❌ ERROR INESPERADO: {str(e)}")
        print(f"Tipo de error: {type(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        logger.error(f"Error inesperado: {str(e)}")
        return Response(
            {"error": "Error interno del servidor"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    responses={
        200: openapi.Response(
            description="Estado del servicio GPT",
            schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'status': openapi.Schema(type=openapi.TYPE_STRING),
                    'model': openapi.Schema(type=openapi.TYPE_STRING),
                    'file_configured': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                }
            )
        )
    },
    operation_description="Verifica el estado del servicio GPT",
    operation_summary="Estado del servicio GPT",
    tags=['GPT Assistant']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def service_status(request):
    """
    Endpoint para verificar el estado del servicio GPT.
    """
    try:
        import os
        
        status_info = {
            "status": "active",
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "file_configured": bool(os.environ.get("OPENAI_FILE_ID")),
            "api_key_configured": bool(os.environ.get("OPENAI_API_KEY")),
            "vector_store_configured": bool(os.environ.get("OPENAI_VECTOR_STORE_ID")),
            "vector_store_id": os.environ.get("OPENAI_VECTOR_STORE_ID", "No configurado")
        }
        
        return Response(status_info, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error verificando estado del servicio: {str(e)}")
        return Response(
            {"error": "Error al verificar estado del servicio"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
