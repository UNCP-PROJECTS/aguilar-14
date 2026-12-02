"""Vista web de la consola institucional de monitoreo Docker y catálogo."""
import socket
from django.conf import settings
from django.views.generic import TemplateView


class ConsoleView(TemplateView):
    """Consola web interactiva para probar /health/ y /api/products/ en vivo."""

    template_name = 'api/console.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['service_name'] = getattr(settings, 'SERVICE_NAME', 'product-service')
        ctx['service_version'] = getattr(settings, 'SERVICE_VERSION', '1.0.0')
        ctx['container_host'] = socket.gethostname()
        ctx['db_engine'] = settings.DATABASES['default']['ENGINE'].rsplit('.', 1)[-1]
        return ctx
