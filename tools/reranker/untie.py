"""Make Qwen3-Reranker's shared (tied) output layer explicit so Ollama can use it.

The math is unchanged: lm_head.weight is an exact copy of the embedding table, which is what "tied" means.
Dropping _name_or_path keeps llama.cpp's converter in plain-LM mode (its reranker mode builds a classifier
head that Ollama cannot run).
"""
import json
import shutil
import sys
from pathlib import Path

from safetensors.torch import load_file, save_file

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)
for f in ["generation_config.json", "tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt"]:
    shutil.copy(src / f, dst / f)

cfg = json.loads((src / "config.json").read_text())
print("name_or_path was:", cfg.get("_name_or_path"))
cfg["tie_word_embeddings"] = False
cfg.pop("_name_or_path", None)
(dst / "config.json").write_text(json.dumps(cfg, indent=2))

w = load_file(src / "model.safetensors")
assert "lm_head.weight" not in w
w["lm_head.weight"] = w["model.embed_tokens.weight"].clone()
save_file(w, dst / "model.safetensors", metadata={"format": "pt"})
print("tensors:", len(w), "lm_head:", tuple(w["lm_head.weight"].shape), w["lm_head.weight"].dtype)
