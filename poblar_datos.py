"""Poblado idempotente e inicialización segura de productos para product_service."""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'product_service.settings')
django.setup()

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from api.models import Product

PRODUCTOS_INICIALES = [
    {
        'nombre': 'Switch Cisco Catalyst 2960-X 24P',
        'precio': Decimal('2850.00'),
        'stock': 8,
        'categoria': 'Redes',
        'activo': True,
    },
    {
        'nombre': 'Servidor Rack Dell PowerEdge R350',
        'precio': Decimal('8490.00'),
        'stock': 4,
        'categoria': 'Infraestructura',
        'activo': True,
    },
    {
        'nombre': 'SSD NVMe Enterprise Samsung 1.92TB',
        'precio': Decimal('920.50'),
        'stock': 18,
        'categoria': 'Almacenamiento',
        'activo': True,
    },
    {
        'nombre': 'Router MikroTik CCR2004-1G-12S+2XS',
        'precio': Decimal('2390.00'),
        'stock': 6,
        'categoria': 'Redes',
        'activo': True,
    },
    {
        'nombre': 'UPS APC Smart-UPS 1500VA Rack',
        'precio': Decimal('1640.00'),
        'stock': 11,
        'categoria': 'Energia',
        'activo': True,
    },
    {
        'nombre': 'Licencia Red Hat Enterprise Linux Server',
        'precio': Decimal('1290.00'),
        'stock': 25,
        'categoria': 'Software',
        'activo': True,
    },
    {
        'nombre': 'Monitor Dell UltraSharp 27 4K USB-C',
        'precio': Decimal('1899.00'),
        'stock': 12,
        'categoria': 'Perifericos',
        'activo': True,
    },
    {
        'nombre': 'Access Point Ubiquiti UniFi U6 Pro',
        'precio': Decimal('680.00'),
        'stock': 0,
        'categoria': 'Redes',
        'activo': True,
    },
]


def seed():
    User = get_user_model()
    try:
        with transaction.atomic():
            if not User.objects.filter(username='admin').exists():
                User.objects.create_superuser('admin', 'osorio@uncp.edu.pe', 'admin123')
    except IntegrityError:
        pass

    creados = 0
    for item in PRODUCTOS_INICIALES:
        try:
            with transaction.atomic():
                _, created = Product.objects.get_or_create(
                    nombre=item['nombre'],
                    defaults={
                        'precio': item['precio'],
                        'stock': item['stock'],
                        'categoria': item['categoria'],
                        'activo': item['activo'],
                    },
                )
                if created:
                    creados += 1
        except IntegrityError:
            pass

    total = Product.objects.count()
    print(f"[+] Seed product_service completo | nuevos={creados} | total_productos={total}")


if __name__ == '__main__':
    seed()
