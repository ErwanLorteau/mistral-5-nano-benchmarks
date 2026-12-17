from huggingface_hub import hf_hub_download
import shutil, os
D="data"
for repo, f, out in [
 ("MathArena/aime_2026","data/train-00000-of-00001.parquet","aime2026.parquet"),
 ("MathArena/aime_2025","data/train-00000-of-00001.parquet","aime2025.parquet"),
 ("TIGER-Lab/MMLU-Pro","data/test-00000-of-00001.parquet","mmlupro.parquet"),
 ("google/IFEval","ifeval_input_data.jsonl","ifeval.jsonl"),
 ("livecodebench/code_generation_lite","test6.jsonl","lcb_test6.jsonl"),
]:
    p = hf_hub_download(repo, f, repo_type="dataset")
    shutil.copy(p, os.path.join(D,out)); print(out, os.path.getsize(os.path.join(D,out)))
