# Order Tracking Agent

A Flask-based order tracking system with a web interface for managing and querying orders, products, and customer information.

## Features

- **Order Management**: View order status, tracking information, and delivery details
- **Product Catalog**: Browse available products with specifications and pricing
- **Search Functionality**: Search orders by customer name or email
- **Web Interface**: User-friendly UI for interacting with the system
- **REST API**: Full API access for programmatic integration

## Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

## Installation

1. **Clone the repository** (or navigate to the project directory):
   ```bash
   cd my_first_agent
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   This will install:
   - Flask==3.0.0
   - Flask-CORS==4.0.0

## Running the Agent Locally

1. **Start the Flask server**:
   ```bash
   python app.py
   ```

2. **Access the web interface**:
   Open your browser and navigate to:
   ```
   http://localhost:5000
   ```

3. **Stop the server**:
   Press `Ctrl+C` in the terminal where the server is running

## API Endpoints

The agent provides the following REST API endpoints:

### Orders

- `GET /api/orders` - List all orders
  ```bash
  curl http://localhost:5000/api/orders
  ```

- `GET /api/orders/<order_id>` - Get specific order details
  ```bash
  curl http://localhost:5000/api/orders/12345
  ```

### Products

- `GET /api/products` - List all products
  ```bash
  curl http://localhost:5000/api/products
  ```

- `GET /api/products/<product_id>` - Get specific product details
  ```bash
  curl http://localhost:5000/api/products/p_001
  ```

### Search

- `GET /api/search?q=<query>` - Search orders by customer name or email
  ```bash
  curl http://localhost:5000/api/search?q=John
  ```

## Sample Data

The system comes pre-loaded with sample data:

### Sample Orders
- **Order #12345**: John Doe - Shipped
- **Order #12346**: Jane Smith - Processing
- **Order #12347**: Bob Wilson - Delivered

### Sample Products
- Electronics: Smartphones, Tablets
- Home & Kitchen: Espresso makers, Air fryers
- Fitness: Dumbbells, Yoga mats
- Outdoor: Tents
- Office: Standing desks

## Project Structure

```
my_first_agent/
├── app.py              # Flask application and API endpoints
├── agent_tools.py      # Agent tool functions
├── check_orders.py     # Order checking utilities
├── products.json       # Product catalog data
├── requirements.txt    # Python dependencies
├── templates/
│   └── index.html      # Web interface UI
└── README.md          # This file
```

## Using the Web Interface

1. **View All Orders**: The main page displays a list of all orders with their status
2. **Order Details**: Click on any order to view detailed information including:
   - Customer information
   - Order items with product details
   - Tracking number (if shipped)
   - Estimated delivery date
3. **Search**: Use the search bar to find orders by customer name or email
4. **Browse Products**: View the product catalog to see available items

## Troubleshooting

**Port already in use**: If port 5000 is already in use, you can change the port in [`app.py`](app.py:264):
```python
app.run(debug=True, port=5001)  # Change to a different port
```

**Missing dependencies**: If you encounter import errors, reinstall dependencies:
```bash
pip install -r requirements.txt
```

**Products not loading**: Ensure [`products.json`](products.json:1) is in the same directory as [`app.py`](app.py:1)

## License

This project is provided as-is for educational and demonstration purposes.