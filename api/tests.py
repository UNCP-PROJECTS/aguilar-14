"""Batería automatizada de pruebas unitarias e integración para product_service."""
from decimal import Decimal
from unittest.mock import patch
from django.db import IntegrityError, OperationalError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Product


class ProductModelTest(TestCase):
    """Valida integridad de restricciones en base de datos para Product."""

    def test_crear_producto_valido(self):
        prod = Product.objects.create(
            nombre='Teclado Mecánico Keychron K8',
            precio=Decimal('380.00'),
            stock=10,
            categoria='Perifericos',
        )
        self.assertEqual(prod.nombre, 'Teclado Mecánico Keychron K8')
        self.assertTrue(prod.activo)

    def test_check_constraint_impide_precio_cero_o_negativo(self):
        with self.assertRaises(IntegrityError):
            Product.objects.create(
                nombre='Producto Precio Cero',
                precio=Decimal('0.00'),
                stock=5,
                categoria='Pruebas',
            )


class ProductApiTest(APITestCase):
    """Pruebas CRUD, validación, sanitización y acciones sobre /api/products/."""

    def setUp(self):
        self.p1 = Product.objects.create(
            nombre='Switch Gigabit 24P',
            precio=Decimal('1250.00'),
            stock=10,
            categoria='Redes',
        )
        self.p2 = Product.objects.create(
            nombre='SSD Enterprise 2TB',
            precio=Decimal('850.00'),
            stock=3,
            categoria='Almacenamiento',
        )
        self.list_url = reverse('api:product-list')

    def test_listar_productos_y_filtrar_por_categoria(self):
        resp = self.client.get(self.list_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 2)

        resp_filt = self.client.get(f"{self.list_url}?categoria=Redes")
        self.assertEqual(resp_filt.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp_filt.data), 1)
        self.assertEqual(resp_filt.data[0]['nombre'], 'Switch Gigabit 24P')

    def test_crear_producto_con_sanitizacion_xss_y_campos_calculados(self):
        payload = {
            'nombre': '<script>alert(1)</script>Router Edge',
            'precio': '450.00',
            'stock': 4,
            'categoria': 'Redes',
        }
        resp = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('<script>', resp.data['nombre'])
        self.assertEqual(resp.data['valor_inventario'], '1800.00')
        self.assertEqual(resp.data['estado_stock'], 'BAJO')

    def test_rechaza_precio_invalido_http_400(self):
        payload = {
            'nombre': 'Producto Gratis',
            'precio': '-15.00',
            'stock': 5,
            'categoria': 'Redes',
        }
        resp = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('precio', resp.data)

    def test_actualizar_y_eliminar_producto(self):
        detail_url = reverse('api:product-detail', kwargs={'pk': self.p2.pk})
        resp_patch = self.client.patch(detail_url, {'stock': 20}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['estado_stock'], 'DISPONIBLE')

        resp_del = self.client.delete(detail_url)
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Product.objects.filter(pk=self.p2.pk).exists())

    def test_accion_resumen_y_ajuste_atomico_stock(self):
        resumen_url = reverse('api:product-resumen')
        resp_res = self.client.get(resumen_url)
        self.assertEqual(resp_res.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_res.data['total_productos'], 2)
        self.assertEqual(resp_res.data['unidades_totales'], 13)

        ajustar_url = reverse('api:product-ajustar-stock', kwargs={'pk': self.p2.pk})
        resp_bad = self.client.post(ajustar_url, {'delta': -10}, format='json')
        self.assertEqual(resp_bad.status_code, status.HTTP_400_BAD_REQUEST)

        resp_ok = self.client.post(ajustar_url, {'delta': 7}, format='json')
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_ok.data['stock'], 10)


class HealthAndConsoleTest(APITestCase):
    """Valida endpoint /health/ (200 con DB activa, 503 con DB caída) y consola web."""

    def test_health_check_retorna_200_cuando_db_responde(self):
        url = reverse('health-check')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp['Content-Type'], 'application/json')
        self.assertEqual(resp.data['status'], 'healthy')
        self.assertEqual(resp.data['database']['status'], 'connected')
        self.assertIn('container_host', resp.data['runtime'])

    def test_health_check_retorna_503_si_db_falla(self):
        url = reverse('health-check')
        with patch('api.health.connection.cursor', side_effect=OperationalError("connection refused")):
            resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(resp.data['status'], 'unhealthy')
        self.assertEqual(resp.data['database']['status'], 'disconnected')

    def test_consola_web_y_openapi_schema_responden_200(self):
        resp_home = self.client.get(reverse('console'))
        self.assertEqual(resp_home.status_code, status.HTTP_200_OK)
        self.assertContains(resp_home, 'Product Service')

        resp_schema = self.client.get(reverse('schema'))
        self.assertEqual(resp_schema.status_code, status.HTTP_200_OK)
