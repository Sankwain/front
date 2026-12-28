"""Offline checks. No model server or API key is required."""
import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import PurePosixPath
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ask import compare, rank
from build_index import embed, load_index, read, validate


@patch.dict(os.environ, {"EMBEDDING_MODEL": "test", "LLM_MODEL": "test"})
class PipelineTests(unittest.TestCase):
    def test_response_order(self):
        api = Mock()
        api.embeddings.create.return_value.data = [
            SimpleNamespace(index=1, embedding=[0, 1]),
            SimpleNamespace(index=0, embedding=[1, 0]),
        ]
        self.assertEqual(embed(api, ["F07", "F12"]), [[1, 0], [0, 1]])

    def test_bad_indices(self):
        api = Mock()
        for ids in ([0], [1, 1], [-1, 0], [0, 2]):
            api.embeddings.create.return_value.data = [
                SimpleNamespace(index=i, embedding=[1]) for i in ids]
            with self.assertRaises(ValueError):
                embed(api, ["a", "b"])

    def test_bad_vectors(self):
        for batch in ([], [[]], [[0]], [[1], [1, 2]], [[float("nan")]], [[float("inf")]]):
            with self.assertRaises(ValueError):
                validate(batch)

    def test_cosine_before_rounding(self):
        rows = [{"id": "A", "embedding": [1000, 9]}, {"id": "B", "embedding": [1, 0]}]
        hits = rank(rows, [1, 0])
        self.assertEqual(hits[0][1]["id"], "B")
        self.assertEqual(round(hits[1][0], 3), 1)

    def test_independent_calls(self):
        api = Mock()
        api.embeddings.create.return_value.data = [SimpleNamespace(index=0, embedding=[1, 0])]
        api.responses.create.return_value.output_text = "model output"
        rows = [dict(id=f"F{i}", text=f"data{i}", source="manual", embedding=[1, i])
                for i in range(4)]
        with redirect_stdout(io.StringIO()):
            compare(api, rows, "Question?")
        a, b = [call.kwargs.copy() for call in api.responses.create.call_args_list]
        context = a.pop("input")
        for i in range(3):
            self.assertIn(f"[F{i}]\ndata{i}", context)
        self.assertNotIn("[F3]", context)
        self.assertIn("Question?", context)
        self.assertEqual(b.pop("input"), "Question?")
        self.assertNotIn("previous_response_id", b)
        self.assertEqual(a, b)

    def test_reference_answers(self):
        path = PurePosixPath("my/library.tar.gz")
        self.assertEqual(path.suffix, ".gz")
        self.assertEqual(path.suffixes, [".tar", ".gz"])
        self.assertEqual(os.path.splitext(str(path)), ("my/library.tar", ".gz"))
        self.assertFalse(any("splitext" in row["text"] for row in read("corpus.json")))

    def test_corpus(self):
        rows = read("corpus.json")
        self.assertTrue(50 <= len(rows) <= 100)
        self.assertEqual(len(rows), len({row["id"] for row in rows}))
        for row in rows:
            self.assertTrue(row["text"].strip())
            self.assertIn("pathlib.html#pathlib.", row["source"])
            self.assertLess(len(row["text"].encode()), 2000)

    def test_index(self):
        with patch("build_index.config", return_value=read("index_meta.json")):
            rows = load_index()
        self.assertEqual(len(rows), len(read("corpus.json")))


if __name__ == "__main__":
    unittest.main()
