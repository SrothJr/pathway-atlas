# Building the reranker for Ollama (one-off)

Result: Ollama model `qwen3-reranker-0.6b`, made from the official
[Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) (Apache 2.0, revision `e61197e`).
The weights are never committed; this folder holds only our scripts.

## Why we build it ourselves
- Ollama (0.40.13) has no rerank endpoint, and `ollama create` from safetensors needs MLX (not on Windows).
- Qwen3-Reranker is a normal LLM that answers "yes"/"no"; score = P(yes) / (P(yes) + P(no)), read from
  Ollama's logprobs. That works through the normal generate endpoint.
- Published GGUF builds failed in Ollama (tested 2026-12-09): ggml-org's build has a classifier head (Ollama returns
  zero vectors); sam860 and dengcao builds have no `output.weight` (tied embeddings), so every token gets the same
  probability. Ollama's own `qwen3:0.6b` ships an explicit `output.weight`, so we do the same.

## Steps (run in WSL; everything outside the repo lives in ~/models)
```bash
# 1. Official weights, pinned revision
D=~/models/qwen3-reranker-0.6b; mkdir -p $D
R=https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/resolve/e61197ed45024b0ed8a2d74b80b4d909f1255473
for f in config.json generation_config.json tokenizer.json tokenizer_config.json vocab.json merges.txt model.safetensors; do
  curl -sSfL -o "$D/$f" "$R/$f"; done

# 2. Throwaway build env (llama.cpp converter needs torch + transformers)
mkdir -p ~/models/tools/src && git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/models/tools/src/llama.cpp
cd ~/models/tools && uv venv --python 3.12 venv
VIRTUAL_ENV=~/models/tools/venv uv pip install torch==2.11.0 transformers==4.57.6 "numpy~=2.2.6" "sentencepiece<0.3" \
  safetensors ./src/llama.cpp/gguf-py

# 3. Make the tied output layer explicit, then convert (folder name must NOT contain "reranker",
#    otherwise the converter builds a classifier head that Ollama cannot run)
cd ~/models
./tools/venv/bin/python -I ~/projects/pathway-atlas/tools/reranker/untie.py qwen3-reranker-0.6b qwen3-yesno-0.6b-untied
./tools/venv/bin/python tools/src/llama.cpp/convert_hf_to_gguf.py qwen3-yesno-0.6b-untied \
  --outtype q8_0 --outfile qwen3-yesno-0.6b-q8_0.gguf

# 4. Import into Ollama on the Windows host via the HTTP API (upload blob, then create)
F=~/models/qwen3-yesno-0.6b-q8_0.gguf; H=$(sha256sum $F | cut -d' ' -f1)
curl -X POST -T $F "localhost:11434/api/blobs/sha256:$H"
jq -n --arg h "sha256:$H" '{model:"qwen3-reranker-0.6b", files:{"model.gguf":$h}, stream:false}' \
  | curl -s localhost:11434/api/create -d @-

# 5. Check
python3 -I ~/projects/pathway-atlas/tools/reranker/smoke_test.py
```
Our build (2026-12-09): GGUF sha256 `259ae86f725e3acd41c20be2668b8f1a4321058d43df06062018cd194ea37657`, 804 MB.
Expected smoke test: "net engineer" ranked first for the network question (~0.94), ~15-25 ms per passage.

## Scoring gotcha
Read the exact tokens `yes` and `no` from `top_logprobs`. Lowercasing merges `Yes`/`yes` and can overwrite the
right value (this bug turned a 0.94 into 0.09 in our first run).

## Undo
`ollama rm qwen3-reranker-0.6b`; `rm -rf ~/models/qwen3-reranker-0.6b ~/models/qwen3-yesno-0.6b-untied
~/models/qwen3-yesno-0.6b-q8_0.gguf ~/models/tools` (the build env alone is ~4.9 GB and can go once the model works).
