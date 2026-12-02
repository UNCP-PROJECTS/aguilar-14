"""Serializadores DRF con validación defensiva y sanitización."""
import html
from decimal import Decimal
from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """Serializador principal del recurso Product."""

    valor_inventario = serializers.SerializerMethodField(read_only=True)
    estado_stock = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'nombre',
            'precio',
            'stock',
            'categoria',
            'activo',
            'valor_inventario',
            'estado_stock',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'valor_inventario', 'estado_stock', 'created_at', 'updated_at']

    def get_valor_inventario(self, obj: Product) -> str:
        total = (obj.precio or Decimal('0.00')) * (obj.stock or 0)
        return f"{total:.2f}"

    def get_estado_stock(self, obj: Product) -> str:
        if obj.stock == 0:
            return 'AGOTADO'
        if obj.stock <= 5:
            return 'BAJO'
        return 'DISPONIBLE'

    def validate_nombre(self, value: str) -> str:
        clean = html.escape(value.strip())
        if len(clean) < 2:
            raise serializers.ValidationError("El nombre del producto debe tener al menos 2 caracteres.")
        return clean

    def validate_categoria(self, value: str) -> str:
        clean = html.escape(value.strip())
        if len(clean) < 2:
            raise serializers.ValidationError("La categoría debe tener al menos 2 caracteres.")
        return clean

    def validate_precio(self, value: Decimal) -> Decimal:
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("El precio debe ser estrictamente mayor a 0.00.")
        return value

    def validate_stock(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError("El stock no puede ser negativo.")
        return value


class AjusteStockSerializer(serializers.Serializer):
    """Valida ajustes incrementales o decrementales de stock."""

    delta = serializers.IntegerField(
        help_text='Variación de inventario (positiva o negativa, distinta de cero).'
    )

    def validate_delta(self, value: int) -> int:
        if value == 0:
            raise serializers.ValidationError("La variación de stock no puede ser 0.")
        return value
