from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('inventory/', views.InventoryListView.as_view(), name='inventory_list'),
    path('add/', views.ItemCreateView.as_view(), name='add_item'),
    path('item/<int:item_id>/', views.ItemDetailView.as_view(), name='item_detail'),
    path('item/<int:item_id>/transaction/', views.AddTransactionView.as_view(), name='add_transaction'),
    path('item/<int:item_id>/transaction/', views.AddTransactionView.as_view(), name='add_transaction'),
    path('item/<int:item_id>/delete/', views.ItemDeleteView.as_view(), name='delete_item'),
    path('', views.DashboardView.as_view(), name='home'), # Add root redirect or logic
    # Export URLs
    path('export/csv/', views.ExportInventoryCSV.as_view(), name='export_csv'),
    path('export/excel/', views.ExportInventoryExcel.as_view(), name='export_excel'),
    path('export/pdf/', views.ExportInventoryPDF.as_view(), name='export_pdf'),
]
