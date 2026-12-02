"""Enrutamiento DRF mediante DefaultRouter para /api/products/."""
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet

app_name = 'api'

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')

urlpatterns = router.urls
