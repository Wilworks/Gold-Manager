from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import ListView, DetailView, CreateView, DeleteView, View, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Sum
from .models import GoldItem, Transaction
import json

# Authentication Views
class CustomLoginView(LoginView):
    template_name = 'gold_inventory/login.html'
    redirect_authenticated_user = True
    
    def form_valid(self, form):
        messages.info(self.request, f"Welcome back, {form.cleaned_data.get('username')}.")
        return super().form_valid(form)

class CustomLogoutView(LogoutView):
     # LogoutView in new Django redirects automatically via settings, 
     # but we'll add a message if we wrap it or just rely on default.
     next_page = 'login'

# Dashboard
class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'gold_inventory/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        items = GoldItem.objects.all()
        
        context['total_items'] = items.count()
        context['total_weight'] = sum(item.total_weight() for item in items)
        context['total_value'] = sum((item.price_per_unit or 0) * item.quantity for item in items)
        context['currency'] = 'GHS'
        context['recent_transactions'] = Transaction.objects.order_by('-date')[:5]
        
        # Chart data for analytics - Convert to JSON
        chart_labels = [item.name for item in items[:10]]  # Top 10 items
        chart_values = [float((item.price_per_unit or 0) * item.quantity) for item in items[:10]]
        chart_quantities = [item.quantity for item in items[:10]]
        
        context['chart_labels'] = json.dumps(chart_labels)
        context['chart_values'] = json.dumps(chart_values)
        context['chart_quantities'] = json.dumps(chart_quantities)
        
        return context

# Inventory List
class InventoryListView(LoginRequiredMixin, ListView):
    model = GoldItem
    template_name = 'gold_inventory/inventory_list.html'
    context_object_name = 'items'
    ordering = ['-updated_at']

# Add Item
class ItemCreateView(LoginRequiredMixin, CreateView):
    model = GoldItem
    fields = ['name', 'weight_grams', 'price_per_unit', 'quantity', 'description']
    template_name = 'gold_inventory/add_item.html'
    success_url = reverse_lazy('inventory_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.currency = 'GHS'
        # Attach user for signal handling
        form.instance._current_user = self.request.user.username 
        messages.success(self.request, "Item added successfully.")
        return super().form_valid(form)

# Item Detail
class ItemDetailView(LoginRequiredMixin, DetailView):
    model = GoldItem
    template_name = 'gold_inventory/item_detail.html'
    context_object_name = 'item'
    pk_url_kwarg = 'item_id'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['transactions'] = Transaction.objects.filter(item=self.object).order_by('-date')
        # Calculate item specific totals if needed
        context['total_value'] = (self.object.price_per_unit or 0) * self.object.quantity
        return context

# Delete Item
class ItemDeleteView(LoginRequiredMixin, DeleteView):
    model = GoldItem
    pk_url_kwarg = 'item_id'
    success_url = reverse_lazy('inventory_list')
    
    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # Attach user for signal
        obj._current_user = request.user.username
        messages.success(request, f"Deleted {obj.name}.")
        return super().delete(request, *args, **kwargs)

# Transaction View (Custom logic, easier to keep as standard View or func, but let's make it a View)
class AddTransactionView(LoginRequiredMixin, View):
    def post(self, request, item_id):
        item = get_object_or_404(GoldItem, id=item_id)
        
        t_type = request.POST.get('type')
        try:
            qty_change = int(request.POST.get('qty_change'))
        except (ValueError, TypeError):
            messages.error(request, "Invalid quantity.")
            return redirect('item_detail', item_id=item_id)
            
        # Handle Price Input
        raw_price = request.POST.get('price')
        if raw_price and raw_price.strip():
            try:
                price = float(raw_price)
            except ValueError:
                price = 0.0
        else:
            price = 0.0 # Default to 0 if not provided
            
        if t_type == 'REMOVE':
            real_change = -qty_change
        else:
            real_change = qty_change
            
        if item.quantity + real_change < 0:
            messages.error(request, "Insufficient quantity.")
            return redirect('item_detail', item_id=item_id)
            
        item.quantity += real_change
        item.save()
        
        Transaction.objects.create(
            item=item,
            transaction_type=t_type,
            quantity_change=real_change,
            price_per_unit=price,
            total_amount=price * abs(real_change),
            created_by=request.user
        )
        
        messages.success(request, "Transaction recorded.")
        return redirect('item_detail', item_id=item_id)

# ============ EXPORT VIEWS ============
import csv
import pandas as pd
from django.http import HttpResponse
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

class ExportInventoryCSV(LoginRequiredMixin, View):
    def get(self, request):
        # Create the HttpResponse object with CSV header
        response = HttpResponse(content_type='text/csv')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        response['Content-Disposition'] = f'attachment; filename="inventory_{timestamp}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['ID', 'Name', 'Weight (g)', 'Price (GHS)', 'Quantity', 'Total Weight (g)', 'Total Value (GHS)', 'Description'])
        
        items = GoldItem.objects.all()
        for item in items:
            writer.writerow([
                item.id,
                item.name,
                item.weight_grams,
                item.price_per_unit or 0,
                item.quantity,
                item.total_weight(),
                (item.price_per_unit or 0) * item.quantity,
                item.description or ''
            ])
        
        return response

class ExportInventoryExcel(LoginRequiredMixin, View):
    def get(self, request):
        items = GoldItem.objects.all()
        
        # Prepare data
        data = []
        for item in items:
            data.append({
                'ID': item.id,
                'Name': item.name,
                'Weight (g)': item.weight_grams,
                'Price (GHS)': item.price_per_unit or 0,
                'Quantity': item.quantity,
                'Total Weight (g)': item.total_weight(),
                'Total Value (GHS)': (item.price_per_unit or 0) * item.quantity,
                'Description': item.description or ''
            })
        
        df = pd.DataFrame(data)
        
        # Create response
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        response['Content-Disposition'] = f'attachment; filename="inventory_{timestamp}.xlsx"'
        
        # Write to Excel with formatting
        with pd.ExcelWriter(response, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Inventory')
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Inventory']
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column = [cell for cell in column]
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(cell.value)
                    except:
                        pass
                adjusted_width = (max_length + 2)
                worksheet.column_dimensions[column[0].column_letter].width = adjusted_width
        
        return response

class ExportInventoryPDF(LoginRequiredMixin, View):
    def get(self, request):
        response = HttpResponse(content_type='application/pdf')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        response['Content-Disposition'] = f'attachment; filename="inventory_report_{timestamp}.pdf"'
        
        # Create PDF
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#d4af37'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Title
        title = Paragraph("GoldManager - Inventory Report", title_style)
        elements.append(title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Date
        date_text = Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
        elements.append(date_text)
        elements.append(Spacer(1, 0.3*inch))
        
        # Table data
        items = GoldItem.objects.all()
        data = [['Name', 'Weight (g)', 'Price (GHS)', 'Qty', 'Total Value (GHS)']]
        
        total_value = 0
        for item in items:
            item_value = (item.price_per_unit or 0) * item.quantity
            total_value += item_value
            data.append([
                item.name,
                f"{item.weight_grams:.2f}",
                f"₵{item.price_per_unit or 0:.2f}",
                str(item.quantity),
                f"₵{item_value:.2f}"
            ])
        
        # Add total row
        data.append(['', '', '', 'TOTAL:', f"₵{total_value:.2f}"])
        
        # Create table
        table = Table(data, colWidths=[2.5*inch, 1*inch, 1.2*inch, 0.8*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#d4af37')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        return response

