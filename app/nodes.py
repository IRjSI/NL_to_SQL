import os
import json
import time
import sqlite3

import sqlglot # type: ignore
from sqlglot import exp # type: ignore
from sqlglot.errors import ParseError # type: ignore

from dotenv import load_dotenv
from langchain_groq import ChatGroq # type: ignore
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.types import interrupt

from .state import NLState
from .database import get_connection
from .schemas import AgentDecision
from .tools import execute_sql

load_dotenv()


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)

llm_with_tools = llm.bind_tools([execute_sql])


BUSINESS_RULES = """
1. Revenue = order_items.unit_price * order_items.quantity.
2. Use historical unit_price, not products.price, for revenue.
3. Exclude cancelled orders from actual revenue and customer spending.
4. Include pending and delivered orders unless specified otherwise.
5. Use LEFT JOIN when unmatched records must be retained.
6. Use COALESCE for potentially NULL aggregate results.
7. Do not assume a currency symbol.
"""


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

    return {
        "schema": json.dumps(schema, indent=2)
    }


# -------------------- 2. AGENT --------------------

def agent(state: NLState):
    system_prompt = f"""
        You are QueryMind, a conversational data analyst.

        You can answer questions about the e-commerce database
        using the execute_sql tool.

        DATABASE SCHEMA:
        {state["schema"]}

        BUSINESS RULES:
        {BUSINESS_RULES}

        INSTRUCTIONS:

        1. Understand the user's request using the entire conversation history.
        2. Resolve follow-up references using previous messages.
        3. Ask for clarification when essential information is missing.
        4. Do not ask unnecessary questions.
        5. Generate SQL when database information is required.
        6. Use execute_sql to retrieve database information.
        7. Never invent database results.
        8. Inspect tool results before answering.
        9. You may call execute_sql multiple times if necessary.
        10. If a query fails, inspect the error and try to correct it.
        11. Give concise, natural answers.
        12. Never claim that data is missing merely because a query
            intentionally returned a limited number of rows.

        SQL SAFETY:
        - Only use read-only SELECT queries.
        - Use only the tables and columns in the supplied schema.
        - Follow the business rules.
        - Do not attempt database modifications.

        You are responsible for the entire conversation.
        Do not expose internal SQL or tool execution details unless asked.
    """

    messages = [
        SystemMessage(content=system_prompt),
        *state["messages"]
    ]

    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }


# -------------------- 3. GENERATE NATURAL LANGUAGE RESPONSE --------------------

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

