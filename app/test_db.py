
from langchain_core.messages import HumanMessage
from .graph import graph


def main():

    config = {
        "configurable": {
            "thread_id": "querymind-test-004"
        }
    }

    print("QueryMind is ready. Type 'exit' to quit.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() == "exit":
            print("Conversation ended.")
            break

        if not question:
            continue

        try:
            result = graph.invoke(
                {
                    "question": question,
                    "messages": [
                        HumanMessage(content=question)
                    ]
                },
                config=config
            )

            # Find the latest assistant response
            for message in reversed(result["messages"]):
                if message.type == "ai" and not message.tool_calls:
                    print(f"\nQueryMind: {message.content}")
                    break

        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()
