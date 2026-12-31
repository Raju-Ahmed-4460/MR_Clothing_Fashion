from rest_framework import serializers
from product.models import SIZES

class CartSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    size = serializers.ChoiceField(choices=SIZES)
    qty = serializers.IntegerField(min_value=0,max_value=100)

class WishSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)

class StockSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    size = serializers.ChoiceField(choices=SIZES)
    qty = serializers.IntegerField(min_value=0,max_value=100000)
    reason = serializers.CharField(max_length=1000)

class ReturnActionSerializer(serializers.Serializer):
    order = serializers.CharField(max_length=24)
    reason = serializers.ChoiceField(choices=["Size exchange","Wrong item","Damaged / defective"])
    details = serializers.CharField(max_length=2000)

class TicketSerializer(serializers.Serializer):
    order = serializers.CharField(max_length=24)
    subject = serializers.CharField(max_length=200)

class ReviewActionSerializer(serializers.Serializer):
    order = serializers.CharField(max_length=24)
    rating = serializers.IntegerField(min_value=1,max_value=5)
    comment = serializers.CharField(max_length=2000)
