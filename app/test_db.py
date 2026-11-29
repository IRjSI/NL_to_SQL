from .graph import graph


result = graph.invoke({
    "question": (
        "Show all delivered orders, including order ID, customer name, order date, and total order value."
    ),
    "schema": "",
    "sql_query": "",
    "query_result": [],
    "response": "",
    "error": "",
    "retry_count": 0
})

print(result["response"])
print("Generated SQL:", result["sql_query"])






# from .database import get_connection

# conn = get_connection()

# cursor = conn.cursor()
# cursor.execute("SELECT SUM(oi.unit_price * oi.quantity) AS total_revenue FROM order_items oi JOIN orders o ON oi.order_id = o.id WHERE o.status != 'cancelled';")

# columns = [description[0] for description in cursor.description]

# # Fetch results here
# results = cursor.fetchall()

# formatted_results = [
#     dict(zip(columns, row))
#     for row in results
# ]

# print(formatted_results)