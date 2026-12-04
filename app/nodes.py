import os
import json
import time
import sqlite3

import sqlglot # type: ignore
from sqlglot import exp # type: ignore
from sqlglot.errors import ParseError # type: ignore

from dotenv import load_dotenv
from langchain_groq import ChatGroq # type: ignore
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import interrupt

from .state import NLState
from .database import get_connection
from .schemas import AgentDecision

load_dotenv()


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)

agent_llm = llm.with_structured_output(
    AgentDecision,
    method="json_schema",
    strict=True
)


BUSINESS_RULES = """
1. Revenue = order_items.unit_price * order_items.quantity.
2. Use historical unit_price, not products.price, for revenue.
3. Exclude cancelled orders from actual revenue and customer spending.
4. Include pending and delivered orders unless specified otherwise.
5. Use LEFT JOIN when unmatched records must be retained.
6. Use COALESCE for potentially NULL aggregate results.
7. Do not assume a currency symbol.
"""


ALLOWED_TABLES = {
    "customers",
    "orders",
    "products",
    "order_items"
}

MAX_RETRIES = 2
MAX_ROWS = 100
TIMEOUT_SECONDS = 5


# -------------------- 1. RETRIEVE DATABASE SCHEMA --------------------

def retrieve_schema(state: NLState):
    # 1. Get database connection
    conn = get_connection()

    try:
        # 2. Retrieve all table names
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT GLOB 'sqlite_*'
        """)

        tables = [row[0] for row in cursor.fetchall()]
        schema = {}

        for table in tables:
            cursor.execute(f'PRAGMA table_info("{table}");')

            columns = [
                {
                    "name": col[1],
                    "type": col[2],
                    "nullable": not bool(col[3]),
                    "primary_key": bool(col[5])
                }
                for col in cursor.fetchall()
            ]
        
            cursor.execute(f'PRAGMA foreign_key_list("{table}")')

            foreign_keys = [
                {
                    "from_column": fk[3],
                    "to_table": fk[2],
                    "to_column": fk[4]
                }
                for fk in cursor.fetchall()
            ]

            schema[table] = {
                "columns": columns,
                "foreign_keys": foreign_keys
            }

    finally:
        conn.close()


# -------------------- 2. AGENT --------------------

def agent(state: NLState):
    question = state["question"]
    schema = state["schema"]
    messages = state.get("messages", [])
    error = state.get("error", "")
    retry_count = state.get("retry_count", 0)

    history = "\n".join(
        f"{message.type}: {message.content}"
        for message in messages
    )

    prompt = f"""
        You are a conversational Natural Language to SQL agent.

        Your task is to understand the user's request and decide
        whether to ask for clarification or generate SQL.

        DATABASE SCHEMA:
        {schema}

        CONVERSATION HISTORY:
        {history}

        LATEST USER REQUEST:
        {question}

        BUSINESS RULES:
        {BUSINESS_RULES}

        PREVIOUS SQL ERROR:
        {error}

        RETRY COUNT:
        {retry_count}

        INSTRUCTIONS:

        1. Understand the user's intent using the conversation history.
        2. Resolve references such as "it", "that product",
        "second best", and other follow-up expressions.
        3. Ask for clarification only when essential information
        is genuinely missing.
        4. Do not ask for optional filters or unnecessary details.
        5. If the request is clear, generate a fresh SQLite query.
        6. Generate read-only SELECT queries only.
        7. Use only tables and columns present in the schema.
        8. If a previous SQL error exists, correct the query.
        9. Do not invent database values or query results.

        DECISION:

        - If clarification is necessary:
        action = "clarify"
        message = your clarification question
        sql_query = ""

        - If the request is clear:
        action = "query"
        message = ""
        sql_query = your SQL query

        Return the structured decision.
    """

    decision = agent_llm.invoke(prompt)

    if decision.action == "clarify":

        return {
            "clarification_question": decision.message,
            "error": ""
        }

    return {
        "sql_query": decision.sql_query,
        "clarification_question": "",
        "error": ""
    }


# -------------------- 3. ASK FOR CLARIFICATION --------------------

def ask_clarification(state: NLState):
    question = state["clarification_question"]

    answer = interrupt({
        "question": question
    })

    return {
        "messages": [
            AIMessage(content=question),
            HumanMessage(content=answer)
        ],
        "clarification_answer": answer,
        "clarification_question": ""
    }


# -------------------- 4. VALIDATE SQL --------------------

def validate_sql(sql_query: str):

    try:
        parsed = sqlglot.parse(sql_query, read="sqlite")

        if len(parsed) != 1 or parsed[0] is None:
            return "Exactly one SQL statement is required"

        query = parsed[0]

        if query.key != "select":
            return "Only SELECT queries are allowed"

        for table in query.find_all(exp.Table):

            if table.db or table.catalog:
                return "Qualified table access is not allowed"

        ctes = {
            cte.alias_or_name.lower()
            for cte in query.find_all(exp.CTE)
        }

        tables = {
            table.name.lower()
            for table in query.find_all(exp.Table)
            if table.name.lower() not in ctes
        }

        if not tables.issubset(ALLOWED_TABLES):
            return "Table access denied"

        return ""

    except ParseError:
        return "Invalid SQL syntax"


# -------------------- 5. VALIDATE AND EXECUTE SQL --------------------

def validate_and_execute(state: NLState):
    sql_query = state["sql_query"]

    error = validate_sql(sql_query)

    if error:
        return {
            "error": error,
            "retry_count": state.get("retry_count", 0) + 1
        }

    conn = sqlite3.connect(
        "file:database/shop.db?mode=ro",
        uri=True
    )

    start_time = time.monotonic()

    def progress_handler():
        return int(
            time.monotonic() - start_time > TIMEOUT_SECONDS
        )

    conn.set_progress_handler(progress_handler, 1000)

    try:
        cursor = conn.cursor()
        cursor.execute(sql_query)

        if cursor.description is None:
            return {
                "error": "Query returned no result columns",
                "retry_count": state.get("retry_count", 0) + 1
            }

        columns = [
            description[0]
            for description in cursor.description
        ]

        results = cursor.fetchmany(MAX_ROWS)

        formatted_results = [
            dict(zip(columns, row))
            for row in results
        ]

        return {
            "query_result": formatted_results,
            "error": "",
            "retry_count": 0
        }

    except sqlite3.OperationalError as e:

        if "interrupted" in str(e).lower():
            error = "Query execution timed out"
        else:
            error = str(e)

        return {
            "error": error,
            "retry_count": state.get("retry_count", 0) + 1
        }

    except sqlite3.Error as e:

        return {
            "error": str(e),
            "retry_count": state.get("retry_count", 0) + 1
        }

    finally:
        conn.close()


# -------------------- 6. GENERATE NATURAL LANGUAGE RESPONSE --------------------

def generate_response(state: NLState):

    if state.get("error"):

        return {
            "response": (
                f"Unable to execute the query: {state['error']}"
            )
        }
    
    question = state["question"]
    query_result = state.get("query_result", [])

    prompt = f"""
        You are a data analyst.

        Answer the user's question using ONLY the SQL query results.

        USER QUESTION:
        {question}

        SQL RESULTS:
        {query_result}

        INSTRUCTIONS:
        1. Give a clear and concise answer.
        2. Include relevant names and numbers.
        3. Do not invent information.
        4. If results are empty, say that no matching records were found.
        5. Treat returned rows as the final query result.
        6. A single returned row does not mean only one entity
        exists in the database.
        7. Do not infer the total number of entities from the
        number of returned rows.
    """

    response = llm.invoke(prompt)

    return {
        "response": response.content
    }

