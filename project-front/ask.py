"""Search by cosine similarity, then compare two independent Responses API calls."""
import math
import os

from build_index import config, connect, embed, load_index, validate

INSTRUCTIONS = (
    "Answer the Python question briefly in English. If there are excerpts, "
    "use only evidence about the exact function or property requested. "
    "Cite its ID in brackets. If that information is missing, say what is missing. "
    "If given just a question, use your own knowledge without citations."
)


def rank(records, query):
    validate([query] + [r["embedding"] for r in records])
    qnorm = math.hypot(*query)
    scores = []
    for row in records:
        vec = row["embedding"]
        dot = math.fsum(a * b for a, b in zip(query, vec, strict=True))
        scores.append((dot / (qnorm * math.hypot(*vec)), row))
    return sorted(scores, key=lambda pair: pair[0], reverse=True)


def search(client, records, question):
    vector = embed(client, [config()["query_prefix"] + question])[0]
    return rank(records, vector)[:3]


def prompt(question, hits):
    excerpts = "\n\n".join(f'[{r["id"]}]\n{r["text"]}' for _, r in hits)
    return f"Excerpts:\n{excerpts}\n\nQuestion: {question}"


def answer(client, message):
    response = client.responses.create(
        model=os.environ["LLM_MODEL"], instructions=INSTRUCTIONS, input=message,
        temperature=0, max_output_tokens=256,
    )
    if getattr(response, "status", None) == "incomplete" or not response.output_text.strip():
        raise ValueError("Модель не завершила ответ")
    return response.output_text


def compare(client, records, question):
    hits = search(client, records, question)
    for score, r in hits:
        print(f'\n{r["id"]} · {score:.3f} · {r["source"]}\n{r["text"]}')
    message = prompt(question, hits)
    print("\nИнструкция:", INSTRUCTIONS, "\nЗапрос с RAG:\n", message)
    grounded = answer(client, message)
    print("\nС RAG:\n", grounded, "\nЗапрос без RAG:\n", question)
    baseline = answer(client, question)
    print("\nБез RAG:\n", baseline)
    return dict(question=question, top3=[dict(id=r["id"], score=s) for s, r in hits],
                rag=grounded, baseline=baseline)


def main():
    client = connect()
    records = load_index()
    while question := input("Вопрос (Enter для выхода): ").strip():
        compare(client, records, question)


if __name__ == "__main__":
    main()
