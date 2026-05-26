from django.apps import AppConfig


class GoldInventoryConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'gold_inventory'

    def ready(self):
        import gold_inventory.signals
