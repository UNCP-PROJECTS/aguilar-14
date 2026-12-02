"""ViewSet CRUD de Product y acciones operativas para microservicio."""
import logging
import socket
from decimal import Decimal
from django.db import transaction
from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, Q, Sum
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Product
from .serializers import AjusteStockSerializer, ProductSerializer

logger = logging.getLogger('api.views')


@extend_schema_view(
    list=extend_schema(
        tags=['Products'],
        summary="Listar productos registrados en catálogo",
        parameters=[
            OpenApiParameter(name='categoria', description='Filtrar por categoría exacta', required=False, type=str),
            OpenApiParameter(name='activo', description='Filtrar por estado activo (true/false)', required=False, type=bool),
            OpenApiParameter(name='search', description='Buscar por nombre o categoría', required=False, type=str),
            OpenApiParameter(name='ordering', description='Ordenar (ej. -created_at, precio, stock)', required=False, type=str),
        ],
    ),
    retrieve=extend_schema(tags=['Products'], summary="Obtener detalle de un producto"),
    create=extend_schema(tags=['Products'], summary="Crear un nuevo producto"),
    update=extend_schema(tags=['Products'], summary="Reemplazar un producto existente"),
    partial_update=extend_schema(tags=['Products'], summary="Actualizar parcialmente un producto"),
    destroy=extend_schema(tags=['Products'], summary="Eliminar un producto"),
)
class ProductViewSet(viewsets.ModelViewSet):
    """Controlador RESTful completo para el recurso Product."""

    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer
    filterset_fields = ['categoria', 'activo']
    search_fields = ['nombre', 'categoria']
    ordering_fields = ['nombre', 'precio', 'stock', 'created_at']
    ordering = ['-created_at']

    def list(self, request, *args, **kwargs):
        logger.info("GET /api/products/ host=%s query=%s", socket.gethostname(), request.META.get('QUERY_STRING', ''))
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        instance = serializer.save()
        logger.info(
            "POST /api/products/ created id=%s nombre=%s host=%s",
            instance.id,
            instance.nombre,
            socket.gethostname(),
        )

    def perform_destroy(self, instance):
        prod_id, prod_name = instance.id, instance.nombre
        instance.delete()
        logger.info("DELETE /api/products/%s/ deleted nombre=%s host=%s", prod_id, prod_name, socket.gethostname())

    @extend_schema(
        tags=['Products'],
        summary="Resumen agregado de inventario y categorías en SQL",
        responses={200: OpenApiResponse(description="Métricas consolidadas de catálogo")},
    )
    @action(detail=False, methods=['get'], url_path='resumen')
    def resumen(self, request):
        agg = Product.objects.aggregate(
            total_productos=Count('id'),
            productos_activos=Count('id', filter=Q(activo=True)),
            unidades_totales=Sum('stock'),
            precio_promedio=Avg('precio'),
            valor_total=Sum(
                ExpressionWrapper(F('precio') * F('stock'), output_field=DecimalField(max_digits=14, decimal_places=2))
            ),
        )
        por_categoria = list(
            Product.objects.values('categoria')
            .annotate(
                cantidad=Count('id'),
                stock_total=Sum('stock'),
            )
            .order_by('-cantidad', 'categoria')
        )
        return Response(
            {
                'container_host': socket.gethostname(),
                'total_productos': agg['total_productos'] or 0,
                'productos_activos': agg['productos_activos'] or 0,
                'unidades_totales': agg['unidades_totales'] or 0,
                'precio_promedio': f"{(agg['precio_promedio'] or Decimal('0.00')):.2f}",
                'valor_inventario_total': f"{(agg['valor_total'] or Decimal('0.00')):.2f}",
                'por_categoria': por_categoria,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=['Products'],
        summary="Ajustar stock de forma atómica con bloqueo de fila SQL",
        request=AjusteStockSerializer,
        responses={200: ProductSerializer},
    )
    @action(detail=True, methods=['post'], url_path='ajustar-stock')
    def ajustar_stock(self, request, pk=None):
        validador = AjusteStockSerializer(data=request.data)
        validador.is_valid(raise_exception=True)
        delta = validador.validated_data['delta']

        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=self.get_object().pk)
            nuevo_stock = product.stock + delta
            if nuevo_stock < 0:
                return Response(
                    {'detail': f"Stock insuficiente. Stock actual: {product.stock}, ajuste solicitado: {delta}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            product.stock = nuevo_stock
            product.save(update_fields=['stock', 'updated_at'])

        logger.info("POST /api/products/%s/ajustar-stock/ delta=%s nuevo_stock=%s", product.id, delta, product.stock)
        return Response(self.get_serializer(product).data, status=status.HTTP_200_OK)
