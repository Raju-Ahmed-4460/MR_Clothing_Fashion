from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from users.permissions import role_of, IsCustomer
from .models import Order
from .serializers import OrderSerializer, CheckoutSerializer
from .services import checkout, transition

class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    def get_queryset(self):
        qs = Order.objects.prefetch_related("items__variant")
        return qs if role_of(self.request.user) in ("admin","manager") else qs.filter(user=self.request.user)

    @action(detail=False,methods=["post"],permission_classes=[IsCustomer])
    def checkout(self, request):
        data = CheckoutSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(self.get_serializer(checkout(request.user,data.validated_data)).data,status=201)

    @action(detail=True,methods=["post"])
    def transition(self, request, pk=None):
        order = transition(request.user,pk,request.data.get("action"),request.data.get("sku_check") is True and request.data.get("qc_check") is True)
        from api.models import AuditEvent
        AuditEvent.objects.create(actor=request.user,action=f"{order.pk} marked {order.status}")
        return Response(self.get_serializer(order).data)
