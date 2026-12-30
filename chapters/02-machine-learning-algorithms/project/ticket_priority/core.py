"""Two ways to give a customer's message a priority."""

import os

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
# A small window: 4,000 characters and the prompt fit, and it saves memory (chapter 1).
LOCAL = {"num_ctx": 2048} if MODEL.startswith("ollama") else {}
PRIORITIES = {
    "high": "money may be leaving the account against the customer's will, a card or "
            "phone is lost or stolen, or a transfer has to be stopped",
    "normal": "something failed, is late, or cost more than the customer expected",
    "low": "a question, and nothing went wrong",
}
PROMPT = "\n".join([
    "Give this message from a bank customer a priority.",
    *(f"{name}: {meaning}" for name, meaning in PRIORITIES.items()),
    "Reply with one word: high, normal or low.",
])


def train(texts, priorities):
    """Counts words and word pairs, weighs rare ones up, and fits a line on them."""
    words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    line = LogisticRegression(alpha=0.1, max_iter=1000)
    return make_pipeline(words, line).fit(texts, priorities)


def ask_classifier(model, text):
    """Returns the priority and how sure the model is of it."""
    chances = model.predict_proba([text])[0]
    return str(model.classes_[chances.argmax()]), float(chances.max())


def ask_llm(text):
    """Returns the priority, or None if the reply isn't one, and the tokens used."""
    r = litellm.completion(
        model=MODEL, temperature=0, max_tokens=5, timeout=120, **LOCAL,
        messages=[{"role": "system", "content": PROMPT},
                  {"role": "user", "content": text[:4000]}],
    )
    word = (r.choices[0].message.content or "").strip().strip(".").lower()
    return word if word in PRIORITIES else None, r.usage
