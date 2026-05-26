from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import GoldItem, Transaction
from .utils import log_action_to_excel
import threading

# Use thread local to store user if needed, or rely on request middleware if available. 
# For now, we'll try to get user from the instance if attached, or default to 'System'.

@receiver(post_save, sender=GoldItem)
def log_item_save(sender, instance, created, **kwargs):
    if created:
        action = "Create Item"
        qty_change = instance.quantity
        # Try to get user from instance (we will attach it in views)
        user = getattr(instance, '_current_user', None)
        
        log_action_to_excel(
            user=user if user else 'System/Admin',
            action=action,
            item_name=instance.name,
            quantity_change=qty_change,
            weight=instance.weight_grams,
            price=instance.price_per_unit,
            currency=instance.currency
        )
    # Note: Updates can be complex to log distinctly without knowing what changed
    # We will focus on Create/Delete and Transactions for now.

@receiver(post_delete, sender=GoldItem)
def log_item_delete(sender, instance, **kwargs):
    user = getattr(instance, '_current_user', None)
    log_action_to_excel(
        user=user if user else 'System/Admin',
        action="Delete Item",
        item_name=instance.name,
        quantity_change=-instance.quantity,
        weight=instance.weight_grams,
        price=instance.price_per_unit,
        currency=instance.currency,
        notes=f"ID {instance.id} deleted"
    )

@receiver(post_save, sender=Transaction)
def log_transaction_save(sender, instance, created, **kwargs):
    if created:
        # Transactions are always creates
        action = f"{instance.transaction_type} Quantity"
        change = instance.quantity_change
        
        log_action_to_excel(
            user=instance.created_by.username if instance.created_by else 'System',
            action=action,
            item_name=instance.item.name,
            quantity_change=change,
            weight=instance.item.weight_grams,
            price=instance.price_per_unit,
            currency=instance.currency
        )
