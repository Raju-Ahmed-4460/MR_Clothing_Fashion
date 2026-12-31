from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from rest_framework.test import APIClient

class AccountTests(TestCase):
    def test_register_is_customer_even_if_role_supplied(self):
        c=APIClient()
        response=c.post("/api/users/register/", {"username":"alice","email":"alice@example.com","name":"Alice","password":"StrongPass-1234","role":"admin","is_superuser":True},format="json")
        self.assertEqual(response.status_code,201,response.content)
        self.assertEqual(c.get("/api/state/").json()["role"],"customer")
        self.assertFalse(User.objects.get(username="alice").is_superuser)
        self.assertEqual(c.post("/api/users/logout/",{},format="json").status_code,200)
        self.assertEqual(c.get("/api/state/").json()["role"],"public")

    def test_login_and_csrf(self):
        User.objects.create_user(username="alice",password="StrongPass-1234")
        c=Client(enforce_csrf_checks=True)
        self.assertEqual(c.get("/").status_code,200)
        self.assertEqual(c.post("/api/users/login/",{"username":"alice","password":"StrongPass-1234"},content_type="application/json").status_code,403)
        token=c.cookies["csrftoken"].value
        self.assertEqual(c.post("/api/users/login/",{"username":"alice","password":"StrongPass-1234"},content_type="application/json",HTTP_X_CSRFTOKEN=token).status_code,200)
        self.assertEqual(c.get("/api/users/session/").json()["role"],"customer")
        self.assertEqual(c.post("/api/actions/wishlist/",{"product":1},content_type="application/json").status_code,403)
