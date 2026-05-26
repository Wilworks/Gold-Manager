# GoldManager

A Django-based application for managing a gold inventory with support for Excel logging and statistical analysis.

## Features
- **Inventory Management**: Add and manage gold items.
- **Currency Support**: Locked to **Ghana Cedis (GHS)** (₵).
- **Dashboard**: View real-time statistics (Total Items, Weight, Value) and recent transactions.
- **Excel Logging**: Automatically logs every action (item creation, quantity change, deletion) to `gold_inventory_log.xlsx`.
- **Delete Protection**: Secure item deletion with confirmation.

## Setup Instructions

1.  **Create Virtual Environment**
    ```bash
    python -m venv gold
    ```

2.  **Activate Environment**
    - Windows (PowerShell):
      ```powershell
      .\gold\Scripts\Activate
      ```
    - Mac/Linux:
      ```bash
      source gold/bin/activate
      ```

3.  **Install Requirements**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Apply Migrations**
    ```bash
    python manage.py migrate
    ```

5.  **Create Superuser** (for Admin access)
    ```bash
    python manage.py createsuperuser
    ```

6.  **Run Server**
    ```bash
    python manage.py runserver
    ```

7.  **Access Application**
    Open your browser to [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Deployment Notes
- **Excel File**: The `gold_inventory_log.xlsx` file is generated in the project root. Ensure write permissions are available.
- **Currency**: The system is hardcoded for **GHS** (Ghana Cedis). To change this, you must modify `models.py`, `views.py`, and `utils.py`.
- **Karat**: Karat fields have been removed from the database schema.
