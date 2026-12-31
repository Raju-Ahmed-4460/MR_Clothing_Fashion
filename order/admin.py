from django.contrib import admin
from .models import Order, OrderItem, CartLine, Wishlist, ReturnRequest, Review
class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("variant","name","size","qty","unit_price")
    can_delete = False
    def has_add_permission(self,request,obj=None):
        return False
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id","customer","amount","status","payment","created_at")
    list_filter = ("status","payment")
    readonly_fields = ("id","user","customer","phone","city","area","address","amount","delivery_fee","payment","status","created_at")
    inlines = [ItemInline]
    def has_add_permission(self,request):
        return False
    def has_delete_permission(self,request,obj=None):
        return False
admin.site.register([CartLine,Wishlist,ReturnRequest,Review])
