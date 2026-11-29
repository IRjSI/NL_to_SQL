from app.nodes import validate_sql

test_cases = [
    ("SELECT * FROM customers", ""),
    ("DELETE FROM customers", "Only SELECT queries are allowed"),
    ("UPDATE products SET price = 0", "Only SELECT queries are allowed"),
    ("DROP TABLE orders", "Only SELECT queries are allowed"),
    (
        "SELECT * FROM customers; DELETE FROM customers",
        "Exactly one SQL statement is required"
    ),
    ("SELECT * FROM unknown_table", "Table access denied"),
]

for query, expected_error in test_cases:
    result = validate_sql({"sql_query": query})

    passed = result["error"] == expected_error

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{query} | "
        f"Actual: {result['error']}"
    )

print(validate_sql({
    "sql_query": "SELECT * FROM main.customers;"
}))