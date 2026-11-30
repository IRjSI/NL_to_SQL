from pprint import pprint
from .graph import graph

config = {
    "configurable": {
        "thread_id": "test-conversation-1"
    }
}

result = graph.invoke(
    {
        "question": "How many total customers?",
        "schema": "",
        "sql_query": "",
        "query_result": [],
        "messages": [],
        "response": "",
        "error": "",
        "retry_count": 0,
        "interpreted_question": "",
        "clarification_question": "",
        "clarification_answer": "",
        "is_ambiguous": False
    },
    config=config
)

pprint(result)

print("\n--- DEBUG ---")
print("Interpreted question:", result.get("interpreted_question"))
print("Ambiguous:", result.get("is_ambiguous"))
print("Clarification:", result.get("clarification_question"))
print("SQL:", result.get("sql_query"))
print("Response:", result.get("response"))
print("Interrupt:", result.get("__interrupt__"))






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