"""Registro del modelo Product en Django Admin."""
from django.contrib import admin
from django.utils.html import format_html
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'categoria', 'precio', 'stock', 'badge_stock', 'activo', 'created_at')
    list_filter = ('categoria', 'activo', 'created_at')
    search_fields = ('nombre', 'categoria')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

    @admin.display(description='Estado Stock')
    def badge_stock(self, obj):
        if obj.stock == 0:
            return format_html('<span style="color:#b91c1c;font-weight:700;">AGOTADO</span>')
        if obj.stock <= 5:
            return format_html('<span style="color:#b45309;font-weight:700;">BAJO</span>')
        return format_html('<span style="color:#15803d;font-weight:700;">DISPONIBLE</span>')
