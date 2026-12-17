"""Chargement des benchmarks, prompts et scoring."""
import json, re, random, base64, zlib, pickle
import pandas as pd

MC_PROMPT = ("Answer the following multiple choice question. The last line of your response "
             "should be in the following format: 'Answer: $LETTER' (without quotes) where LETTER "
             "is one of {letters}. Think step by step before answering.\n\n{question}\n\n{options}")
MC_RE = re.compile(r"(?i)[\*\_]{0,2}Answer[\*\_]{0,2}\s*:[\s\*\_]{0,2}\s*\$?\\?(?:boxed\{)?\(?([A-Z])\)?(?![a-zA-Z0-9])")


def extract_mc(text):
    m = MC_RE.findall(text or "")
    if m:
        return m[-1].upper()
    m = re.findall(r"\\boxed\{\s*\(?([A-J])\)?\s*\}", text or "")
    if m:
        return m[-1]
    m = re.findall(r"(?i)answer is\s*\(?([A-J])\)?", text or "")
    return m[-1].upper() if m else None


def user(text):
    return [{"role": "user", "content": text}]


# ---------------- AIME ----------------
def load_aime(year=2026, repeats=4):
    df = pd.read_parquet(f"data/aime{year}.parquet")
    return [{"uid": f"{r.problem_idx}#{k}", "problem": r.problem, "answer": int(r.answer)}
            for r in df.itertuples() for k in range(repeats)]


def aime_msgs(it):
    return user(it["problem"] + "\n\nPlease reason step by step, and put your final answer "
                "(an integer between 0 and 999) within \\boxed{}.")


def extract_boxed(text):
    # dernier \boxed{...} avec gestion des accolades imbriquées
    i = (text or "").rfind("\\boxed")
    if i < 0:
        return None
    j = text.find("{", i)
    if j < 0:
        return None
    depth, k = 0, j
    while k < len(text):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[j + 1:k]
        k += 1
    return None


def aime_score(it, res):
    b = extract_boxed(res["content"])
    pred = None
    if b is not None:
        nums = re.findall(r"-?\d+", b.replace(",", ""))
        pred = int(nums[-1]) if nums else None
    return {"pred": pred, "gold": it["answer"], "correct": pred == it["answer"]}


# ---------------- GPQA Diamond ----------------
def load_gpqa():
    df = pd.read_csv("data/gpqa-repo/dataset/gpqa_diamond.csv")
    items = []
    for i, r in df.iterrows():
        opts = [r["Correct Answer"], r["Incorrect Answer 1"], r["Incorrect Answer 2"], r["Incorrect Answer 3"]]
        opts = [str(o).strip() for o in opts]
        rng = random.Random(f"gpqa-{i}")  # mélange déterministe, identique pour tous les modèles
        perm = list(range(4)); rng.shuffle(perm)
        shuffled = [opts[p] for p in perm]
        gold = "ABCD"[perm.index(0)]
        items.append({"uid": str(i), "question": str(r["Question"]).strip(), "options": shuffled,
                      "answer": gold, "domain": r["High-level domain"]})
    return items


def mc_msgs(it):
    letters = "ABCDEFGHIJ"[:len(it["options"])]
    opts = "\n".join(f"{l}) {o}" for l, o in zip(letters, it["options"]))
    return user(MC_PROMPT.format(letters=letters, question=it["question"], options=opts))


def mc_score(it, res):
    p = extract_mc(res["content"])
    return {"pred": p, "gold": it["answer"], "correct": p == it["answer"]}


# ---------------- MMLU-Pro (sous-échantillon stratifié) ----------------
def load_mmlupro(per_cat=25):
    df = pd.read_parquet("data/mmlupro.parquet")
    items = []
    for cat, g in df.groupby("category"):
        g = g.sample(n=per_cat, random_state=1234)
        for r in g.itertuples():
            items.append({"uid": str(r.question_id), "question": r.question,
                          "options": list(r.options), "answer": r.answer, "category": cat})
    return items


# ---------------- IFEval ----------------
def load_ifeval():
    return [dict(json.loads(l), uid=str(json.loads(l)["key"])) for l in open("data/ifeval.jsonl")]


def ifeval_msgs(it):
    return user(it["prompt"])


def ifeval_score(it, res):
    return {}  # scoré a posteriori avec la lib officielle google-research


# ---------------- LiveCodeBench v6 ----------------
def _decode_private(s):
    try:
        return json.loads(s)
    except Exception:
        return json.loads(pickle.loads(zlib.decompress(base64.b64decode(s.encode("utf-8")))))


def load_lcb(subset=None):
    items = []
    for l in open("data/lcb_test6.jsonl"):
        x = json.loads(l)
        items.append({"uid": x["question_id"], "title": x["question_title"],
                      "content": x["question_content"], "starter": x["starter_code"],
                      "difficulty": x["difficulty"], "platform": x["platform"],
                      "date": x["contest_date"][:10]})
    items.sort(key=lambda x: x["uid"])
    if subset:
        items = random.Random(7).sample(items, subset)
    return items


def lcb_tests(uid):
    for l in open("data/lcb_test6.jsonl"):
        x = json.loads(l)
        if x["question_id"] == uid:
            pub = json.loads(x["public_test_cases"])
            priv = _decode_private(x["private_test_cases"])
            meta = json.loads(x["metadata"] or "{}")
            return pub + priv, meta
    raise KeyError(uid)


LCB_SYS = ("You are an expert Python programmer. You will be given a question (problem specification) "
           "and will generate a correct Python program that matches the specification and passes all tests.")


def lcb_msgs(it):
    q = f"### Question:\n{it['content']}\n\n"
    if it["starter"]:
        q += ("### Format: You will use the following starter code to write the solution to the problem "
              "and enclose your code within delimiters.\n```python\n" + it["starter"] + "\n```\n\n")
    else:
        q += ("### Format: Read the inputs from stdin solve the problem and write the answer to stdout "
              "(do not directly test on the sample inputs). Enclose your code within delimiters as follows. "
              "Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes "
              "output to STDOUT.\n```python\n# YOUR CODE HERE\n```\n\n")
    q += "### Answer: (use the provided format with backticks)\n"
    return [{"role": "system", "content": LCB_SYS}, {"role": "user", "content": q}]


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text or "", re.S)
    return blocks[-1] if blocks else None


def lcb_score(it, res):
    return {"code": extract_code(res["content"])}  # exécuté a posteriori dans un conteneur isolé


BENCHES = {
    "aime2026": (load_aime, aime_msgs, aime_score),
    "gpqa": (load_gpqa, mc_msgs, mc_score),
    "mmlupro": (load_mmlupro, mc_msgs, mc_score),
    "ifeval": (load_ifeval, ifeval_msgs, ifeval_score),
    "lcb": (load_lcb, lcb_msgs, lcb_score),
}
