from django.conf import settings
from django.db import models
from product.models import ProductVariant
from order.models import Order
import uuid

def adjustment_code():
    return "ADJ-" + uuid.uuid4().hex[:12].upper()
def ticket_code():
    return "TKT-" + uuid.uuid4().hex[:12].upper()

class StockRequest(models.Model):
    id = models.CharField(primary_key=True,max_length=24,default=adjustment_code,editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    variant = models.ForeignKey(ProductVariant,on_delete=models.PROTECT)
    qty = models.PositiveIntegerField()
    reason = models.TextField()
    status = models.CharField(max_length=20,default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]

class Ticket(models.Model):
    id = models.CharField(primary_key=True,max_length=24,default=ticket_code,editable=False)
    order = models.ForeignKey(Order,on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=20,default="Open")

class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    action = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
