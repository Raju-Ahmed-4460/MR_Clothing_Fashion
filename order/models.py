from django.conf import settings
from django.db import models
from product.models import Product, ProductVariant
import uuid

def order_code():
    return "AUV-" + uuid.uuid4().hex[:12].upper()
def return_code():
    return "RMA-" + uuid.uuid4().hex[:12].upper()

class CartLine(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField()
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("user","variant"), name="unique_cart_variant"),
            models.CheckConstraint(condition=models.Q(qty__gt=0), name="positive_cart_quantity"),
        ]

class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    product = models.ForeignKey(Product,on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=("user","product"),name="unique_wishlist_product")]

class Order(models.Model):
    STATUS = [(s,s) for s in ("Verification","Confirmed","Packed","Shipped","Delivered","Cancelled")]
    id = models.CharField(primary_key=True,max_length=24,default=order_code,editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="shop_orders")
    customer = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    city = models.CharField(max_length=50)
    area = models.CharField(max_length=150)
    address = models.TextField()
    amount = models.DecimalField(max_digits=12,decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=8,decimal_places=2)
    status = models.CharField(max_length=24,choices=STATUS,default="Verification")
    payment = models.CharField(max_length=20,choices=[("COD","Cash on delivery"),("Pending","Simulated online payment pending")],default="COD")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]

class OrderItem(models.Model):
    order = models.ForeignKey(Order,on_delete=models.CASCADE,related_name="items")
    variant = models.ForeignKey(ProductVariant,on_delete=models.PROTECT)
    name = models.CharField(max_length=150)
    size = models.CharField(max_length=2)
    qty = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10,decimal_places=2)

class ReturnRequest(models.Model):
    id = models.CharField(primary_key=True,max_length=24,default=return_code,editable=False)
    order = models.OneToOneField(Order,on_delete=models.PROTECT,related_name="return_request")
    reason = models.CharField(max_length=100)
    details = models.TextField()
    status = models.CharField(max_length=50,default="Requested")
    created_at = models.DateTimeField(auto_now_add=True)

class Review(models.Model):
    order = models.OneToOneField(Order,on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(rating__gte=1,rating__lte=5),name="valid_review_rating")]
