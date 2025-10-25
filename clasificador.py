import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

# --- Configuración y Definición del Schema JSON ---

# --- Configuración y Carga de API Key ---
load_dotenv()

if "GEMINI_API_KEY" not in os.environ:
    print("❌ ERROR: La variable de entorno GEMINI_API_KEY no está configurada.")
    print("Asegúrate de tener un archivo .env en el mismo directorio con GEMINI_API_KEY='tu_clave'.")
    exit()

# 1. Definición del Esquema de Salida (Pydantic Model)
# Esto obliga a Gemini a devolver un JSON con esta estructura exacta.
class DocumentAnalysis(BaseModel):
    """Estructura de salida para la clasificación y extracción de un informe de mantenimiento."""
    clasificacion: str = Field(description="Clase del documento: 'FALLA_CRITICA', 'ORDEN_SUMINISTRO', o 'INFORME_RUTINA'.")
    activo_afectado: str = Field(description="Nombre del activo o máquina afectada (ej: BOMBA-A3, LINEA-EMBOTELLADO).")
    prioridad_sugerida: str = Field(description="Prioridad sugerida basada en el texto (Alta, Media, Baja).")

# Inicializar el modelo Gemini
try:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.0 # Temperatura baja para resultados determinísticos (clasificación/extracción)
    )
    json_parser = JsonOutputParser(pydantic_object=DocumentAnalysis)
except Exception as e:
    print(f"Error al inicializar el modelo Gemini: {e}")
    exit()

# --- Documentos de Prueba ---

# Documento 1: Falla Crítica (el que usaremos en el demo)
DOCUMENTO_CRITICO = (
    "URGENTE. Por medio del presente correo, se notifica una parada inesperada en la línea de embotellado. "
    "El Activo afectado es la BOMBA-A3. La vibración está fuera de rango y el motor está echando humo. "
    "Es necesario enviar un equipo de mantenimiento inmediatamente para evitar una pérdida total de la producción del turno. "
    "Sugiero Prioridad Alta."
)

# Documento 2: Orden de Suministro
DOCUMENTO_SUMINISTRO = (
    "Se requiere la compra de 50 metros de tubería de PVC de 4 pulgadas para la estación de agua potable. "
    "Esta es una solicitud de inventario estándar. No afecta la producción actual, pero debe ser gestionada en la próxima semana. "
    "El área es 'ALMACÉN-GENERAL'. Prioridad Baja."
)


# --- Función Principal de Clasificación ---

def clasificar_y_extraer_documento(documento, parser):
    """
    Clasifica un documento de texto no estructurado y extrae entidades clave
    utilizando la API de Gemini con respuesta JSON forzada.
    """
    print("\n--------------------------------------------------------------------------------")
    print(f"DOCUMENTO A ANALIZAR (PLN): {documento[:70]}...")

    # 2. Definición del Prompt y System Instruction
    system_prompt = (
        "Eres un clasificador de documentos de Ingeniería Industrial. Tu única tarea es clasificar "
        "el texto de entrada en una de estas clases: 'FALLA_CRITICA', 'ORDEN_SUMINISTRO', o 'INFORME_RUTINA'. "
        "Adicionalmente, debes extraer los campos 'activo_afectado' y 'prioridad_sugerida' basándote en el contenido. "
        "Debes responder estrictamente en el formato JSON proporcionado."
    )

    # El prompt incluye el formato de salida esperado y el documento
    user_query = (
        f"Analiza el siguiente texto y proporciona el resultado en formato JSON. "
        f"Clases posibles: FALLA_CRITICA, ORDEN_SUMINISTRO, INFORME_RUTINA.\n"
        f"Texto de entrada: \"{documento}\""
        f"\n\n{parser.get_format_instructions()}" # Instrucciones de formato JSON de Pydantic/Langchain
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_query),
    ]

    # 3. Llamada a la API y Parsing
    try:
        # La llamada usa el parser para asegurar que el modelo genera el JSON correcto
        response = llm.invoke(messages)

        # El contenido es una cadena JSON
        json_string = response.content.strip().replace('```', '').replace('```json', '').replace('```json', '')

        # El parser convierte la cadena JSON en el objeto Pydantic/Python
        # analisis_estructurado = parser.parse(json_string) # Original line

        # Modified line to explicitly pass the Pydantic object to the parse method
        analisis_estructurado = parser.parse(json_string)

        print("\n--- RESPUESTA COMPLETA DE GEMINI ---\n" + json_string.re)

        return analisis_estructurado, json_string

    except Exception as e:
        print(f"\n[ERROR] Fallo en la llamada a la API de Gemini o en el parsing JSON: {e}")
        return None, None

# --- Ejecución del Flujo Principal ---
if __name__ == "__main__":

    # --- DEMO 1: FALLA CRÍTICA ---
    analisis, json_output = clasificar_y_extraer_documento(DOCUMENTO_CRITICO, json_parser)

    if analisis:
        print("\n--- OUTPUT ESTRUCTURADO (JSON CRUDO) ---")
        print(json_output)

        print("\n--- RESULTADO PARSEADO (Objeto Python para Automatización) ---")
        print(f"Clasificación Automática: {analisis.clasificacion}")
        print(f"Activo Afectado: {analisis.activo_afectado}")
        print(f"Prioridad Sugerida: {analisis.prioridad_sugerida}")

        # Simulación de la automatización: El objeto Python se usa para crear un ticket
        if analisis.clasificacion == 'FALLA_CRITICA' and analisis.prioridad_sugerida == 'Alta':
            print("\n>> ACCIÓN AUTOMÁTICA: ¡Generando ticket URGENTE al equipo de Mantenimiento!")

    # --- DEMO 2: ORDEN DE SUMINISTRO ---
    analisis, json_output = clasificar_y_extraer_documento(DOCUMENTO_SUMINISTRO, json_parser)

    if analisis:
        print("\n--- OUTPUT ESTRUCTURADO (JSON CRUDO) ---")
        print(json_output)

        print("\n--- RESULTADO PARSEADO (Objeto Python para Automatización) ---")
        print(f"Clasificación Automática: {analisis.clasificacion}")
        print(f"Activo Afectado: {analisis.activo_afectado}")
        print(f"Prioridad Sugerida: {analisis.prioridad_sugerida}")

        # Simulación de la automatización
        if analisis.clasificacion == 'ORDEN_SUMINISTRO':
            print("\n>> ACCIÓN AUTOMÁTICA: ¡Ruteando solicitud al departamento de Compras!")