from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from users.permissions import IsShopAdmin, role_of
from .models import Product
from .serializers import ProductSerializer

class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    filterset_fields = ["cat", "color"]
    search_fields = ["name", "cat", "color", "syn"]
    ordering_fields = ["name", "price", "id"]
    http_method_names = ["get", "post", "patch", "put", "head", "options"]
    def get_queryset(self):
        qs = Product.objects.prefetch_related("variant_rows")
        return qs if role_of(self.request.user) == "admin" else qs.filter(active=True)
    def get_permissions(self):
        return [AllowAny()] if self.request.method in ("GET","HEAD","OPTIONS") else [IsShopAdmin()]

    def perform_create(self, serializer):
        product = serializer.save()
        from api.models import AuditEvent
        AuditEvent.objects.create(actor=self.request.user, action=f"Created catalogue product {product.pk}")

    def perform_update(self, serializer):
        product = serializer.save()
        from api.models import AuditEvent
        AuditEvent.objects.create(actor=self.request.user, action=f"Updated catalogue product {product.pk}")
