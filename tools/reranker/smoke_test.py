"""Smoke test: score 5 synthetic passages for 2 questions with qwen3-reranker-0.6b in Ollama (stdlib only)."""
import json
import math
import time
import urllib.request

MODEL = "qwen3-reranker-0.6b"
PREFIX = ('<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct '
          'provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n')
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
INSTRUCT = "Given a career question, judge whether the passage helps answer it"

def score(query, doc):
    prompt = f"{PREFIX}<Instruct>: {INSTRUCT}\n<Query>: {query}\n<Document>: {doc}{SUFFIX}"
    body = {"model": MODEL, "prompt": prompt, "raw": True, "stream": False,
            "logprobs": True, "top_logprobs": 20, "options": {"num_predict": 1, "temperature": 0}}
    req = urllib.request.Request("http://localhost:11434/api/generate", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    top = json.load(urllib.request.urlopen(req))["logprobs"][0]["top_logprobs"]
    p = {t["token"]: math.exp(t["logprob"]) for t in top}  # exact tokens, as in the official recipe
    yes, no = p.get("yes", 0.0), p.get("no", 0.0)
    return yes / (yes + no) if yes + no else 0.0

docs = {  # synthetic snippets, written for this demo
    "QA methods":   "Quality assurance methodologies: processes used for measuring, controlling and ensuring the quality of software products.",
    "sw developer": "Software developers implement or program software systems using programming languages, tools and platforms.",
    "net engineer": "ICT network engineers implement, maintain and support communication networks such as LAN and WAN.",
    "video operator": "Video operators control the projected images of a performance and operate the video system.",
    "rice farming": "Boro rice is planted in Bangladesh during the dry season and needs irrigation.",
}
for q in ["How do I become a software tester?", "What does a network engineer do day to day?"]:
    print(f"\nQ: {q}")
    t = time.time()
    ranked = sorted(((score(q, d), name) for name, d in docs.items()), reverse=True)
    for s, name in ranked:
        print(f"  {s:.3f}  {name}")
    print(f"  ({(time.time()-t)/len(docs)*1000:.0f} ms per passage)")
