"""Modelo de dominio Product con integridad garantizada en PostgreSQL."""
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Product(models.Model):
    """Entidad Product del microservicio product_service."""

    nombre = models.CharField(
        max_length=150,
        unique=True,
        db_index=True,
        help_text='Nombre comercial único del producto.',
    )
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Precio unitario en soles (debe ser mayor a 0).',
    )
    stock = models.PositiveIntegerField(
        default=0,
        help_text='Unidades disponibles en almacén.',
    )
    categoria = models.CharField(
        max_length=80,
        db_index=True,
        help_text='Categoría operativa del producto.',
    )
    activo = models.BooleanField(
        default=True,
        db_index=True,
        help_text='Indica si el producto está habilitado en catálogo.',
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        indexes = [
            models.Index(fields=['categoria', 'activo'], name='idx_prod_cat_act'),
            models.Index(fields=['-created_at'], name='idx_prod_created_desc'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(precio__gt=Decimal('0.00')),
                name='product_precio_gt_0',
            ),
            models.CheckConstraint(
                condition=Q(stock__gte=0),
                name='product_stock_gte_0',
            ),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.categoria}) - S/ {self.precio}"
