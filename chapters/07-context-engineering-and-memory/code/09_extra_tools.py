"""Eight questions that need no tool. What happens if there are tools anyway?"""

import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
QUESTIONS = ["What does VAT stand for?", "Is an invoice the same as a receipt?",
             "How do you say invoice in French?", "Thanks, that was helpful!",
             "Write a friendly greeting for a client.", "What is a credit note?",
             "Which is longer, 14 days or two weeks?", "What does net 30 mean?"]
NAMES = ["send_invoice", "delete_invoice", "send_reminder", "add_client", "add_payment",
         "convert_currency", "check_policy", "search_documents", "book_flight",
         "create_report"]


def tool(name):
    return {"type": "function", "function": {
        "name": name, "description": name.replace("_", " ").capitalize() + ".",
        "parameters": {"type": "object", "required": ["text"],
                       "properties": {"text": {"type": "string"}}}}}


def calls(question, names):
    """The tools that the model wants to use for this question."""
    options = {"tools": [tool(n) for n in names]} if names else {}
    message = litellm.completion(
        model=MODEL, temperature=0, max_tokens=150, timeout=120,
        messages=[{"role": "user", "content": question}], **options).choices[0].message
    return [c.function.name for c in message.tool_calls or []]


if __name__ == "__main__":
    print("tools   questions with a call   which")
    for count in (0, 1, 3, 10):
        wanted = [calls(q, NAMES[:count]) for q in QUESTIONS]
        used = sorted({name for names in wanted for name in names})
        print(f"{count:5} {sum(map(bool, wanted)):13} of 8   {', '.join(used)}",
              flush=True)
