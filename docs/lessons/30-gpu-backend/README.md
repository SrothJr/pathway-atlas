# Lesson 30: Which GPU code path ran the model? (2026-12-11)

Goal: explain why agent dev moved 15 -> 11 and test 8 -> 10 overnight with unchanged code.

---

## 1. Terms

- **Backend**: the GPU code path a model runs on. Ollama ships several: CUDA (NVIDIA's own), Vulkan (vendor
  neutral), CPU. Same model file, same answers in principle, but different arithmetic order -> tiny numeric
  differences -> at temperature 0 a different token can win, and the answer goes another way.
- **Silent fallback**: if a backend fails its startup check, Ollama uses the next one and only logs it.

## 2. What happened

1. 2026-12-10 22:19: the chat model crashed on every load (llama-server 0xc0000005) under CUDA.
2. Owner restarted Ollama (not Windows). At startup CUDA GPU discovery failed ("failure during llama-server GPU
   discovery" in server.log), so Ollama fell back to **Vulkan** on the same RTX 5090. Loads worked again.
3. Every eval since then ran on Vulkan: dev 11-12, test 10, mean time per case ~8 s instead of ~5 s.

## 3. A hypothesis that was tested and rejected

Vulkan loads also used batch 1024 instead of 512. Pinning `num_batch: 512` + `num_ctx: 32768` in our requests
(applied, visible in server.log) left dev at 11 and test at 10. Reverted (simpler version kept).

## 4. How to check the backend

Windows: `%LOCALAPPDATA%\Ollama\server.log` (from WSL: /mnt/c/Users/<user>/AppData/Local/Ollama/server.log):

```bash
grep -o "load_backend: loaded [A-Za-z]* backend" /mnt/c/Users/$USER/AppData/Local/Ollama/server.log | sort | uniq -c
```

Baselines are only comparable on the same backend. Ours were measured on **CUDA**.

## 5. Fix

Restart Windows (clears the GPU driver state), then check that the log says CUDA again before any eval.

## 6. Check questions

1. Why can the same model file on the same GPU give different answers at temperature 0?
2. Why did "the crash went away" hide a problem instead of solving it?
3. Before trusting an eval number, which three things do you now check? (code, model digest/Ollama version, backend)
