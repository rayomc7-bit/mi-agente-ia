import streamlit as st
import os
import json
import csv
import io
import PyPDF2
from docx import Document
from groq import Groq
from dotenv import load_dotenv

# 1. CONFIGURACIÓN DE PÁGINA Y ESTILOS
st.set_page_config(page_title="Agente IA Administrativo", page_icon="🤖", layout="wide")
st.title("🤖 Agente IA: Procesador de Documentos Pro")
st.markdown("""
    Esta herramienta utiliza **Llama 3.3 70B** para analizar documentos, extraer datos clave 
    y generar reportes descargables compatibles con Excel.
""")

# 2. CARGA DE RECURSOS
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# 3. FUNCIONES TÉCNICAS (EXTRACCIÓN)
def extraer_texto(archivo):
    try:
        if archivo.name.endswith(".pdf"):
            lector = PyPDF2.PdfReader(archivo)
            texto = ""
            for pagina in lector.pages:
                texto += pagina.extract_text() or ""
            return texto
        elif archivo.name.endswith(".docx"):
            doc = Document(archivo)
            return "\n".join([p.text for p in doc.paragraphs])
    except Exception as e:
        st.error(f"Error al leer el archivo {archivo.name}: {e}")
    return None

# 4. DEFINICIÓN DEL CEREBRO (PROMPT AVANZADO)
PROMPT_SISTEMA = """
Eres un Analista Administrativo Senior experto en procesamiento de lenguaje natural.
Tu tarea es analizar el documento proporcionado y extraer información precisa en formato JSON.

REGLAS CRÍTICAS:
1. SENTIMIENTO: Clasifica como (Muy Positivo, Neutral, Negativo, Crítico).
2. URGENCIA: Un número del 1 al 10 basado en la importancia comercial/legal.
3. ENTIDADES: Extrae nombres de personas, empresas y números de referencia.
4. ACCIÓN: Sugiere el siguiente paso administrativo inmediato.

ESTRUCTURA DEL JSON (RESPONDE SOLO EL JSON):
{
  "cliente": "Nombre o Empresa",
  "categoria": "VENTA/QUEJA/SOPORTE/OTRO",
  "prioridad": "ALTA/MEDIA/BAJA",
  "sentimiento": "...",
  "urgencia_score": 0,
  "entidades": [],
  "resumen": "Máximo 20 palabras",
  "respuesta_sugerida": "..."
}
"""

# 5. INTERFAZ DE USUARIO (FRONT-END)
with st.sidebar:
    st.header("Configuración")
    st.info("Sube uno o varios archivos para procesarlos en lote.")

archivos_subidos = st.file_uploader(
    "Cargar documentos (PDF o Word)", 
    type=["pdf", "docx"], 
    accept_multiple_files=True
)

if st.button("🚀 Iniciar Procesamiento Inteligente"):
    if archivos_subidos:
        resultados_para_excel = []
        
        for archivo in archivos_subidos:
            with st.spinner(f"Analizando {archivo.name}..."):
                texto_documento = extraer_texto(archivo)
                
                if texto_documento:
                    try:
                        # Llamada a la IA
                        respuesta = client.chat.completions.create(
                            model="llama-3.3-70b-versatile",
                            messages=[
                                {"role": "system", "content": PROMPT_SISTEMA},
                                {"role": "user", "content": texto_documento}
                            ],
                            response_format={"type": "json_object"}
                        )
                        
                        # Procesar Respuesta
                        datos = json.loads(respuesta.choices[0].message.content)
                        datos['archivo_origen'] = archivo.name
                        resultados_para_excel.append(datos)
                        
                        # Mostrar en pantalla
                        with st.expander(f"📄 Resultado: {archivo.name}"):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.write(f"**Cliente:** {datos['cliente']}")
                                st.write(f"**Categoría:** {datos['categoria']}")
                            with col2:
                                st.write(f"**Sentimiento:** {datos['sentimiento']}")
                                st.write(f"**Urgencia:** {datos['urgencia_score']}/10")
                            st.write(f"**Resumen:** {datos['resumen']}")
                            
                    except Exception as e:
                        st.error(f"Error procesando {archivo.name}: {e}")

        # 6. GENERACIÓN DEL REPORTE DESCARGABLE
        if resultados_para_excel:
            st.divider()
            st.success(f"¡Procesamiento completado! {len(resultados_para_excel)} archivos analizados.")
            
            # Crear CSV en memoria (Buffer)
            output = io.StringIO()
            # Usamos los nombres de las columnas del primer resultado
            dict_writer = csv.DictWriter(output, fieldnames=resultados_para_excel[0].keys(), delimiter=';')
            dict_writer.writeheader()
            dict_writer.writerows(resultados_para_excel)
            
            # Botón de descarga con UTF-8-SIG para Excel
            st.download_button(
                label="📥 Descargar Reporte para Excel",
                data=output.getvalue().encode('utf-8-sig'),
                file_name="reporte_inteligente_ia.csv",
                mime="text/csv"
            )
    else:
        st.warning("⚠️ Por favor, carga al menos un archivo antes de procesar.")