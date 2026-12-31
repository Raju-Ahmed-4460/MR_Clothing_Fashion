from decimal import Decimal
from django.db import transaction
from django.db.models import F
from rest_framework.exceptions import ValidationError, PermissionDenied
from product.models import ProductVariant
from .models import CartLine, Order, OrderItem
from users.permissions import role_of

@transaction.atomic
def checkout(user, data):
    # Serialize checkout per user and atomically decrement each variant.
    type(user).objects.select_for_update().get(pk=user.pk)
    rows = list(CartLine.objects.select_for_update().filter(user=user).select_related("variant__product").order_by("variant_id"))
    if not rows:
        raise ValidationError("Your bag is empty.")
    fee = Decimal("60") if data["city"] == "Dhaka" else Decimal("100")
    amount = fee
    for row in rows:
        if not row.variant.product.active or not ProductVariant.objects.filter(pk=row.variant_id, stock__gte=row.qty).update(stock=F("stock")-row.qty):
            raise ValidationError("Insufficient stock; please update your bag.")
        amount += row.variant.product.price * row.qty
    order = Order.objects.create(user=user,customer=data["name"],phone=data["phone"],city=data["city"],area=data["area"],address=data["address"],amount=amount,delivery_fee=fee,payment="COD" if data["pay"]=="Cash on Delivery" else "Pending")
    OrderItem.objects.bulk_create([OrderItem(order=order,variant=r.variant,name=r.variant.product.name,size=r.variant.size,qty=r.qty,unit_price=r.variant.product.price) for r in rows])
    CartLine.objects.filter(user=user).delete()
    return order

@transaction.atomic
def transition(user, order_id, action, checks=None):
    role = role_of(user)
    qs = Order.objects.select_for_update()
    if role == "customer":
        qs = qs.filter(user=user)
    if role not in ("admin","manager","customer"):
        raise PermissionDenied()
    try:
        order = qs.get(pk=order_id)
    except Order.DoesNotExist:
        from rest_framework.exceptions import NotFound
        raise NotFound()
    if action == "cancel" and role == "customer" and order.status in ("Verification","Confirmed"):
        # Conditional update prevents duplicate restocking on repeated requests.
        if not Order.objects.filter(pk=order.pk,status=order.status).update(status="Cancelled"):
            raise ValidationError("Order status changed; refresh.")
        for item in order.items.all():
            ProductVariant.objects.filter(pk=item.variant_id).update(stock=F("stock")+item.qty)
        order.status = "Cancelled"
    elif action == "advance" and role in ("admin","manager"):
        next_status = {"Verification":"Confirmed","Confirmed":"Packed","Packed":"Shipped","Shipped":"Delivered"}.get(order.status)
        if not next_status:
            raise ValidationError("Order cannot advance.")
        if order.status == "Confirmed" and not checks:
            raise ValidationError("Both SKU and quality checks must be complete.")
        if not Order.objects.filter(pk=order.pk,status=order.status).update(status=next_status):
            raise ValidationError("Order status changed; refresh.")
        order.status = next_status
    else:
        raise PermissionDenied("This transition is not permitted.")
    return order
