"""Review the recorded experiment offline without sending requests."""
from build_index import read


def main():
    run = read("results.json")
    docs = {r["id"]: r for r in read("corpus.json")}
    print("Сохранённый эксперимент •", run["embedding"]["model"], "→", run["generator"])
    hits = total = 0
    for case, result in zip(read("questions.json"), run["cases"], strict=True):
        if result["question"] != case["question"]:
            raise ValueError("Контрольные вопросы изменились")
        print(f'\n{case["type"].upper()}\n{case["question"]}\nОжидание: {case["expected"]}')
        for item in result["top3"]:
            record = docs[item["id"]]
            print(f'  {record["id"]}  {item["score"]:.3f}  {record["text"].splitlines()[0]}')
        if case["target"]:
            total += 1
            hits += any(item["id"] == case["target"] for item in result["top3"])
        print("С RAG:", result["rag"])
        print("Без RAG:", result["baseline"])
    print(f"\nНужный фрагмент в первой тройке: {hits} из {total}.")


if __name__ == "__main__":
    main()
