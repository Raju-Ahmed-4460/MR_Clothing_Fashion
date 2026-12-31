from rest_framework import serializers
from .models import Order, OrderItem, ReturnRequest, Review

class OrderItemSerializer(serializers.ModelSerializer):
    product = serializers.IntegerField(source="variant.product_id")
    class Meta:
        model = OrderItem
        fields = ("product","name","size","qty","unit_price")

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True,read_only=True)
    date = serializers.DateTimeField(source="created_at",format="%d %b",read_only=True)
    item = serializers.SerializerMethodField()
    owner = serializers.SerializerMethodField()
    class Meta:
        model = Order
        fields = ("id","customer","city","item","amount","status","payment","date","created_at","owner","items")
    def get_item(self,obj):
        return ", ".join(f"{i.name} ({i.size}) ×{i.qty}" for i in obj.items.all())
    def get_owner(self,obj):
        request = self.context.get("request")
        return "demo" if request and obj.user_id == request.user.id else "other"

class CheckoutSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    phone = serializers.RegexField(r"^01[0-9]{9}$")
    city = serializers.ChoiceField(choices=["Dhaka","Sylhet","Rajshahi","Chattogram","Khulna","Barishal","Rangpur","Mymensingh"])
    area = serializers.CharField(max_length=150)
    address = serializers.CharField(max_length=2000)
    pay = serializers.ChoiceField(choices=["Cash on Delivery","Online payment (simulated pending)"])

class ReturnSerializer(serializers.ModelSerializer):
    owner = serializers.SerializerMethodField()
    class Meta:
        model = ReturnRequest
        fields = ("id","order","reason","details","status","owner")
        read_only_fields = ("id","status","owner")
    def get_owner(self,obj):
        request = self.context.get("request")
        return "demo" if request and obj.order.user_id == request.user.id else "other"
