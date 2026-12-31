from rest_framework.permissions import BasePermission

def role_of(user):
    if not user.is_authenticated or not user.is_active:
        return "public"
    if user.is_superuser or user.groups.filter(name="Shop Admin").exists():
        return "admin"
    if user.groups.filter(name="Manager").exists():
        return "manager"
    return "customer"

class IsCustomer(BasePermission):
    def has_permission(self, request, view):
        return role_of(request.user) == "customer"

class IsShopAdmin(BasePermission):
    def has_permission(self, request, view):
        return role_of(request.user) == "admin"

class IsShopStaff(BasePermission):
    def has_permission(self, request, view):
        return role_of(request.user) in ("admin", "manager")
