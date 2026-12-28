"""Build a reusable index from corpus.json using an OpenAI-compatible API."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def write(name, data):
    dest = ROOT / name
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=None,
                               separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(dest)


def connect():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env")
    required = ("LLM_API_KEY", "LLM_BASE_URL", "EMBEDDING_MODEL", "LLM_MODEL")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise SystemExit("Заполните .env по образцу .env.example: " + ", ".join(missing))
    return OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.environ["LLM_BASE_URL"],
                  timeout=180)


def config():
    return dict(model=os.environ["EMBEDDING_MODEL"],
                document_prefix=os.getenv("DOCUMENT_PREFIX", ""),
                query_prefix=os.getenv("QUERY_PREFIX", ""))


def validate(vectors):
    if not vectors or any(not isinstance(v, list) or not v for v in vectors):
        raise ValueError("Получены не все векторы")
    size = len(vectors[0])
    for v in vectors:
        if len(v) != size or not all(isinstance(x, (float, int)) for x in v):
            raise ValueError("Разные размерности или нечисловые координаты")
        norm = math.hypot(*v)
        if not math.isfinite(norm) or not norm:
            raise ValueError("Вектор нулевой или содержит некорректные значения")
    return size


def embed(client, texts):
    data = client.embeddings.create(model=config()["model"], input=texts,
                                    encoding_format="float").data
    vectors = [None] * len(texts)
    for item in data:
        if not 0 <= item.index < len(texts) or vectors[item.index] is not None:
            raise ValueError("Некорректный index в ответе API")
        vectors[item.index] = item.embedding
    validate(vectors)
    return vectors


def build(client, corpus):
    if len(corpus) < 3 or len({r["id"] for r in corpus}) != len(corpus):
        raise ValueError("Нужны хотя бы три фрагмента с уникальными id")
    for r in corpus:
        if any(not r[key].strip() for key in ("id", "text", "source")):
            raise ValueError("Пустое поле фрагмента")
    prefix = config()["document_prefix"]
    vectors = embed(client, [prefix + corpus[0]["text"]])
    print("Число координат:", len(vectors[0]))
    for start in range(1, len(corpus), 8):
        vectors.extend(embed(client, [prefix + r["text"] for r in corpus[start:start+8]]))
    validate(vectors)
    return [dict(r, embedding=v) for r, v in zip(corpus, vectors, strict=True)]


def load_index():
    records = read("index.json")
    if read("index_meta.json") != config():
        raise ValueError("Изменились модель или префиксы. Запустите build_index.py")
    original = [{k: v for k, v in r.items() if k != "embedding"} for r in records]
    if original != read("corpus.json"):
        raise ValueError("Корпус изменён. Запустите build_index.py")
    validate([r["embedding"] for r in records])
    return records


def main():
    client = connect()
    records = build(client, read("corpus.json"))
    write("index.json", records)
    write("index_meta.json", config())
    print("Проверено записей:", len(load_index()))


if __name__ == "__main__":
    main()
