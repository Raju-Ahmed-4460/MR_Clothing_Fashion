from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from .models import Product, ProductVariant, SIZES

class ProductSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"), coerce_to_string=False)
    variants = serializers.SerializerMethodField()
    stock = serializers.IntegerField(min_value=0, max_value=100000)
    hex = serializers.RegexField(r"^#[0-9a-fA-F]{6}$", required=False)
    img = serializers.IntegerField(min_value=0,max_value=5,required=False)
    class Meta:
        model = Product
        fields = ("id","name","cat","price","color","hex","img","stock","variants","tag","fit","fabric","syn","active")
        read_only_fields = ("id", "variants")

    def get_variants(self, obj):
        return {row.size: row.stock for row in obj.variant_rows.all()}

    def to_representation(self, instance):
        # Product stock is an aggregate of the per-size database rows.
        instance.stock = min((v.stock for v in instance.variant_rows.all()), default=0)
        return super().to_representation(instance)

    @transaction.atomic
    def create(self, validated_data):
        qty = validated_data.pop("stock")
        product = Product.objects.create(**validated_data)
        ProductVariant.objects.bulk_create([ProductVariant(product=product,size=s,stock=qty) for s,_ in SIZES])
        return product

    @transaction.atomic
    def update(self, instance, validated_data):
        qty = validated_data.pop("stock", None)
        product = super().update(instance, validated_data)
        if qty is not None:
            for s,_ in SIZES:
                ProductVariant.objects.update_or_create(product=product,size=s,defaults={"stock":qty})
        return product
