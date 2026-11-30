import os
import json
import time

from .state import NLState
from .database import get_connection
from .schemas import AgentResponse, IsAmbiguous

from langchain_groq import ChatGroq # type: ignore
from langgraph.types import interrupt
from langchain_core.messages import AIMessage, HumanMessage

import sqlite3
import sqlglot # type: ignore
from sqlglot import exp # type: ignore
from sqlglot.errors import ParseError # type: ignore

from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
MODEL_NAME="openai/gpt-oss-120b"

llm = ChatGroq(
    model=MODEL_NAME,
    api_key=api_key,
    temperature=0
)

structured_llm = llm.with_structured_output(
    AgentResponse,
    method="json_schema",
    strict=True
)

structured_llm_ambigious = llm.with_structured_output(
    IsAmbiguous,
    method="json_schema",
    strict=True
)

BUSINESS_RULES = """
    1. Revenue = order_items.unit_price * order_items.quantity.
    2. Use historical unit_price, not products.price, for revenue.
    3. Exclude cancelled orders from actual revenue and customer spending.
    4. Include pending and delivered orders unless specified otherwise.
    5. Use LEFT JOIN when retaining unmatched records is necessary.
    6. Use COALESCE for potentially NULL aggregate results.
    7. Do not assume a currency symbol.
"""

def retrieve_schema(state: NLState):
    # 1. Get database connection
    conn = get_connection()

    try:
        # 2. Retrieve all table names
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'")
        tables = [row[0] for row in cursor.fetchall()]
        
        # 3. Retrieve columns for each table
        schema = {}
        for table in tables:
            cursor.execute(f'PRAGMA table_info("{table}");')

            columns = [
                {"name": col[1], "type": col[2], "nullable": not col[3], "primary_key": bool(col[5])}
                for col in cursor.fetchall()
            ]
        
            # 4. Retrieve foreign key relationships
            cursor.execute(f'PRAGMA foreign_key_list("{table}");')

            foreign_keys = [
                {
                    "from_column": fk[3],
                    "to_table": fk[2],
                    "to_column": fk[4],
                    "on_update": fk[5],
                    "on_delete": fk[6]
                }
                for fk in cursor.fetchall()
            ]

            # 5. Format everything into a string
            schema[table] = {
                "columns": columns,
                "foreign_keys": foreign_keys
            }
    finally:
        conn.close()

    schema_text = json.dumps(schema, indent=2)

    return {
        "schema": schema_text
    }


def rewrite_question(state: NLState):
    question = state["question"]
    messages = state["messages"]

    if not messages:
        return {
            "interpreted_question": question
        }

    history = "\n".join(
        f"{message.type}: {message.content}"
        for message in messages
    )

    prompt = f"""
        You are a question-rewriting assistant.

        Your task is to convert the user's latest question into
        a standalone question using the conversation history.

        Conversation History:
        {history}

        Latest Question:
        {question}

        Instructions:
        - Resolve references using conversation history.
        - Preserve the user's original intent.
        - Do not answer the question.
        - Do not invent missing information.
        - If the question is already standalone, return it unchanged.
        - Return only the rewritten question.
    """

    response = llm.invoke(prompt)

    return {
        "interpreted_question": response.content.strip()
    }

def analyze_question_node(state: NLState):
    question = state["interpreted_question"]

    result = analyze_question(question)

    return {
        "is_ambiguous": result["is_ambiguous"],
        "clarification_question": result["clarification_question"]
    }

def ask_clarification(state: NLState):
    answer = interrupt({
        "question": state["clarification_question"]
    })

    return {
        "clarification_answer": answer
    }

def receive_clarification(state: NLState):
    return {
        "messages": [
            AIMessage(content=state["clarification_question"]),
            HumanMessage(content=state["clarification_answer"])
        ],
        "clarification_answer": ""
    }

def generate_sql_query(state: NLState):
    question = state['interpreted_question']
    schema = state['schema']
    retry_count = state["retry_count"]
    previous_error = state["error"]

    prompt = f"""
        You are an expert SQL query writer.

        Generate a read-only SQLite query to answer the user's question.

        Generate a fresh SQL query for the interpreted question.

        Treat every interpreted question as an independent request.
        Do not reuse or modify a previous SQL query.
        Use the database schema and business rules to construct the query.
        For ranking questions, calculate the ranking across all relevant entities
        before applying the requested rank.

        Question: {question}

        Database Schema:
        {schema}

        Previous SQL validation error:
        {previous_error}

        If there was a previous error, correct the SQL query accordingly.

        Return only the SQL query. Do not include markdown formatting
        or explanations.

        Business Rules: {BUSINESS_RULES}
    """

    response = llm.invoke(prompt)

    return {
        "sql_query": response.content.strip(),
        "retry_count": retry_count + (1 if previous_error else 0),
        "error": ""
    }

def validate_sql(state: NLState):
    ALLOWED_TABLES = {
        "customers",
        "orders",
        "products",
        "order_items"
    }

    sql_query = state["sql_query"]

    try:
        parsed = sqlglot.parse(sql_query, read="sqlite")

        if len(parsed) != 1 or parsed[0] is None:
            return {
                "error": "Exactly one SQL statement is required"
            }

        if parsed[0].key != "select":
            return {
                "error": "Only SELECT queries are allowed"
            }

        for table in parsed[0].find_all(exp.Table):
            if table.db or table.catalog:
                return {
                    "error": "Qualified table access is not allowed"
                }

        ctes = {
            cte.alias_or_name.lower()
            for cte in parsed[0].find_all(exp.CTE)
        }

        tables = {
            table.name.lower()
            for table in parsed[0].find_all(exp.Table)
            if table.name.lower() not in ctes
        }

        if not tables.issubset(ALLOWED_TABLES):
            return {
                "error": "Table access denied"
            }

        return {
            "error": ""
        }
    
    except ParseError:
        return {
            "error": "Invalid SQL syntax"
        }

def execute_sql(state: NLState):
    sql_query = state["sql_query"]

    conn = sqlite3.connect(
        "file:database/shop.db?mode=ro",
        uri=True
    )

    TIMEOUT_SECONDS = 5
    start_time = time.monotonic()

    def progress_handler():
        elapsed = time.monotonic() - start_time
        return 1 if elapsed > TIMEOUT_SECONDS else 0

    conn.set_progress_handler(progress_handler, 1000)


    MAX_ROWS = 100

    try:
        cursor = conn.cursor()

        # Execute the SQL query here
        cursor.execute(sql_query)

        if cursor.description is None:
            return {
                "error": "Query returned no result columns"
            }

        columns = [description[0] for description in cursor.description]

        # Fetch results here
        results = cursor.fetchmany(MAX_ROWS)

        formatted_results = [
            dict(zip(columns, row))
            for row in results
        ]

        # Return results here
        return {
            "query_result": formatted_results,
            "error": ""
        }

    except sqlite3.OperationalError as e:
        if "interrupted" in str(e).lower():
            return {
                "error": "Query execution timed out"
            }
        
        return {
            "error": str(e)
        }

    except sqlite3.Error as e:
        return {
            "error": str(e)
        }

    finally:
        conn.close()

def generate_response(state: NLState):
    if state["error"]:
        return {
            "response": f"Could not generate a valid SQL query: {state['error']}"
        }
    
    question = state["interpreted_question"]
    query_result = state["query_result"]

    prompt = f"""
        You are a data analyst.

        Answer the user's question using ONLY the provided query results.

        User question: {question}

        Query results: {query_result}

        Instructions:
        - Give a clear, concise answer.
        - Include relevant numbers and names.
        - Do not invent information.
        - If the results are empty, clearly say that no matching records were found.
        - If the results do not sufficiently answer the question, acknowledge that.
        - The SQL query may use LIMIT and OFFSET to return a specific
        ranked result. A single returned row does not mean only one
        entity exists in the database.
        - Treat the returned rows as the final result of the SQL query.
        - Do not infer the total number of entities from the number
        of returned rows.
    """

    response = structured_llm.invoke(prompt)

    return {
        "response": response.answer,
        "messages": [
            AIMessage(content=response.answer)
        ]
    }

# HELPER

def analyze_question(question):    
    
    prompt = f"""
        You are an ambiguity detection component in a Natural Language to SQL system.

        Determine whether the user's question lacks information ESSENTIAL
        to construct a meaningful SQL query.

        Question: {question}

        Rules:

        1. Do not ask for optional filters that the user did not request.
        2. Do not assume a time period, location, category, or segment is required.
        3. Questions asking for total counts of clearly identified entities
        are always unambiguous.
        4. Questions asking for sums, averages, minimums, or maximums of
        clearly identified metrics are unambiguous.
        5. Ranking questions are ambiguous only when the ranking criterion
        cannot be inferred from the question or conversation.
        6. Use the database schema to determine whether the requested
        entity and metric are identifiable.
        7. Consider previous clarifications when available.
        8. Ask only for information essential to interpreting the request.
        9. If a reasonable SQL query can be constructed, classify the
        question as unambiguous.

        Examples:

        Question: How many total customers?
        is_ambiguous: false

        Question: How many orders do we have?
        is_ambiguous: false

        Question: What is the total revenue?
        is_ambiguous: false

        Question: Which product is best?
        is_ambiguous: true
        clarification_question: Which criterion should determine the best product?

        Question: What is the second-best product based on sales?
        is_ambiguous: false

        Return the structured output only.
    """


    response = structured_llm_ambigious.invoke(prompt)

    return {
        "is_ambiguous": response.is_ambiguous,
        "clarification_question": response.clarification_question
    }