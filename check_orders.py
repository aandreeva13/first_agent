#!/usr/bin/env python3
"""
Simple Order Tracking System
Allows checking order status and retrieving product information
"""

import json
from datetime import datetime

# Sample order database
ORDERS = {
    "12345": {
        "order_id": "12345",
        "customer_name": "John Doe",
        "customer_email": "john.doe@example.com",
        "items": [
            {
                "product_id": "p_001",
                "quantity": 1,
                "price_at_order": 999.00
            }
        ],
        "total_amount": 999.00,
        "status": "Shipped",
        "order_date": "2026-01-10",
        "estimated_delivery": "2026-01-15",
        "tracking_number": "TRK-789456123",
        "shipping_address": "123 Main St, Anytown, CA 90210"
    },
    "12346": {
        "order_id": "12346",
        "customer_name": "Jane Smith",
        "customer_email": "jane.smith@example.com",
        "items": [
            {
                "product_id": "p_002",
                "quantity": 2,
                "price_at_order": 499.00
            }
        ],
        "total_amount": 998.00,
        "status": "Processing",
        "order_date": "2026-01-12",
        "estimated_delivery": "2026-01-20",
        "tracking_number": None,
        "shipping_address": "456 Oak Ave, Somewhere, NY 10001"
    }
}

def load_products():
    """Load product data from products.json"""
    try:
        with open("products.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: products.json file not found")
        return []
    except json.JSONDecodeError:
        print("Error: Invalid JSON in products.json")
        return []

def get_product_by_id(products, product_id):
    """Find a product by its ID"""
    for product in products:
        if product.get("id") == product_id:
            return product
    return None

def check_order_status(order_id):
    """Check the status of an order by ID"""
    order_id = str(order_id).lstrip("#")
    
    if order_id not in ORDERS:
        return None, f"Order #{order_id} not found"
    
    order = ORDERS[order_id]
    products = load_products()
    
    # Build detailed order information
    order_details = {
        "order_id": order["order_id"],
        "customer": order["customer_name"],
        "status": order["status"],
        "order_date": order["order_date"],
        "estimated_delivery": order["estimated_delivery"],
        "tracking_number": order["tracking_number"],
        "total_amount": order["total_amount"],
        "items": []
    }
    
    # Add product details for each item
    for item in order["items"]:
        product = get_product_by_id(products, item["product_id"])
        if product:
            order_details["items"].append({
                "product_name": product["name"],
                "product_id": product["id"],
                "quantity": item["quantity"],
                "price": item["price_at_order"],
                "subtotal": item["quantity"] * item["price_at_order"],
                "warranty": product.get("warranty", "Not specified")
            })
        else:
            order_details["items"].append({
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "price": item["price_at_order"],
                "subtotal": item["quantity"] * item["price_at_order"],
                "note": "Product details not found"
            })
    
    return order_details, None

def display_order_status(order_id):
    """Display order status in a user-friendly format"""
    order, error = check_order_status(order_id)
    
    if error:
        print(f"\n❌ {error}")
        return
    
    print("\n" + "="*50)
    print(f"📦 ORDER STATUS - #{order['order_id']}")
    print("="*50)
    print(f"Customer: {order['customer']}")
    print(f"Status: {order['status']}")
    print(f"Order Date: {order['order_date']}")
    print(f"Estimated Delivery: {order['estimated_delivery']}")
    
    if order['tracking_number']:
        print(f"Tracking Number: {order['tracking_number']}")
    else:
        print("Tracking Number: Pending shipment")
    
    print("\n📋 Order Items:")
    print("-" * 50)
    for item in order['items']:
        print(f"  • {item.get('product_name', item['product_id'])}")
        print(f"    Quantity: {item['quantity']} | Price: ${item['price']:.2f}")
        print(f"    Subtotal: ${item['subtotal']:.2f}")
        print(f"    Warranty: {item.get('warranty', 'Not specified')}")
        if 'note' in item:
            print(f"    Note: {item['note']}")
    
    print("-" * 50)
    print(f"Total Amount: ${order['total_amount']:.2f}")
    print("="*50)

def list_all_orders():
    """List all orders in the system"""
    print("\n📋 All Orders:")
    print("-" * 50)
    for order_id, order in ORDERS.items():
        print(f"Order #{order_id}: {order['status']} - {order['customer_name']}")
    print("-" * 50)

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "check" and len(sys.argv) > 2:
            display_order_status(sys.argv[2])
        elif command == "list":
            list_all_orders()
        else:
            print("Usage:")
            print("  python check_orders.py check <order_id>  - Check order status")
            print("  python check_orders.py list              - List all orders")
    else:
        # Default: check order #12345
        display_order_status("12345")