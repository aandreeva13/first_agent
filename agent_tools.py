"""
Agent Function Tools
This module provides tools that the agent can use to perform various operations.
Each tool includes a description and reasoning for when to use it.
"""

from typing import Dict, Any, Optional
import json

# Mock order data
MOCK_ORDERS = {
    "12345": {
        "order_id": "12345",
        "customer_name": "John Doe",
        "customer_email": "john.doe@example.com",
        "status": "Shipped",
        "order_date": "2026-01-10",
        "estimated_delivery": "2026-01-15",
        "tracking_number": "TRK-789456123",
        "total_amount": 999.00,
        "items": [
            {"product_id": "p_001", "quantity": 1, "price": 999.00}
        ]
    },
    "12346": {
        "order_id": "12346",
        "customer_name": "Jane Smith",
        "customer_email": "jane.smith@example.com",
        "status": "Processing",
        "order_date": "2026-01-12",
        "estimated_delivery": "2026-01-20",
        "tracking_number": None,
        "total_amount": 1099.98,
        "items": [
            {"product_id": "p_101", "quantity": 2, "price": 549.99}
        ]
    },
    "12347": {
        "order_id": "12347",
        "customer_name": "Bob Wilson",
        "customer_email": "bob.wilson@example.com",
        "status": "Delivered",
        "order_date": "2026-01-05",
        "estimated_delivery": "2026-01-10",
        "tracking_number": "TRK-123456789",
        "total_amount": 639.00,
        "items": [
            {"product_id": "p_201", "quantity": 1, "price": 549.00},
            {"product_id": "p_302", "quantity": 2, "price": 45.00}
        ]
    }
}

# Mock product inventory data
MOCK_INVENTORY = {
    "p_001": {
        "product_id": "p_001",
        "name": "Premium Laptop",
        "quantity": 15,
        "price": 999.00,
        "category": "Electronics",
        "warranty": "2 years"
    },
    "p_101": {
        "product_id": "p_101",
        "name": "Wireless Headphones",
        "quantity": 42,
        "price": 549.99,
        "category": "Electronics",
        "warranty": "1 year"
    },
    "p_201": {
        "product_id": "p_201",
        "name": "Smart Watch",
        "quantity": 8,
        "price": 549.00,
        "category": "Electronics",
        "warranty": "1 year"
    },
    "p_302": {
        "product_id": "p_302",
        "name": "Phone Case",
        "quantity": 150,
        "price": 45.00,
        "category": "Accessories",
        "warranty": "6 months"
    },
    "p_401": {
        "product_id": "p_401",
        "name": "USB-C Cable",
        "quantity": 200,
        "price": 19.99,
        "category": "Accessories",
        "warranty": "1 year"
    }
}


class ToolResult:
    """Result of a tool execution with reasoning"""
    def __init__(self, success: bool, data: Any, reasoning: str, tool_name: str, error: Optional[str] = None):
        self.success = success
        self.data = data
        self.reasoning = reasoning
        self.tool_name = tool_name
        self.error = error
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "success": self.success,
            "data": self.data,
            "reasoning": self.reasoning,
            "tool_name": self.tool_name
        }
        if self.error:
            result["error"] = self.error
        return result


def getOrderStatus(order_id: str) -> ToolResult:
    """
    Get the status of an order by its ID.
    
    REASONING FOR USE:
    - Use this tool when the user asks about order status, tracking, or delivery information
    - Use when user mentions "order", "track", "status", "delivery", or "shipping"
    - Use when user provides an order ID (5-digit number)
    
    Args:
        order_id: The order ID to look up (e.g., "12345")
    
    Returns:
        ToolResult with order details or error message
    """
    # Step 1: Clean the order ID (remove # prefix if present)
    order_id = str(order_id).lstrip("#")
    
    # Step 2: Check if order exists in the system
    if order_id not in MOCK_ORDERS:
        return ToolResult(
            success=False,
            data=None,
            reasoning=f"Step 1: User requested order status for order ID '{order_id}'.\nStep 2: I chose the 'getOrderStatus' tool because the user's message contains keywords related to order tracking or status checking.\nStep 3: I searched for order ID '{order_id}' in the order database.\nStep 4: The order was not found in the system. Available orders are: {', '.join(MOCK_ORDERS.keys())}.",
            tool_name="getOrderStatus",
            error=f"Order #{order_id} not found. Available orders: {', '.join(MOCK_ORDERS.keys())}"
        )
    
    # Step 3: Retrieve the order details
    order = MOCK_ORDERS[order_id]
    
    return ToolResult(
        success=True,
        data=order,
        reasoning=f"Step 1: User requested order status for order ID '{order_id}'.\nStep 2: I chose the 'getOrderStatus' tool because the user's message contains keywords related to order tracking or status checking.\nStep 3: I searched for order ID '{order_id}' in the order database.\nStep 4: Successfully found the order. The order belongs to customer '{order['customer_name']}' and has a status of '{order['status']}'.\nStep 5: Retrieved complete order details including items, total amount, tracking number, and delivery information.",
        tool_name="getOrderStatus"
    )


def checkProductQuantity(product_id: str) -> ToolResult:
    """
    Check the available quantity of a product in inventory.
    
    REASONING FOR USE:
    - Use this tool when the user asks about product availability, stock, or quantity
    - Use when user mentions "stock", "available", "quantity", "inventory", or "in stock"
    - Use when user wants to know if a product can be ordered
    
    Args:
        product_id: The product ID to check (e.g., "p_001")
    
    Returns:
        ToolResult with product quantity information or error message
    """
    # Step 1: Clean the product ID
    product_id = str(product_id).lower().strip()
    
    # Step 2: Check if product exists in inventory
    if product_id not in MOCK_INVENTORY:
        return ToolResult(
            success=False,
            data=None,
            reasoning=f"Step 1: User requested quantity check for product ID '{product_id}'.\nStep 2: I chose the 'checkProductQuantity' tool because the user's message contains keywords related to product availability or stock checking.\nStep 3: I searched for product ID '{product_id}' in the inventory database.\nStep 4: The product was not found in the inventory. Available products are: {', '.join(MOCK_INVENTORY.keys())}.",
            tool_name="checkProductQuantity",
            error=f"Product '{product_id}' not found. Available products: {', '.join(MOCK_INVENTORY.keys())}"
        )
    
    # Step 3: Retrieve product details
    product = MOCK_INVENTORY[product_id]
    
    # Step 4: Determine stock status based on quantity
    if product["quantity"] == 0:
        stock_status = "Out of stock"
    elif product["quantity"] < 10:
        stock_status = "Low stock"
    else:
        stock_status = "In stock"
    
    return ToolResult(
        success=True,
        data={
            "product_id": product["product_id"],
            "name": product["name"],
            "quantity": product["quantity"],
            "stock_status": stock_status,
            "price": product["price"],
            "category": product["category"]
        },
        reasoning=f"Step 1: User requested quantity check for product ID '{product_id}'.\nStep 2: I chose the 'checkProductQuantity' tool because the user's message contains keywords related to product availability or stock checking.\nStep 3: I searched for product ID '{product_id}' in the inventory database.\nStep 4: Successfully found the product '{product['name']}' with {product['quantity']} units available.\nStep 5: Determined stock status as '{stock_status}' based on the available quantity.",
        tool_name="checkProductQuantity"
    )


def listAllOrders() -> ToolResult:
    """
    List all orders in the system.
    
    REASONING FOR USE:
    - Use this tool when the user asks to see all orders, list orders, or view order history
    - Use when user mentions "all orders", "list orders", "show orders", or "order history"
    
    Returns:
        ToolResult with list of all orders
    """
    # Step 1: Retrieve all orders from the database
    orders_list = list(MOCK_ORDERS.values())
    
    return ToolResult(
        success=True,
        data=orders_list,
        reasoning=f"Step 1: User requested to see all orders.\nStep 2: I chose the 'listAllOrders' tool because the user's message contains keywords like 'all orders', 'list orders', or 'show orders'.\nStep 3: I retrieved all orders from the order database.\nStep 4: Found {len(orders_list)} orders in the system. Each order contains customer information, status, items, and delivery details.",
        tool_name="listAllOrders"
    )


def listAllProducts() -> ToolResult:
    """
    List all products in the catalog.
    
    REASONING FOR USE:
    - Use this tool when the user asks to see products, browse catalog, or view available items
    - Use when user mentions "products", "catalog", "items", or "what do you have"
    
    Returns:
        ToolResult with list of all products
    """
    # Step 1: Retrieve all products from the catalog
    products_list = load_products_from_json()
    
    return ToolResult(
        success=True,
        data=products_list,
        reasoning=f"Step 1: User requested to see all products.\nStep 2: I chose the 'listAllProducts' tool because the user's message contains keywords like 'products', 'catalog', 'items', or 'what do you have'.\nStep 3: I retrieved all products from the product catalog database.\nStep 4: Found {len(products_list)} products in the catalog. Each product includes name, price, category, warranty, and available quantity.",
        tool_name="listAllProducts"
    )


def searchOrders(query: str) -> ToolResult:
    """
    Search for orders by customer name or email.
    
    REASONING FOR USE:
    - Use this tool when the user wants to find orders by customer information
    - Use when user mentions "search", "find", or provides a customer name/email
    
    Args:
        query: Search query (customer name or email)
    
    Returns:
        ToolResult with matching orders
    """
    # Step 1: Clean and normalize the search query
    query = query.lower().strip()
    results = []
    
    # Step 2: Search through all orders for matches
    for order in MOCK_ORDERS.values():
        if (query in order["customer_name"].lower() or
            query in order["customer_email"].lower()):
            results.append(order)
    
    return ToolResult(
        success=True,
        data=results,
        reasoning=f"Step 1: User searched for orders matching '{query}'.\nStep 2: I chose the 'searchOrders' tool because the user's message contains keywords like 'search', 'find', or provides a customer name/email to look up.\nStep 3: I normalized the search query to lowercase for case-insensitive matching.\nStep 4: I searched through all orders in the database, comparing the query against customer names and email addresses.\nStep 5: Found {len(results)} matching order(s) that contain '{query}' in either the customer name or email field.",
        tool_name="searchOrders"
    )


def load_products_from_json():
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


def searchProducts(query: str) -> ToolResult:
    """
    Search for products by name, brand, or description.
    
    REASONING FOR USE:
    - Use this tool when the user asks about a specific product by name or keyword
    - Use when user mentions "pro model", "smartphone", "laptop", or any product type
    - Use when user asks about product prices, features, or specifications
    
    Args:
        query: Search query (product name, brand, or keyword)
    
    Returns:
        ToolResult with matching products
    """
    # Step 1: Clean and normalize the search query
    query = query.lower().strip()
    # Split query into individual words for more flexible matching
    keywords = [k for k in query.split() if k and k not in ['?', '!', '.', ',']]
    results = []
    
    # Load products from products.json
    products = load_products_from_json()
    
    # Step 2: Search through all products for matches
    for product in products:
        product_text = f"{product.get('name', '')} {product.get('brand', '')} {product.get('category', '')} {product.get('description', '')}".lower()
        
        # Check if ANY keyword matches (OR logic for more flexible search)
        if any(keyword in product_text for keyword in keywords):
            results.append(product)
    
    return ToolResult(
        success=True,
        data=results,
        reasoning=f"Step 1: User searched for products matching '{query}'.\nStep 2: I chose the 'searchProducts' tool because the user's message contains keywords related to finding a specific product.\nStep 3: I normalized the search query to lowercase and split it into keywords: {keywords}.\nStep 4: I searched through all products in the catalog, checking if any keyword matches the product name, brand, category, or description.\nStep 5: Found {len(results)} matching product(s) that contain one or more of the keywords.",
        tool_name="searchProducts"
    )


# Tool registry for agent to use
AVAILABLE_TOOLS = {
    "getOrderStatus": {
        "function": getOrderStatus,
        "description": "Get the status of an order by its ID",
        "parameters": {
            "order_id": "string - The order ID to look up"
        },
        "use_when": "User asks about order status, tracking, or delivery information"
    },
    "checkProductQuantity": {
        "function": checkProductQuantity,
        "description": "Check the available quantity of a product in inventory",
        "parameters": {
            "product_id": "string - The product ID to check"
        },
        "use_when": "User asks about product availability, stock, or quantity"
    },
    "listAllOrders": {
        "function": listAllOrders,
        "description": "List all orders in the system",
        "parameters": {},
        "use_when": "User asks to see all orders or order history"
    },
    "listAllProducts": {
        "function": listAllProducts,
        "description": "List all products in the catalog",
        "parameters": {},
        "use_when": "User asks to see products or browse catalog"
    },
    "searchOrders": {
        "function": searchOrders,
        "description": "Search for orders by customer name or email",
        "parameters": {
            "query": "string - Search query (customer name or email)"
        },
        "use_when": "User wants to find orders by customer information"
    },
    "searchProducts": {
        "function": searchProducts,
        "description": "Search for products by name, brand, or category",
        "parameters": {
            "query": "string - Search query (product name, brand, or keyword)"
        },
        "use_when": "User asks about a specific product by name or keyword, or asks about product prices/features"
    }
}


def getToolInfo() -> str:
    """Get information about all available tools"""
    info = "Available Tools:\n\n"
    for tool_name, tool_data in AVAILABLE_TOOLS.items():
        info += f"[TOOL] {tool_name}\n"
        info += f"   Description: {tool_data['description']}\n"
        info += f"   Use when: {tool_data['use_when']}\n"
        if tool_data['parameters']:
            info += f"   Parameters: {', '.join(tool_data['parameters'].keys())}\n"
        info += "\n"
    return info


if __name__ == "__main__":
    # Test the tools
    print("=" * 50)
    print("Testing Agent Tools")
    print("=" * 50)
    
    print("\n1. Testing getOrderStatus:")
    result = getOrderStatus("12345")
    print(json.dumps(result.to_dict(), indent=2))
    
    print("\n2. Testing checkProductQuantity:")
    result = checkProductQuantity("p_001")
    print(json.dumps(result.to_dict(), indent=2))
    
    print("\n3. Testing listAllOrders:")
    result = listAllOrders()
    print(json.dumps(result.to_dict(), indent=2))
    
    print("\n4. Testing listAllProducts:")
    result = listAllProducts()
    print(json.dumps(result.to_dict(), indent=2))
    
    print("\n5. Testing searchOrders:")
    result = searchOrders("john")
    print(json.dumps(result.to_dict(), indent=2))
    
    print("\n" + "=" * 50)
    print(getToolInfo())