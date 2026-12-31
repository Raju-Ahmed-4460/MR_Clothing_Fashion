from django.test import TestCase
from django.contrib.auth.models import User,Group
from rest_framework.test import APIClient
from .models import Product, ProductVariant

class ProductTests(TestCase):
    def setUp(self):
        self.c=APIClient()
        self.admin=User.objects.create_user("shop-admin")
        self.admin.groups.add(Group.objects.create(name="Shop Admin"))
        self.customer=User.objects.create_user("customer")
        self.payload={"name":"Test linen","cat":"Men","price":"1250.00","color":"Olive","stock":8}
    def test_catalogue_permissions_and_variants(self):
        self.assertEqual(self.c.get("/api/products/").status_code,200)
        self.c.force_authenticate(self.customer)
        self.assertEqual(self.c.post("/api/products/",self.payload,format="json").status_code,403)
        self.c.force_authenticate(self.admin)
        response=self.c.post("/api/products/",self.payload,format="json")
        self.assertEqual(response.status_code,201,response.content)
        self.assertEqual(ProductVariant.objects.count(),4)
        pk=response.json()["id"]
        self.assertEqual(self.c.patch(f"/api/products/{pk}/",{"price":"1300.00"},format="json").status_code,200)
        self.assertEqual(ProductVariant.objects.filter(stock=8).count(),4)
        self.assertEqual(self.c.patch(f"/api/products/{pk}/",{"price":"-1"},format="json").status_code,400)
        self.assertEqual(self.c.get("/api/products/?search=linen").json()["count"],1)
