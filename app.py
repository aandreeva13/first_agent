#!/usr/bin/env python3
"""
Flask Server for Order Tracking System
Provides REST API endpoints for checking order status
"""

from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
import json
from datetime import datetime

from agent_tools import getOrderStatus, checkProductQuantity, listAllOrders, listAllProducts, searchOrders, searchProducts
from support_bot.factory import build_support_bot

app = Flask(__name__)
CORS(app)

SUPPORT_BOT = build_support_bot()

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
                "product_id": "p_101",
                "quantity": 2,
                "price_at_order": 549.99
            }
        ],
        "total_amount": 1099.98,
        "status": "Processing",
        "order_date": "2026-01-12",
        "estimated_delivery": "2026-01-20",
        "tracking_number": None,
        "shipping_address": "456 Oak Ave, Somewhere, NY 10001"
    },
    "12347": {
        "order_id": "12347",
        "customer_name": "Bob Wilson",
        "customer_email": "bob.wilson@example.com",
        "items": [
            {
                "product_id": "p_201",
                "quantity": 1,
                "price_at_order": 549.00
            },
            {
                "product_id": "p_302",
                "quantity": 2,
                "price_at_order": 45.00
            }
        ],
        "total_amount": 639.00,
        "status": "Delivered",
        "order_date": "2026-01-05",
        "estimated_delivery": "2026-01-10",
        "tracking_number": "TRK-123456789",
        "shipping_address": "789 Pine Rd, Nowhere, TX 75001"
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
        "email": order["customer_email"],
        "status": order["status"],
        "order_date": order["order_date"],
        "estimated_delivery": order["estimated_delivery"],
        "tracking_number": order["tracking_number"],
        "total_amount": order["total_amount"],
        "shipping_address": order["shipping_address"],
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
                "warranty": product.get("warranty", "Not specified"),
                "category": product.get("category", "N/A")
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

@app.route('/')
def index():
    """Serve the main UI page"""
    return render_template_string(open('templates/index.html', encoding='utf-8').read())

@app.route('/api/orders', methods=['GET'])
def list_orders():
    """List all orders"""
    result = listAllOrders()
    
    # Transform data to match expected format
    transformed_orders = []
    for order in result.data:
        transformed_orders.append({
            "order_id": order["order_id"],
            "customer": order["customer_name"],
            "status": order["status"],
            "order_date": order["order_date"],
            "total_amount": order["total_amount"]
        })
    
    return jsonify({"orders": transformed_orders, "reasoning": result.reasoning, "tool_name": result.tool_name})

@app.route('/api/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    """Get order details by ID"""
    result = getOrderStatus(order_id)

    if not result.success:
        return jsonify({"error": result.error, "reasoning": result.reasoning, "tool_name": result.tool_name}), 404

    # Transform data to match expected format
    order_data = result.data
    products = load_products()

    transformed_order = {
        "order_id": order_data["order_id"],
        "customer": order_data["customer_name"],
        "email": order_data["customer_email"],
        "status": order_data["status"],
        "order_date": order_data["order_date"],
        "estimated_delivery": order_data["estimated_delivery"],
        "tracking_number": order_data["tracking_number"],
        "total_amount": order_data["total_amount"],
        "items": []
    }

    # Transform items with product details
    for item in order_data["items"]:
        product = get_product_by_id(products, item["product_id"])
        if product:
            transformed_order["items"].append({
                "product_name": product["name"],
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "price": item["price"],
                "subtotal": item["quantity"] * item["price"]
            })
        else:
            transformed_order["items"].append({
                "product_name": f"Product {item['product_id']}",
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "price": item["price"],
                "subtotal": item["quantity"] * item["price"]
            })

    return jsonify({"order": transformed_order, "reasoning": result.reasoning, "tool_name": result.tool_name})

@app.route('/api/products', methods=['GET'])
def list_products():
    """List all products"""
    result = listAllProducts()
    return jsonify({"products": result.data, "reasoning": result.reasoning, "tool_name": result.tool_name})

@app.route('/api/products/<product_id>', methods=['GET'])
def get_product(product_id):
    """Get product details by ID"""
    products = load_products()
    product = get_product_by_id(products, product_id)
    
    if not product:
        return jsonify({"error": f"Product {product_id} not found"}), 404
    
    return jsonify({"product": product})

@app.route('/api/search', methods=['GET'])
def search():
    """Search orders by customer name or email"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({"error": "Search query required"}), 400
    
    result = searchOrders(query)
    
    # Transform data to match expected format
    transformed_results = []
    for order in result.data:
        transformed_results.append({
            "order_id": order["order_id"],
            "customer": order["customer_name"],
            "email": order["customer_email"],
            "status": order["status"],
            "order_date": order["order_date"],
            "total_amount": order["total_amount"]
        })
    
    return jsonify({"results": transformed_results, "count": len(transformed_results), "reasoning": result.reasoning, "tool_name": result.tool_name})

@app.route('/api/products/search', methods=['GET'])
def search_products():
    """Search products by name, brand, or category"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({"error": "Search query required"}), 400

    # Keep the existing tool endpoint (backwards compatible)
    result = searchProducts(query)

    return jsonify({"results": result.data, "count": len(result.data), "reasoning": result.reasoning, "tool_name": result.tool_name})

@app.route('/api/chat', methods=['POST'])
def chat():
    """Anatomy-of-an-Agent chat endpoint.

    Request body: {"message": "..."}
    Response: {"answer": "...", "debug": {"plan": ..., "tool": ...}}
    """

    payload = request.get_json(silent=True) or {}
    message = str(payload.get('message', '')).strip()
    if not message:
        return jsonify({"error": "message is required"}), 400

    state = SUPPORT_BOT.run(message)

    return jsonify(
        {
            "answer": state.final_answer,
            "debug": {
                "plan": state.plan.__dict__ if state.plan else None,
                "tool": state.tool_result.to_dict() if state.tool_result else None,
                "context": state.context,
            },
        }
    )


if __name__ == '__main__':
    print("Starting Order Tracking Server...")
    print("Access the UI at: http://localhost:5000")
    print("API endpoints:")
    print("  GET  /api/orders - List all orders")
    print("  GET  /api/orders/<id> - Get order details")
    print("  GET  /api/products - List all products")
    print("  GET  /api/products/<id> - Get product details")
    print("  GET  /api/search?q=<query> - Search orders")
    print("  POST /api/chat - Refactored SupportBot endpoint")
    app.run(debug=True, port=5000)