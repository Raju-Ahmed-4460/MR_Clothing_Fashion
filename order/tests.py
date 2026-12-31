from django.test import TestCase
from django.contrib.auth.models import User, Group
from rest_framework.test import APIClient
from product.models import Product, ProductVariant
from .models import Order, CartLine, ReturnRequest, Review
from decimal import Decimal

class OrderTests(TestCase):
    def setUp(self):
        self.c=APIClient()
        self.buyer=User.objects.create_user("buyer")
        self.other=User.objects.create_user("other")
        self.manager=User.objects.create_user("manager")
        self.manager.groups.add(Group.objects.create(name="Manager"))
        self.admin=User.objects.create_user("admin")
        self.admin.groups.add(Group.objects.create(name="Shop Admin"))
        self.product=Product.objects.create(name="Linen",cat="Men",price=1000,color="Olive")
        self.variant=ProductVariant.objects.create(product=self.product,size="M",stock=5)
        self.checkout={"name":"Buyer","phone":"01712345678","city":"Dhaka","area":"Test","address":"Test address","pay":"Cash on Delivery","amount":1}
    def make_order(self):
        self.c.force_authenticate(self.buyer)
        self.assertEqual(self.c.post("/api/actions/cart/",{"product":self.product.id,"size":"M","qty":2},format="json").status_code,200)
        response=self.c.post("/api/orders/checkout/",self.checkout,format="json")
        self.assertEqual(response.status_code,201,response.content)
        return response.json()["id"]
    def test_checkout_price_and_access_and_cancellation(self):
        pk=self.make_order()
        self.assertEqual(Order.objects.get(pk=pk).amount,Decimal("2060"))
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock,3)
        self.assertFalse(CartLine.objects.exists())
        self.c.force_authenticate(self.other)
        self.assertEqual(self.c.get(f"/api/orders/{pk}/").status_code,404)
        self.assertEqual(self.c.post(f"/api/orders/{pk}/transition/",{"action":"cancel"},format="json").status_code,404)
        self.assertEqual(self.c.get("/api/state/").json()["orders"],[])
        self.c.force_authenticate(self.buyer)
        self.assertEqual(self.c.post(f"/api/orders/{pk}/transition/",{"action":"cancel"},format="json").status_code,200)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock,5)
        self.assertEqual(self.c.post(f"/api/orders/{pk}/transition/",{"action":"cancel"},format="json").status_code,403)
    def test_stock_validation_and_staff_workflow(self):
        self.c.force_authenticate(self.buyer)
        self.assertEqual(self.c.post("/api/actions/cart/",{"product":self.product.id,"size":"M","qty":6},format="json").status_code,400)
        pk=self.make_order()
        self.assertEqual(self.c.post(f"/api/orders/{pk}/transition/",{"action":"advance"},format="json").status_code,403)
        self.c.force_authenticate(self.manager)
        url=f"/api/orders/{pk}/transition/"
        self.assertEqual(self.c.post(url,{"action":"advance"},format="json").json()["status"],"Confirmed")
        self.assertEqual(self.c.post(url,{"action":"advance"},format="json").status_code,400)
        for expected in ("Packed","Shipped","Delivered"):
            self.assertEqual(self.c.post(url,{"action":"advance","sku_check":True,"qc_check":True},format="json").json()["status"],expected)
        self.c.force_authenticate(self.buyer)
        self.assertEqual(self.c.post("/api/actions/review/",{"order":pk,"rating":5,"comment":"Good"},format="json").status_code,200)
        self.assertEqual(Review.objects.count(),1)
        self.assertEqual(self.c.post("/api/actions/return/",{"order":pk,"reason":"Wrong item","details":"Test"},format="json").status_code,200)
        r=ReturnRequest.objects.get(order_id=pk)
        self.c.force_authenticate(self.manager)
        for expected in ("QC pending","Approval pending"):
            self.assertEqual(self.c.post("/api/actions/return-step/",{"id":r.pk},format="json").status_code,200)
            r.refresh_from_db();self.assertEqual(r.status,expected)
        self.assertEqual(self.c.post("/api/actions/return-step/",{"id":r.pk},format="json").status_code,403)
        self.c.force_authenticate(self.admin)
        self.assertEqual(self.c.post("/api/actions/return-step/",{"id":r.pk},format="json").status_code,200)
        r.refresh_from_db();self.assertEqual(r.status,"Refund approved (demo)")

    def test_checkout_rolls_back_if_stock_changed(self):
        self.c.force_authenticate(self.buyer)
        self.c.post("/api/actions/cart/",{"product":self.product.id,"size":"M","qty":3},format="json")
        ProductVariant.objects.filter(pk=self.variant.pk).update(stock=1)
        self.assertEqual(self.c.post("/api/orders/checkout/",self.checkout,format="json").status_code,400)
        self.assertEqual(Order.objects.count(),0)
        self.assertEqual(CartLine.objects.count(),1)
