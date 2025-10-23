import os
import time
import logging
from typing import Tuple, List, Dict
from django.conf import settings
from django.core.cache import cache
from openai import OpenAI


logger = logging.getLogger(__name__)


class OpenAIService:
    """Servicio para manejar las interacciones con OpenAI"""
    
    def __init__(self):
        print("=== INICIALIZANDO OpenAIService ===")
        import openai
        print(f"Versión de OpenAI: {openai.__version__}")
        
        api_key = os.environ.get("OPENAI_API_KEY")
        print(f"API Key configurada: {'Sí' if api_key else 'No'}")
        if api_key:
            print(f"API Key (primeros 10 chars): {api_key[:10]}...")
        
        self.client = OpenAI(api_key=api_key)
        print("Cliente OpenAI creado exitosamente")
        print(f"Cliente tiene atributo 'responses': {hasattr(self.client, 'responses')}")
        
        self.reasoning_effort = os.environ.get("OPENAI_REASONING_EFFORT", "low")
        print(f"Reasoning effort: {self.reasoning_effort}")
        
        self.model = os.environ.get("OPENAI_MODEL", "gpt-5-mini")
        print(f"Modelo: {self.model}")
        
        self.file_id = os.environ.get("OPENAI_FILE_ID")
        print(f"File ID configurado: {'Sí' if self.file_id else 'No'}")
        if self.file_id:
            print(f"File ID: {self.file_id}")
        
        self.vector_store_id = os.environ.get("OPENAI_VECTOR_STORE_ID")
        print(f"Vector Store ID configurado: {'Sí' if self.vector_store_id else 'No'}")
        if self.vector_store_id:
            print(f"Vector Store ID: {self.vector_store_id}")
        print("=== FIN INICIALIZACIÓN ===\n")
        
    def get_or_create_vector_store(self) -> str:
        """Obtener Vector Store ID"""
        print("\n=== GET_OR_CREATE_VECTOR_STORE ===")
        
        # Si está configurado en las variables de entorno, usarlo directamente
        if self.vector_store_id:
            print(f"✅ Usando vector store de configuración: {self.vector_store_id}")
            logger.info(f"Usando vector store de configuración: {self.vector_store_id}")
            return self.vector_store_id
            
        print("❌ No hay vector store configurado en variables de entorno")
        
        # Si no, intentar obtenerlo del cache
        cache_key = f"openai_vector_store_{self.file_id}"
        print(f"Buscando en cache con key: {cache_key}")
        vector_store_id = cache.get(cache_key)
        
        if vector_store_id:
            print(f"✅ Vector store recuperado del cache: {vector_store_id}")
            logger.info(f"Vector store recuperado del cache: {vector_store_id}")
            return vector_store_id
            
        print("❌ No hay vector store en cache")
        
        # Como último recurso, crear uno nuevo (solo si no está configurado)
        try:
            print("⚠️ Intentando crear nuevo vector store...")
            logger.warning("No se encontró vector store configurado, creando uno nuevo...")
            
            # Crear nuevo vector store
            print("Creando vector store...")
            vs = self.client.vector_stores.create(name="kb: manual fedecacao")
            vector_store_id = vs.id
            print(f"Vector store creado con ID: {vector_store_id}")
            
            # Agregar archivo al vector store
            print(f"Agregando archivo {self.file_id} al vector store...")
            batch = self.client.vector_stores.file_batches.create(
                vector_store_id=vector_store_id, 
                file_ids=[self.file_id]
            )
            print(f"Batch creado con ID: {batch.id}")
            
            # Esperar a que se complete el procesamiento
            print("Esperando procesamiento del archivo...")
            while True:
                batch = self.client.vector_stores.file_batches.retrieve(
                    vector_store_id=vector_store_id, 
                    batch_id=batch.id
                )
                print(f"Estado del batch: {batch.status}, Conteo: {batch.file_counts}")
                if batch.status in ("completed", "failed", "cancelled"):
                    break
                logger.info(f"Procesando archivo... {batch.file_counts}")
                time.sleep(1)
                
            if batch.status != "completed":
                print(f"❌ Falló el procesamiento: {batch.status}")
                raise RuntimeError(f"Fallo al indexar archivo: {batch.status}")
                
            # Guardar en cache por 24 horas
            print(f"Guardando en cache: {vector_store_id}")
            cache.set(cache_key, vector_store_id, 60 * 60 * 24)
            logger.info(f"Vector store creado y cacheado: {vector_store_id}")
            print("✅ Vector store creado exitosamente")
            
            return vector_store_id
            
        except Exception as e:
            print(f"❌ ERROR creando vector store: {str(e)}")
            print(f"Tipo de error: {type(e)}")
            logger.error(f"Error creando vector store: {str(e)}")
            raise
    
    def ask_question(self, question: str, max_output_tokens: int = 800) -> Tuple[str, List[Dict]]:
        """Hacer una pregunta al modelo con cache de respuestas"""
        print(f"\n=== ASK_QUESTION ===")
        print(f"Pregunta: {question[:100]}...")
        print(f"Max tokens: {max_output_tokens}")
        
        # Generar clave de cache para la respuesta
        cache_key = f"openai_response_{hash(question)}_{max_output_tokens}"
        print(f"Cache key: {cache_key}")
        cached_response = cache.get(cache_key)
        
        if cached_response:
            print("✅ Respuesta recuperada del cache")
            logger.info("Respuesta recuperada del cache")
            return cached_response['answer'], cached_response['sources']
        
        print("❌ No hay respuesta en cache, generando nueva...")
        
        try:
            # Obtener vector store ID
            print("Obteniendo vector store ID...")
            vector_store_id = self.vector_store_id or self.get_or_create_vector_store()
            print(f"Vector store ID a usar: {vector_store_id}")
            
            # Usar la misma API que funciona en el código original
            print("Creando request con client.responses.create()...")
            print(f"Modelo: {self.model}")
            print(f"Vector store ID: {vector_store_id}")
            print(f"Reasoning effort: {self.reasoning_effort}")
            
            resp = self.client.responses.create(
                model=self.model,
                input=[{
                    "role": "user",
                    "content": [{"type": "input_text", "text": question}]
                }],
                tools=[{"type": "file_search", "vector_store_ids": [vector_store_id]}],
                max_output_tokens=max_output_tokens,
                reasoning={"effort": self.reasoning_effort},
                instructions=(
                    "No respondas preguntas que no se encuentren dentro del manual o estén fuera del contexto de la aplicación, "
                    "di amablemente que no estás autorizado para brindar información ajena a la plataforma. "
                    "Siempre responde de forma ordenada por pasos, como si estuvieras explicándole a un usuario qué hacer. "
                    "No respondas textualmente lo que está escrito en el documento, trata de sintetizar y explicar de forma breve y coherente al usuario lo que debe hacer. "
                    "Ten en cuenta que tu explicación no puede ser mayor a 800 tokens que es el límite definido, busca brindar una respuesta completa en menos o igual de esa cantidad de tokens. "
                    "Asume que el usuario siempre es un usuario externo a menos que él lo especifique."
                )
            )
            print("✅ Respuesta recibida de OpenAI")
            
            # Extraer texto de respuesta (igual que el código original)
            print("Extrayendo texto de respuesta...")
            answer = getattr(resp, "output_text", "") or ""
            print(f"Respuesta extraída (primeros 100 chars): {answer[:100]}...")
            
            # Extraer citas (igual que el código original)
            print("Extrayendo citas...")
            sources = []
            try:
                for item in resp.output or []:
                    for block in getattr(item, "content", []):
                        for ann in getattr(block, "annotations", []) or []:
                            if getattr(ann, "type", "") == "file_citation":
                                fid = ann.file_citation.file_id
                                fname = self.client.files.retrieve(fid).filename
                                sources.append({
                                    "marker": ann.text, 
                                    "file": fname,
                                    "file_id": fid
                                })
                print(f"Citas encontradas: {len(sources)}")
            except Exception as e:
                print(f"⚠️ Error extrayendo citas: {str(e)}")
                logger.warning(f"Error extrayendo citas: {str(e)}")
            
            # Guardar en cache por 1 hora
            print("Guardando en cache...")
            cache_data = {"answer": answer, "sources": sources}
            cache.set(cache_key, cache_data, 60 * 60)
            print("✅ Respuesta completada exitosamente")
            
            return answer, sources
            
        except Exception as e:
            print(f"❌ ERROR en consulta OpenAI: {str(e)}")
            print(f"Tipo de error: {type(e)}")
            logger.error(f"Error en consulta OpenAI: {str(e)}")
            raise


# Instancia global del servicio
print("=== CREANDO INSTANCIA GLOBAL DE OpenAIService ===")
openai_service = OpenAIService()
print("=== INSTANCIA GLOBAL CREADA ===\n")
