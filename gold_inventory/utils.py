import os
import pandas as pd
from datetime import datetime
from django.conf import settings
from .models import GoldItem
from django.db.models import Sum

def log_action_to_excel(user, action, item_name, quantity_change=0, weight=0, price=0, currency='GHS', notes=""):
    """
    Logs an action to an Excel file, including current dashboard stats.
    """
    file_path = os.path.join(settings.BASE_DIR, 'gold_inventory_log.xlsx')
    
    # Calculate current stats
    items = GoldItem.objects.all()
    total_items = items.count()
    total_weight = sum(item.total_weight() for item in items)
    
    # Calculate Total Value (GHS)
    total_value = sum((item.price_per_unit or 0) * item.quantity for item in items)
    
    # Format value string
    value_str = f"{total_value:.2f} GHS"

    # Handle user object vs string
    username = user.username if hasattr(user, 'username') else str(user)

    # Prepare row data
    data = {
        'Timestamp': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        'User': [username],
        'Action': [action],
        'Item Name': [item_name],
        'Quantity Change': [quantity_change],
        'Weight (g)': [weight],
        'Price': [price],
        'Currency': [currency],
        'Total Items (Stat)': [total_items],
        'Total Weight (Stat)': [total_weight],
        'Total Value (Stat)': [value_str],
        'Notes': [notes]
    }
    
    df = pd.DataFrame(data)
    
    try:
        if os.path.exists(file_path):
            # Append to existing file
            with pd.ExcelWriter(file_path, mode='a', engine='openpyxl', if_sheet_exists='overlay') as writer:
                # Load existing to find next row? Standard append mode with pandas and openpyxl can be tricky.
                # Easier approach for simple log: Read all, append, write all. 
                # Or use proper append mode. Let's strictly append.
                # Actually, reading and writing is safer for headers.
                existing_df = pd.read_excel(file_path)
                updated_df = pd.concat([existing_df, df], ignore_index=True)
                updated_df.to_excel(file_path, index=False)
        else:
            # Create new file
            df.to_excel(file_path, index=False)
    except Exception as e:
        print(f"Error logging to Excel: {e}")
