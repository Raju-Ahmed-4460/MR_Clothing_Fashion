from django.test import TestCase
from django.contrib.auth.models import User, Group
from rest_framework.test import APIClient
from product.models import Product,ProductVariant
from .models import StockRequest,AuditEvent

class ApiTests(TestCase):
    def test_stock_request_and_isolation(self):
        c=APIClient()
        product=Product.objects.create(name="Test",cat="Women",price=1000,color="Ivory")
        variant=ProductVariant.objects.create(product=product,size="S",stock=5)
        manager=User.objects.create_user("manager")
        manager.groups.add(Group.objects.create(name="Manager"))
        admin=User.objects.create_user("admin")
        admin.groups.add(Group.objects.create(name="Shop Admin"))
        customer=User.objects.create_user("customer")
        self.assertEqual(c.get("/api/state/").json()["role"],"public")
        self.assertEqual(c.post("/api/actions/stock/",{},format="json").status_code,403)
        c.force_authenticate(manager)
        response=c.post("/api/actions/stock/",{"product":product.pk,"size":"S","qty":9,"reason":"Recount"},format="json")
        self.assertEqual(response.status_code,200,response.content)
        req=StockRequest.objects.get()
        variant.refresh_from_db();self.assertEqual(variant.stock,5)
        self.assertEqual(c.post("/api/actions/approve-stock/",{"id":req.id},format="json").status_code,403)
        c.force_authenticate(admin)
        self.assertEqual(c.post("/api/actions/approve-stock/",{"id":req.id},format="json").status_code,200)
        variant.refresh_from_db();self.assertEqual(variant.stock,9)
        self.assertEqual(AuditEvent.objects.count(),2)
        c.force_authenticate(customer)
        state=c.get("/api/state/").json()
        self.assertEqual(state["requests"],[])
        self.assertEqual(state["audit"],[])
