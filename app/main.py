from .graph import graph

def create_initial_state(question: str) -> dict:
    return {
        "question": question,
        "schema": "",
        "sql_query": "",
        "query_result": [],
        "response": "",
        "messages": [],
        "error": "",
        "retry_count": 0,
        "is_ambiguous": False,
        "clarification_question": "",
        "interpreted_question": ""
    }

def run_agent(question, messages):

    clarification_history = []
    original_question = question

    while True:

        context = "\n".join(
            clarification_history
        )

        effective_question = original_question

        if context:
            effective_question += (
                "\nPrevious clarifications:\n" + context
            )

        initial_state = create_initial_state(effective_question)
        initial_state["messages"] = messages

        result = graph.invoke(initial_state)
        print("INTERPRETED QUESTION:", result["interpreted_question"])
        print("GENERATED SQL:", result["sql_query"])

        if not result["is_ambiguous"]:
            messages.append({
                "role": "user",
                "content": effective_question
            })

            messages.extend([
                {"role": "assistant",
                 "content": result["response"]}
            ])

            return result

        clarification_question = result["clarification_question"]
        print(f"\nAgent: {clarification_question}")

        clarification = input("You: ").strip()

        if not clarification:
            return result

        clarification_history.append(
            f"Agent asked: {clarification_question}\n"
            f"User clarified: {clarification}"
        )

if __name__ == "__main__":

    messages = []

    while True:
        question = input("\nAsk your database: ")

        if question.lower() in ["exit", "quit"]:
            break

        result = run_agent(question, messages)

        if not result["is_ambiguous"]:
            print("\nAgent:", result["response"])