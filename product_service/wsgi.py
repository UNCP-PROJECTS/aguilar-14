"""Configuración WSGI para ejecución con Gunicorn en contenedor Docker."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'product_service.settings')
application = get_wsgi_application()
