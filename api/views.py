from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import PermissionDenied, ValidationError
from users.permissions import role_of
from users.models import Profile
from users.serializers import ProfileSerializer
from product.models import Product, ProductVariant
from product.serializers import ProductSerializer
from order.models import CartLine, Wishlist, Order, ReturnRequest, Review
from order.serializers import OrderSerializer, ReturnSerializer
from .models import StockRequest, Ticket, AuditEvent
from .serializers import CartSerializer, WishSerializer, StockSerializer, ReturnActionSerializer, TicketSerializer, ReviewActionSerializer

def state(request):
    role = role_of(request.user)
    user = request.user
    product_qs = Product.objects.prefetch_related("variant_rows")
    if role != "admin":
        product_qs = product_qs.filter(active=True)
    ctx = {"request": request}
    result = {"role": role, "products": ProductSerializer(product_qs,many=True).data, "orders": [],"cart": [],"wish": [],"returns": [],"tickets": [],"requests": [],"audit": [],"profile":{"name":"","email":"","phone":"","address":""}}
    if role == "public":
        return result
    p = Profile.objects.get_or_create(user=user,defaults={"name":user.get_username()})[0]
    result["profile"] = ProfileSerializer(p).data
    orders = Order.objects.prefetch_related("items__variant")
    returns = ReturnRequest.objects.select_related("order")
    tickets = Ticket.objects.select_related("order")
    if role == "customer":
        orders = orders.filter(user=user)
        returns = returns.filter(order__user=user)
        tickets = tickets.filter(order__user=user)
        result["cart"] = [{"id":r.variant.product_id,"size":r.variant.size,"qty":r.qty} for r in CartLine.objects.filter(user=user,variant__product__active=True).select_related("variant")]
        result["wish"] = list(Wishlist.objects.filter(user=user,product__active=True).values_list("product_id",flat=True))
    else:
        reqs = StockRequest.objects.select_related("variant__product")
        if role == "manager":
            reqs = reqs.filter(actor=user)
        result["requests"] = [{"id":r.id,"item":str(r.variant),"reason":r.reason,"status":r.status,"product":r.variant.product_id,"size":r.variant.size,"qty":r.qty} for r in reqs]
        if role == "admin":
            result["audit"] = [{"actor":r.actor.get_username(),"action":r.action,"date":r.created_at.isoformat()} for r in AuditEvent.objects.select_related("actor")[:100]]
    result["orders"] = OrderSerializer(orders,many=True,context=ctx).data
    result["returns"] = ReturnSerializer(returns,many=True,context=ctx).data
    result["tickets"] = [{"id":r.id,"order":r.order_id,"subject":r.subject,"status":r.status,"owner":"demo" if r.order.user_id==user.id else "other"} for r in tickets]
    return result

class StateView(APIView):
    permission_classes = [AllowAny]
    def get(self,request):
        response = Response(state(request))
        response["Cache-Control"] = "no-store"
        return response

def validated(cls,data):
    s = cls(data=data)
    s.is_valid(raise_exception=True)
    return s.validated_data

def require_role(role,*allowed):
    if role not in allowed:
        raise PermissionDenied("You do not have permission for this action.")

def audit(user,message):
    AuditEvent.objects.create(actor=user,action=message[:250])

class ActionView(APIView):
    # Each action uses the authenticated role, never a client-supplied identity.
    @transaction.atomic
    def post(self,request,action):
        user = request.user
        role = role_of(user)
        data = request.data
        if action == "cart":
            require_role(role,"customer")
            d = validated(CartSerializer,data)
            v = get_object_or_404(ProductVariant,product_id=d["product"],size=d["size"],product__active=True)
            type(user).objects.select_for_update().get(pk=user.pk)
            if d["qty"] > v.stock:
                raise ValidationError("Not enough stock.")
            if d["qty"] == 0:
                CartLine.objects.filter(user=user,variant=v).delete()
            else:
                CartLine.objects.update_or_create(user=user,variant=v,defaults={"qty":d["qty"]})
        elif action == "wishlist":
            require_role(role,"customer")
            d = validated(WishSerializer,data)
            p = get_object_or_404(Product,pk=d["product"],active=True)
            existing,created = Wishlist.objects.get_or_create(user=user,product=p)
            if not created:
                existing.delete()
        elif action == "stock":
            require_role(role,"admin","manager")
            d = validated(StockSerializer,data)
            v = get_object_or_404(ProductVariant.objects.select_for_update(),product_id=d["product"],size=d["size"])
            if role == "admin":
                v.stock=d["qty"]
                v.save(update_fields=["stock"])
                audit(user,f"Adjusted {v} to {v.stock}")
            else:
                StockRequest.objects.create(actor=user,variant=v,qty=d["qty"],reason=d["reason"])
                audit(user,f"Requested stock adjustment {v}")
        elif action == "approve-stock":
            require_role(role,"admin")
            r = get_object_or_404(StockRequest.objects.select_for_update(),pk=data.get("id"),status="Pending")
            if not StockRequest.objects.filter(pk=r.pk,status="Pending").update(status="Approved"):
                raise ValidationError("Request already processed.")
            ProductVariant.objects.filter(pk=r.variant_id).update(stock=r.qty)
            audit(user,f"Approved {r.id}")
        elif action == "return":
            require_role(role,"customer")
            d = validated(ReturnActionSerializer,data)
            order = get_object_or_404(Order.objects.select_for_update(),pk=d["order"],user=user,status="Delivered")
            _,created = ReturnRequest.objects.get_or_create(order=order,defaults={"reason":d["reason"],"details":d["details"]})
            if not created:
                raise ValidationError("A return request already exists.")
        elif action == "return-step":
            require_role(role,"admin","manager")
            r = get_object_or_404(ReturnRequest.objects.select_for_update(),pk=data.get("id"))
            next_status = {("manager","Requested"):"QC pending",("manager","QC pending"):"Approval pending",("admin","Approval pending"):"Refund approved (demo)"}.get((role,r.status))
            if not next_status:
                raise PermissionDenied("This return transition is not allowed.")
            if not ReturnRequest.objects.filter(pk=r.pk,status=r.status).update(status=next_status):
                raise ValidationError("Return status changed; refresh.")
            audit(user,f"{r.id} {next_status}")
        elif action == "ticket":
            require_role(role,"customer")
            d=validated(TicketSerializer,data)
            order=get_object_or_404(Order,pk=d["order"],user=user)
            Ticket.objects.create(order=order,subject=d["subject"])
        elif action == "review":
            require_role(role,"customer")
            d=validated(ReviewActionSerializer,data)
            order=get_object_or_404(Order,pk=d["order"],user=user,status="Delivered")
            Review.objects.update_or_create(order=order,defaults={"rating":d["rating"],"comment":d["comment"]})
        else:
            raise ValidationError("Unknown action.")
        return Response(state(request))
