from django.contrib import admin
from django.urls import include, path
from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("api/", include("api.urls")),
    path("api/users/", include("users.user_urls")),
    path("api/products/", include("product.product_urls")),
    path("api/orders/", include("order.order_urls")),
    path("api-auth/", include("rest_framework.urls")),
]
