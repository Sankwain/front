"""Optional length audit using the two models' reference tokenizers."""
from transformers import AutoTokenizer

from ask import INSTRUCTIONS, prompt
from build_index import read


def main():
    encoder = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    decoder = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
    docs = {r["id"]: r for r in read("corpus.json")}
    for model in (encoder, decoder):
        sizes = {k: len(model.encode(r["text"])) for k, r in docs.items()}
        longest = max(sizes, key=sizes.get)
        print(model.name_or_path, longest, sizes[longest])
        assert sizes[longest] <= (512 if model is encoder else 2000)
    for i, case in enumerate(read("results.json")["cases"], 1):
        hits = [(h["score"], docs[h["id"]]) for h in case["top3"]]
        for message in (prompt(case["question"], hits), case["question"]):
            chat = [{"role": "system", "content": INSTRUCTIONS},
                    {"role": "user", "content": message}]
            tokens = decoder.apply_chat_template(chat, tokenize=True, add_generation_prompt=True)
            print(f"Q{i}: {len(tokens)} + 256 = {len(tokens)+256}")
            assert len(tokens) + 256 <= 4000


if __name__ == "__main__":
    main()
