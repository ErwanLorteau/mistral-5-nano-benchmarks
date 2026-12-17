"""Client OpenRouter asynchrone : retries, mesure du temps, coût, garde-fou budgétaire."""
import asyncio, json, os, time, random
import httpx

KEY = open(os.path.expanduser("~/.config/openrouter.key")).read().strip()
BASE = "https://openrouter.ai/api/v1"
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
           "X-Title": "local-benchmark"}
BUDGET_CAP_USD = float(os.environ.get("BUDGET_CAP_USD", "18"))

# Profils de modèles : (id OpenRouter, paramètres de raisonnement, max_tokens)
MODELS = {
    "nano-max":   ("mistralai/mistral-5-nano", {"effort": "max"}, 131072),
    "nano-high":  ("mistralai/mistral-5-nano", {"effort": "high"}, 131072),
    "nano-low":   ("mistralai/mistral-5-nano", {"effort": "low"}, 65536),
    "qwen4-35b-xhigh": ("qwen/qwen4-35b-a3b", {"effort": "xhigh"}, 131072),
    "large4-high":  ("mistralai/mistral-large-4-0", {"effort": "high"}, 131072),
    "medium35-high": ("mistralai/mistral-medium-3-5", {"effort": "high"}, 65536),
}


async def key_spend(client):
    r = await client.get(f"{BASE}/key", headers=HEADERS, timeout=30)
    d = r.json()["data"]
    return float(d.get("usage", 0))


class BudgetExceeded(Exception):
    pass


async def chat(client, profile, messages, temperature=None, extra=None, tries=30):
    model, reasoning, max_tokens = MODELS[profile]
    body = {"model": model, "messages": messages, "max_tokens": max_tokens,
            "reasoning": reasoning, "usage": {"include": True}}
    if temperature is not None:
        body["temperature"] = temperature
    if extra:
        body.update(extra)
    last = None
    for attempt in range(tries):
        t0 = time.time()
        try:
            r = await client.post(f"{BASE}/chat/completions", headers=HEADERS,
                                  json=body, timeout=httpx.Timeout(900, connect=30))
            dt = time.time() - t0
            if r.status_code == 402:
                if "in_flight" in r.text and attempt < tries - 1:
                    await asyncio.sleep(10 + random.random() * 20)
                    continue
                raise BudgetExceeded(r.text[:300])
            if r.status_code in (408, 429, 500, 502, 503, 504, 520, 524):
                last = f"HTTP {r.status_code}: {r.text[:200]}"
                await asyncio.sleep(min(60, 2 ** attempt + random.random() * 3))
                continue
            if r.status_code == 400:
                return {"error": f"HTTP 400: {r.text[:300]}"}
            d = r.json()
            if "error" in d:
                last = f"API error: {json.dumps(d['error'])[:300]}"
                await asyncio.sleep(min(60, 2 ** attempt + random.random() * 3))
                continue
            ch = d["choices"][0]
            msg = ch["message"]
            u = d.get("usage", {})
            return {
                "content": msg.get("content") or "",
                "reasoning": msg.get("reasoning") or "",
                "tool_calls": msg.get("tool_calls"),
                "finish_reason": ch.get("finish_reason"),
                "prompt_tokens": u.get("prompt_tokens"),
                "completion_tokens": u.get("completion_tokens"),
                "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                "cost": u.get("cost"),
                "latency_s": round(dt, 2),
                "provider": d.get("provider"),
                "gen_id": d.get("id"),
            }
        except BudgetExceeded:
            raise
        except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError) as e:
            last = f"{type(e).__name__}: {str(e)[:200]}"
            await asyncio.sleep(min(60, 2 ** attempt + random.random() * 3))
    return {"error": last}


async def run_items(profile, bench, items, build_messages, score, concurrency=24,
                    extra=None, temperature=None):
    """items: liste de dicts avec 'uid'. Reprend là où on s'est arrêté (jsonl)."""
    out_dir = f"results/{profile}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/{bench}.jsonl"
    done = set()
    if os.path.exists(path):
        for line in open(path):
            rec = json.loads(line)
            if "error" not in rec:
                done.add(rec["uid"])
        # réécrit sans les erreurs pour pouvoir les retenter
        keep = [l for l in open(path) if "error" not in json.loads(l)]
        open(path, "w").writelines(keep)
    todo = [it for it in items if it["uid"] not in done]
    print(f"[{profile}/{bench}] {len(done)} déjà faits, {len(todo)} à faire", flush=True)
    if not todo:
        return path
    sem = asyncio.Semaphore(concurrency)
    lock = asyncio.Lock()
    stats = {"n": 0, "cost": 0.0, "stop": False}
    async with httpx.AsyncClient(http2=False) as client:
        start_spend = await key_spend(client)
        if start_spend >= BUDGET_CAP_USD:
            raise BudgetExceeded(f"dépense {start_spend:.2f} >= plafond {BUDGET_CAP_USD}")

        async def one(it):
            if stats["stop"]:
                return
            async with sem:
                if stats["stop"]:
                    return
                res = await chat(client, profile, build_messages(it), temperature, extra)
                rec = {"uid": it["uid"], **res}
                if "error" not in res:
                    rec.update(score(it, res))
                async with lock:
                    with open(path, "a") as f:
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    stats["n"] += 1
                    stats["cost"] += res.get("cost") or 0
                    if stats["n"] % 20 == 0:
                        print(f"  [{profile}/{bench}] {stats['n']}/{len(todo)} "
                              f"coût lot {stats['cost']:.3f}$", flush=True)
                        if start_spend + stats["cost"] >= BUDGET_CAP_USD:
                            print("!! plafond budgétaire atteint, arrêt", flush=True)
                            stats["stop"] = True

        await asyncio.gather(*(one(it) for it in todo))
    print(f"[{profile}/{bench}] terminé, coût {stats['cost']:.3f}$", flush=True)
    return path
