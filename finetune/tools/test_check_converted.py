"""CPU-only regression tests for the converted checkpoint spot check."""

import tempfile
import unittest
from pathlib import Path

import torch
from check_converted import spot_check_shards
from safetensors.torch import save_file


class ShardIndexTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = {
            "model.norm.weight": "a.safetensors",
            "lm_head.weight": "b.safetensors",
        }
        for key, filename in self.index.items():
            save_file({key: torch.ones(1)}, str(self.root / filename))

    def test_matching_keys(self):
        self.assertEqual(spot_check_shards(self.root, self.index, {}, 2), [])

    def test_swapped_index_with_equal_key_counts(self):
        swapped = {
            "model.norm.weight": "b.safetensors",
            "lm_head.weight": "a.safetensors",
        }
        errors = spot_check_shards(self.root, swapped, {}, 2)
        self.assertTrue(
            any("a.safetensors" in e and "lm_head.weight" in e for e in errors)
        )
        self.assertTrue(
            any("b.safetensors" in e and "model.norm.weight" in e for e in errors)
        )

    def test_missing_indexed_key(self):
        self.index["missing.weight"] = "a.safetensors"
        errors = spot_check_shards(self.root, self.index, {}, 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("missing.weight", errors[0])
        self.assertIn("a.safetensors", errors[0])

    def test_index_mismatch_does_not_mask_invalid_tensors(self):
        key = "model.layers.1.mlp.experts.down_proj"
        self.index[key] = "b.safetensors"
        save_file(
            {key: torch.full((1,), float("nan"))}, str(self.root / "b.safetensors")
        )
        errors = spot_check_shards(self.root, self.index, {}, 1)
        self.assertTrue(any("lm_head.weight" in e for e in errors))
        self.assertTrue(any("shape" in e for e in errors))
        self.assertTrue(any("NaN" in e for e in errors))

    def test_unindexed_key_only_matters_in_a_sampled_shard(self):
        save_file(
            {"lm_head.weight": torch.ones(1), "extra.weight": torch.ones(1)},
            str(self.root / "b.safetensors"),
        )
        self.assertEqual(spot_check_shards(self.root, self.index, {}, 1), [])
        errors = spot_check_shards(self.root, self.index, {}, 2)
        self.assertEqual(len(errors), 1)
        self.assertIn("extra.weight", errors[0])
        self.assertIn("b.safetensors", errors[0])


if __name__ == "__main__":
    unittest.main()
