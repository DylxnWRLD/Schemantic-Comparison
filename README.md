# Schemantic Comparison
Prototipo web desarrollado como parte de la tesis **Método computacional para la comparación semántica de esquemas relacionales con retroalimentación explicable en contextos educativos**.

Permite comparar dos esquemas relacionales representados gráficamente con la notación de Elmasri y Navathe en archivos PDF y proporcionar retroalimentación explicable sobre los resultados de la comparación.

## Funcionalidades
- Carga y visualización de esquemas relacionales en PDF.
- Extracción de relaciones, atributos, llaves primarias, llaves foráneas y dependencias referenciales.
- Construcción de una representación intermedia mediante grafos.
- Comparación mediante evidencias léxicas, semánticas y estructurales.
- Consulta de correspondencias, divergencias, elementos sin correspondencia y asociaciones inciertas.
- Visualización de esquemas reconstruidos y retroalimentación explicable.

## Tecnologías
- **Backend:** Python, FastAPI y Uvicorn.
- **Procesamiento:** PyMuPDF, NetworkX y NLTK (WordNet y Open Multilingual WordNet).
- **Frontend:** React, TypeScript, Vite y React Flow.

## Instalación y ejecución local

### Requisitos
- Python 3.13 (versión utilizada: 3.13.12).
- Node.js 20.19.x o 22.12.0 en adelante, compatible con Vite.
- npm.

Los siguientes comandos están orientados a Windows con Git Bash y se ejecutan desde la raíz del repositorio.

### Backend
```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m nltk.downloader wordnet omw-2.0
python -m uvicorn app.main:app --reload
```

API disponible en http://127.0.0.1:8000.

### Frontend
En otra terminal, desde la raíz del repositorio:

```bash
cd frontend
npm ci
npm run dev
```

Abrir http://localhost:5173 en el navegador y mantener ambas terminales en ejecución.

## Estado del proyecto
Prototipo de investigación en desarrollo. Su alcance se limita a esquemas relacionales en PDF con la notación gráfica de Elmasri y Navathe. No procesa sentencias DDL SQL. Los resultados no representaun una evaluación definitiva de la equivalencia semántica ni de la corrección del diseño.

## Autor
Dylan Flores — Universidad Veracruzana.
