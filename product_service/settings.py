"""
Configuración principal de product_service (UNCP FIS - Semana 14).
Soporta ejecución local de desarrollo (runserver) y despliegue en contenedor
Docker + Gunicorn + PostgreSQL 15 mediante variables de entorno.
"""
import os
import sys
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').strip().lower() in ('1', 'true', 'yes')

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG or 'test' in sys.argv or 'collectstatic' in sys.argv:
        SECRET_KEY = 'django-dev-only-insecure-key-product-service-lab14'
    else:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY es obligatoria cuando DJANGO_DEBUG=False."
        )

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost,web,testserver').split(',')
    if h.strip()
]

SERVICE_NAME = os.environ.get('SERVICE_NAME', 'product-service')
SERVICE_VERSION = os.environ.get('SERVICE_VERSION', '1.0.0')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Ecosistema REST y documentación
    'rest_framework',
    'django_filters',
    'corsheaders',
    'drf_spectacular',
    # App principal del servicio de productos
    'api.apps.ApiConfig',
]

# # IA: Gunicorn con DEBUG=False no sirve archivos estáticos de Admin/DRF -> Solución manual: Integrar WhiteNoiseMiddleware inmediatamente después de SecurityMiddleware y compilar STATIC_ROOT en la etapa runtime del Dockerfile.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'product_service.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'product_service.wsgi.application'
ASGI_APPLICATION = 'product_service.asgi.application'

# ==============================================================================
# BASE DE DATOS CONFIGURABLE POR VARIABLES DE ENTORNO (Paso 1 y Paso 3)
# Prohibido usar db.sqlite3 en producción (DJANGO_DEBUG=False).
# ==============================================================================
DB_ENGINE = os.environ.get('DB_ENGINE', 'sqlite').strip().lower()
RUNNING_TESTS = 'test' in sys.argv
RUNNING_COLLECTSTATIC = 'collectstatic' in sys.argv

if DB_ENGINE == 'postgresql' and not RUNNING_COLLECTSTATIC:
    pg_name = os.environ.get('POSTGRES_DB', '').strip()
    pg_user = os.environ.get('POSTGRES_USER', '').strip()
    pg_password = os.environ.get('POSTGRES_PASSWORD', '').strip()
    pg_host = os.environ.get('POSTGRES_HOST', 'db').strip()
    pg_port = os.environ.get('POSTGRES_PORT', '5432').strip()

    if not all([pg_name, pg_user, pg_password]):
        raise ImproperlyConfigured(
            "Faltan variables POSTGRES_DB, POSTGRES_USER o POSTGRES_PASSWORD para PostgreSQL."
        )

    # # IA: Django en contenedor no resolvía localhost hacia PostgreSQL ->
    # Solución manual: Configurar POSTGRES_HOST='db' en la red interna de Compose.
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': pg_name,
            'USER': pg_user,
            'PASSWORD': pg_password,
            'HOST': pg_host,
            'PORT': pg_port,
            'CONN_MAX_AGE': 60,
            'OPTIONS': {
                'connect_timeout': 3,
            },
        }
    }
else:
    if not DEBUG and not RUNNING_TESTS and not RUNNING_COLLECTSTATIC:
        raise ImproperlyConfigured(
            "Prohibido usar db.sqlite3 en producción (DJANGO_DEBUG=False). "
            "Configure DB_ENGINE=postgresql y las variables POSTGRES_* en .env."
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'es-pe'
TIME_ZONE = 'America/Lima'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
os.makedirs(STATIC_ROOT, exist_ok=True)
STORAGES = {
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==============================================================================
# DJANGO REST FRAMEWORK & OPENAPI 3.0
# ==============================================================================
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    'DATETIME_FORMAT': '%Y-%m-%dT%H:%M:%S%z',
}

CORS_ALLOWED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://localhost:8001',
    'http://127.0.0.1:8001',
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]

CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://localhost:8001',
    'http://127.0.0.1:8001',
]

SPECTACULAR_SETTINGS = {
    'TITLE': 'UNCP FIS • Product Service API (Docker & Microservicios)',
    'DESCRIPTION': (
        'Microservicio Django REST Framework contenedorizado con Docker, '
        'multi-stage build, usuario no-root, Gunicorn y PostgreSQL 15.'
    ),
    'VERSION': SERVICE_VERSION,
    'SERVE_INCLUDE_SCHEMA': False,
    'REDOC_DIST': 'https://cdn.jsdelivr.net/npm/redoc@2.2.0',
    'TAGS': [
        {'name': 'Products', 'description': 'Catálogo CRUD de productos del microservicio.'},
        {'name': 'Health', 'description': 'Sonda de disponibilidad y verificación de PostgreSQL.'},
    ],
}

# ==============================================================================
# LOGGING ESTRUCTURADO PARA OBSERVABILIDAD EN CONTENEDORES (docker compose logs)
# ==============================================================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'structured': {
            'format': '%(asctime)s [%(levelname)s] %(name)s | %(message)s',
            'datefmt': '%Y-%m-%dT%H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'stream': sys.stdout,
            'formatter': 'structured',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'api': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
