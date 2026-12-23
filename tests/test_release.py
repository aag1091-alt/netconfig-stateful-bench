"""Release identity checks. Parquet parity requires optional PyArrow."""
import hashlib
import json
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_bench import HERE, TASKS, load_jsonl

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None


class TestRelease(unittest.TestCase):
    def test_manifest(self):
        manifest = json.loads((HERE / "cases/MANIFEST.json").read_bytes())
        ids = set()
        prompts = set()
        counts = {"yang_schema": 300, "conflict_order": 148,
                  "requirements_reconciliation": 96, "composition": 104}
        for task, (path, _) in TASKS.items():
            data = load_jsonl(HERE / path)
            meta = manifest["files"][path.removeprefix("cases/")]
            self.assertEqual(len(data), counts[task])
            self.assertEqual(len(data), meta["records"])
            for name, digest in [(path, meta["sha256"]),
                                 (meta["parquet"], meta["parquet_sha256"])]:
                self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), digest)
            ids.update(r["id"] for r in data)
            prompts.update(r["prompt"] for r in data)
        self.assertEqual(len(ids), 648)
        self.assertEqual(len(prompts), 648)

    @unittest.skipIf(pq is None, "install PyArrow to check Hugging Face parity")
    def test_parquet_parity(self):
        for task, (path, _) in TASKS.items():
            table = pq.read_table(HERE / "data" / (task + ".parquet"))
            for item, row in zip(load_jsonl(HERE / path), table.to_pylist(), strict=True):
                self.assertEqual(item, json.loads(row["record_json"]))
                self.assertEqual(item["id"], row["id"])
                self.assertEqual(row["version"], "0.3.0")
                self.assertEqual(item["group"],row["group"])
                self.assertEqual(task,row["track"])
                self.assertEqual(item["prompt"], row["prompt"])
                if "gold" in item:
                    self.assertEqual(item["gold"], json.loads(row["reference"]))
                else:
                    self.assertEqual(item["completion"], row["reference"])
