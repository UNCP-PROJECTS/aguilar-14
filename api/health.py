"""Endpoint /health/ para Docker HEALTHCHECK y verificación de PostgreSQL."""
import getpass
import logging
import os
import socket
import sys
import time
from django.conf import settings
from django.db import DatabaseError, connection
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger('api.health')


def _detect_wsgi_server() -> str:
    server_sw = os.environ.get('SERVER_SOFTWARE', '').lower()
    if 'gunicorn' in server_sw or any('gunicorn' in arg.lower() for arg in sys.argv):
        return 'gunicorn'
    return 'django-runserver'


class HealthCheckView(APIView):
    """
    Sonda de disponibilidad (Readiness + Liveness) del microservicio.
    Retorna HTTP 200 solo si la base de datos responde a SELECT 1;
    caso contrario retorna HTTP 503 Service Unavailable.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    renderer_classes = [JSONRenderer]

    @extend_schema(
        tags=['Health'],
        summary="Verificar salud del servicio y conectividad con PostgreSQL",
        responses={
            200: OpenApiResponse(description="Servicio saludable y PostgreSQL operativo"),
            503: OpenApiResponse(description="Servicio degradado: fallo de conexión con la base de datos"),
        },
    )
    def get(self, request):
        t0 = time.perf_counter()
        uid = os.geteuid() if hasattr(os, 'geteuid') else None
        runtime_info = {
            'container_host': socket.gethostname(),
            'user': getpass.getuser(),
            'uid': uid,
            'is_non_root': (uid is not None and uid != 0),
            'pid': os.getpid(),
            'wsgi_server': _detect_wsgi_server(),
        }

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            payload = {
                'status': 'healthy',
                'service': getattr(settings, 'SERVICE_NAME', 'product-service'),
                'version': getattr(settings, 'SERVICE_VERSION', '1.0.0'),
                'database': {
                    'status': 'connected',
                    'vendor': connection.vendor,
                    'latency_ms': db_latency_ms,
                },
                'runtime': runtime_info,
            }
            logger.info(
                "HealthCheck OK host=%s db=%s latency_ms=%s user=%s",
                runtime_info['container_host'],
                connection.vendor,
                db_latency_ms,
                runtime_info['user'],
            )
            return Response(payload, status=status.HTTP_200_OK)
        except (DatabaseError, Exception) as exc:
            db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            logger.error(
                "HealthCheck FAILED host=%s vendor=%s error=%s",
                runtime_info['container_host'],
                connection.vendor,
                str(exc),
            )
            payload = {
                'status': 'unhealthy',
                'service': getattr(settings, 'SERVICE_NAME', 'product-service'),
                'version': getattr(settings, 'SERVICE_VERSION', '1.0.0'),
                'database': {
                    'status': 'disconnected',
                    'vendor': connection.vendor,
                    'latency_ms': db_latency_ms,
                    'error': str(exc),
                },
                'runtime': runtime_info,
            }
            return Response(payload, status=status.HTTP_503_SERVICE_UNAVAILABLE)
