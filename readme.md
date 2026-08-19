

# 1. Setup virtual environment
python -m venv venv
# On Windows: venv\Scripts\activate | On Mac/Linux: source venv/bin/activate
activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Environment configuration
cp .env.example .env

# 4. Database migrations
python manage.py makemigrations documents
python manage.py migrate

# 5. Run dev server
python manage.py runserver



python manage.py test documents




####################################
# Detailed File Responsibilities
# documents/ (Main App Logic)
####################################

# models.py: Defines the Document schema (fields for file path, extracted raw text, generated summary, keywords, word count, and timestamps).

# serializers.py: Handles serialization/deserialization between Django models and JSON payloads for API requests.

# views.py: Implements DRF API views (POST /api/upload/, GET /api/documents/, GET /api/documents/<id>/).

# services.py: Encapsulates the core NLP logic—loading Hugging Face transformers/PyTorch pipelines to generate structured document summaries.

# utils.py: Provides file-parsing functions to extract raw text from .pdf, .docx, and .txt uploads.

# tasks.py: Contains background task logic so heavy document processing and summarization run asynchronously without blocking API responses.

# tests.py: Contains test cases verifying file upload handling, text extraction, model output, and endpoint responses.

####################################
# dtplabs_project/ (Project Configuration)
####################################

# settings.py: Manages environment configs, database connections, installed apps, and REST framework settings.

# celery.py: Configures the Celery worker app and Redis message broker integration.

# urls.py: Main routing configuration that includes documents.urls.

####################################
# Root Level Files
####################################

docker-compose.yml: Spins up the web application along with background workers and dependent services in isolated containers.

Dockerfile: Sets up Python 3.11, system dependencies (like libpq-dev), and installs required packages via pip.

postman_collection.json: Pre-built API collection ready for instant testing in Postman.

.env.example: Documents required environment variables (SECRET_KEY, DEBUG, API keys).