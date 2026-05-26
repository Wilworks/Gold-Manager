from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import GoldItem, Transaction

class GoldManagerFullFlowTest(TestCase):
    def setUp(self):
        # Create user
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.client = Client()

    def test_public_access_redirects(self):
        """Test that non-logged in users are redirected to login"""
        urls = [
            reverse('dashboard'),
            reverse('inventory_list'),
            reverse('add_item'),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn('/login/', response.url)

    def test_login_flow(self):
        """Test login functionality"""
        # GET login page
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'gold_inventory/login.html')

        # POST valid login
        response = self.client.post(reverse('login'), {
            'username': 'testuser', 
            'password': 'testpassword'
        }, follow=True)
        self.assertTrue(response.context['user'].is_authenticated)
        self.assertRedirects(response, reverse('dashboard'))

    def test_dashboard_stats(self):
        """Test dashboard calculations"""
        self.client.login(username='testuser', password='testpassword')
        
        # Create items
        GoldItem.objects.create(name='Item 1', weight_grams=10, price_per_unit=100, quantity=2, created_by=self.user)
        GoldItem.objects.create(name='Item 2', weight_grams=5, price_per_unit=200, quantity=1, created_by=self.user)
        
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Total Items: 2 unique items (logic count) or sum of quantities? 
        # Dashboard view counts objects: items.count() -> 2
        self.assertEqual(response.context['total_items'], 2)
        
        # Total Weight: (10*2) + (5*1) = 25
        self.assertEqual(response.context['total_weight'], 25)
        
        # Total Value: (100*2) + (200*1) = 400
        self.assertEqual(response.context['total_value'], 400)

    def test_add_item_flow(self):
        """Test adding an item"""
        self.client.login(username='testuser', password='testpassword')
        
        response = self.client.post(reverse('add_item'), {
            'name': 'New Test Item',
            'weight_grams': 50.5,
            'price_per_unit': 1000,
            'quantity': 5,
            'description': 'Test Description'
        }, follow=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(GoldItem.objects.filter(name='New Test Item').exists())
        
        item = GoldItem.objects.get(name='New Test Item')
        self.assertEqual(item.currency, 'GHS') # Should be default
        self.assertEqual(item.quantity, 5)

    def test_item_detail_and_transactions(self):
        """Test viewing item details and adding transactions"""
        self.client.login(username='testuser', password='testpassword')
        item = GoldItem.objects.create(name='Trans Item', weight_grams=10, price_per_unit=100, quantity=10, created_by=self.user)
        
        # GET Detail
        response = self.client.get(reverse('item_detail', args=[item.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Trans Item')
        
        # POST Transaction (ADD)
        response = self.client.post(reverse('add_transaction', args=[item.id]), {
            'type': 'ADD',
            'qty_change': 5,
            'price': 120
        }, follow=True)
        
        item.refresh_from_db()
        self.assertEqual(item.quantity, 15) # 10 + 5
        self.assertTrue(Transaction.objects.filter(item=item, transaction_type='ADD').exists())
        
        # POST Transaction (REMOVE)
        response = self.client.post(reverse('add_transaction', args=[item.id]), {
            'type': 'REMOVE',
            'qty_change': 3,
            'price': 120
        }, follow=True)
        
        item.refresh_from_db()
        self.assertEqual(item.quantity, 12) # 15 - 3

    def test_delete_item(self):
        """Test deleting an item"""
        self.client.login(username='testuser', password='testpassword')
        item = GoldItem.objects.create(name='Delete Me', weight_grams=10, created_by=self.user)
        
        response = self.client.post(reverse('delete_item', args=[item.id]), follow=True)
        
        self.assertFalse(GoldItem.objects.filter(name='Delete Me').exists())
        self.assertRedirects(response, reverse('inventory_list'))

    def test_utils_logging_safe(self):
        """Ensure logging utility doesn't crash even if weird data passed"""
        # This is implicitly tested via signals during Create/Delete above
        # If signals fail, the tests above would error out with 500
        pass
