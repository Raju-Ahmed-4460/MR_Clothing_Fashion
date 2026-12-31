from django.db import models

SIZES = [(s, s) for s in ("S", "M", "L", "XL")]

class Product(models.Model):
    name = models.CharField(max_length=150)
    cat = models.CharField(max_length=10, choices=[("Men","Men"),("Women","Women")])
    price = models.DecimalField(max_digits=10, decimal_places=2)
    color = models.CharField(max_length=50)
    hex = models.CharField(max_length=7, default="#dfd5c5")
    img = models.PositiveSmallIntegerField(default=3)
    tag = models.CharField(max_length=50, default="New")
    fit = models.CharField(max_length=50, default="Regular")
    fabric = models.CharField(max_length=100, default="Cotton")
    syn = models.CharField(max_length=200, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        constraints = [models.CheckConstraint(condition=models.Q(price__gt=0), name="positive_product_price")]

    def __str__(self):
        return self.name

class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variant_rows")
    size = models.CharField(max_length=2, choices=SIZES)
    stock = models.PositiveIntegerField(default=0)
    class Meta:
        constraints = [models.UniqueConstraint(fields=("product", "size"), name="unique_product_size")]
    def __str__(self):
        return f"{self.product} / {self.size}"
