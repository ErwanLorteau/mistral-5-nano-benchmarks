import sys, json
from huggingface_hub import list_repo_files, hf_hub_download
for repo in sys.argv[1:]:
    try:
        fs = list_repo_files(repo, repo_type="dataset")
        print(repo, "->", fs[:40])
    except Exception as e:
        print(repo, "ERR", type(e).__name__, str(e)[:120])
