from django.db import models
from django.contrib.auth.models import User

class GoldItem(models.Model):
    CURRENCY_CHOICES = [
        ('GHS', 'Ghana Cedis (₵)'),
    ]
    
    name = models.CharField(max_length=100)
    # karat field removed
    weight_grams = models.DecimalField(max_digits=10, decimal_places=2, help_text="Weight per unit in grams")
    price_per_unit = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Price per unit")
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='GHS')
    quantity = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)

    def total_weight(self):
        return self.weight_grams * self.quantity

    def __str__(self):
        return f"{self.name}"

class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('ADD', 'Add'),
        ('REMOVE', 'Remove'),
    ]
    
    item = models.ForeignKey(GoldItem, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    quantity_change = models.IntegerField(help_text="Positive for buy/add, negative for sell/remove")
    price_per_unit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Price at time of transaction")
    currency = models.CharField(max_length=3, choices=GoldItem.CURRENCY_CHOICES, default='GHS')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.transaction_type} - {self.item.name} ({self.date.strftime('%Y-%m-%d')})"
