from django.contrib import admin
from .models import Product, ProductVariant
class VariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name","cat","price","color","active")
    list_filter = ("cat","active")
    search_fields = ("name","color")
    inlines = [VariantInline]
