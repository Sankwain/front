"""Pilot on five entries, rebuild on the whole corpus, then run four cases."""
import os

from ask import compare, search
from build_index import build, config, connect, load_index, read, write


def main():
    client = connect()
    cases = read("questions.json")
    corpus = read("corpus.json")
    pilot = build(client, [r for r in corpus if r["id"] in {"F08","F09","F10","F11","F21"}])
    hits = search(client, pilot, cases[0]["question"])
    results = dict(embedding=config(), generator=os.environ["LLM_MODEL"],
                   pilot=[dict(id=r["id"], score=s) for s, r in hits], cases=[])
    print(results)
    write("index.json", build(client, corpus))
    write("index_meta.json", config())
    records = load_index()
    for case in cases:
        results["cases"].append(compare(client, records, case["question"]))
        write("new-run.json", results)


if __name__ == "__main__":
    main()
