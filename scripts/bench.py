"""Measure the response times of the inference server.

Records the hardware, the engine version and the model, then times:
- a short question: time to first token and generation speed;
- a long prompt (about 2,000 tokens): time to first token, which is mostly
  the time needed to read the prompt.

Standard library only: runs on the host with any Python 3.10+.

    python3 scripts/bench.py            # reads the URL and key from .env
    python3 scripts/bench.py --runs 5
"""

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import time
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SHORT_PROMPT = "Décris en quelques phrases le rôle d'un serveur dans un café."

# Repeated to build the long prompt. Each run starts with a unique line, so
# that the server cannot reuse a cached prefix from the previous run.
LONG_PARAGRAPH = (
    "Le café ouvre à sept heures. L'équipe du matin prépare la machine à "
    "expresso, vérifie les stocks de lait et de viennoiseries, puis installe "
    "la terrasse si le temps le permet. Les ventes sont enregistrées en "
    "caisse, avec l'article, la quantité, le moyen de paiement et le lieu de "
    "consommation, sur place ou à emporter. "
)
LONG_REPEAT = 25
LONG_QUESTION = "Résume ce texte en une phrase."


def read_env(path):
    """Return the KEY=value pairs of an .env file (comments ignored)."""
    values = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def request(url, api_key, path, body=None):
    headers = {"Authorization": f"Bearer {api_key}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    return urllib.request.urlopen(
        urllib.request.Request(url + path, data, headers), timeout=1800
    )


def hardware():
    info = {"os": platform.platform(), "cpu": platform.processor(), "cores": os.cpu_count()}
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                info["cpu"] = line.split(":", 1)[1].strip()
                break
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        kib = int(meminfo.read_text().split()[1])
        info["ram_gib"] = round(kib / 1024**2, 1)
    if shutil.which("nvidia-smi"):
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True,
        ).stdout.strip()
        info["gpus"] = [line.strip() for line in out.splitlines() if line.strip()]
    else:
        info["gpus"] = []
    return info


def stream(url, api_key, model, prompt, max_tokens):
    """Send one chat request and time it from the streamed answer."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        # Same number of generated tokens on every run.
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    start = time.perf_counter()
    first = None
    usage = None
    with request(url, api_key, "/v1/chat/completions", body) as response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                delta = choice.get("delta", {})
                if first is None and (delta.get("content") or delta.get("reasoning_content")):
                    first = time.perf_counter()
    end = time.perf_counter()
    tokens = usage["completion_tokens"]
    return {
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": tokens,
        "ttft_s": first - start,
        "total_s": end - start,
        # The first token is excluded: it is counted in the time to first token.
        "generation_tok_s": (tokens - 1) / (end - first) if end > first else None,
    }


def summary(runs, key):
    values = [run[key] for run in runs if run[key] is not None]
    return statistics.median(values) if values else None


def main():
    env = read_env(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=f"http://localhost:{env.get('VLLM_PORT', '8000')}")
    parser.add_argument("--api-key", default=os.environ.get("VLLM_API_KEY", env.get("VLLM_API_KEY", "")))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--max-tokens", type=int, default=128)
    args = parser.parse_args()

    with request(args.url, args.api_key, "/v1/models") as response:
        served = json.load(response)["data"][0]
    with request(args.url, args.api_key, "/version") as response:
        version = json.load(response)["version"]
    result = {
        "date": datetime.now().astimezone().isoformat(timespec="seconds"),
        "hardware": hardware(),
        "engine": f"vLLM {version}",
        "model": served.get("root", served["id"]),
        "max_model_len": served.get("max_model_len"),
    }
    hw = result["hardware"]
    print(f"Hardware: {hw['cpu']}, {hw['cores']} cores, {hw.get('ram_gib')} GiB RAM")
    for gpu in hw["gpus"]:
        print(f"GPU:      {gpu}")
    print(f"Engine:   {result['engine']}")
    print(f"Model:    {result['model']} (context {result['max_model_len']} tokens)")

    # The first request after start-up may compile kernels: timed apart.
    warmup = stream(args.url, args.api_key, served["id"], SHORT_PROMPT, 8)
    result["warmup_s"] = warmup["total_s"]
    print(f"\nFirst request (warm-up): {warmup['total_s']:.1f} s")

    tests = {
        "short": (SHORT_PROMPT, "Short question"),
        "long": (LONG_PARAGRAPH * LONG_REPEAT + LONG_QUESTION, "Long text"),
    }
    print(f"\n{'Test':<16}{'Prompt':>11}{'1st token':>11}{'Generation':>15}{'Total':>9}")
    for name, (prompt, label) in tests.items():
        runs = []
        for _ in range(args.runs):
            nonce = f"Requête {uuid.uuid4()}.\n"
            runs.append(stream(args.url, args.api_key, served["id"], nonce + prompt, args.max_tokens))
        result[name] = {"runs": runs, **{k: summary(runs, k) for k in ("ttft_s", "generation_tok_s", "total_s")}}
        r = result[name]
        print(f"{label:<16}{runs[0]['prompt_tokens']:>11}{r['ttft_s']:>10.2f}s"
              f"{r['generation_tok_s']:>9.1f} tok/s{r['total_s']:>8.1f}s")
    print(f"\nMedians of {args.runs} runs, {args.max_tokens} tokens generated per run.")

    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"bench-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"Details: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
