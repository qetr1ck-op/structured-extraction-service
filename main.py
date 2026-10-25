"""Runs every model x prompt version x sampling config over data/texts.json.
Each combination is saved to results/<model>__<prompt>__<sampling>.jsonl and skipped if it already exists.
Usage: python main.py [--force] [model_key ...]"""
import json
import sys
import tomllib
from pathlib import Path

from dotenv import load_dotenv

from evaluate import summarize
from llm import Model

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def main() -> None:
    load_dotenv(ROOT / ".env")
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    args = sys.argv[1:]
    force = "--force" in args
    only = [a for a in args if not a.startswith("--")]
    texts = json.loads((ROOT / "data" / "texts.json").read_text(encoding="utf-8"))
    RESULTS.mkdir(exist_ok=True)

    for model_key, mcfg in cfg["models"].items():
        if only and model_key not in only:
            continue
        model = Model(mcfg, cfg["timeout"], cfg["max_retries"])
        if not model.available:
            print(f"skip {model_key}: {mcfg['api_key_env']} is missing in .env")
            continue
        for version in mcfg.get("prompt_versions", cfg["prompt_versions"]):
            prompt_file = ROOT / "prompts" / f"{version}.md"
            if not prompt_file.exists():
                print(f"skip prompt {version}: file not found")
                continue
            system = prompt_file.read_text(encoding="utf-8")
            for sampling_key, sampling in cfg["sampling"].items():
                out_file = RESULTS / f"{model_key}__{version}__{sampling_key}.jsonl"
                done = out_file.exists() and len(out_file.read_text(encoding="utf-8").splitlines()) == len(texts)
                if done and not force:
                    print(f"cached {out_file.name}")
                    continue
                print(f"run {out_file.name}")
                with out_file.open("w", encoding="utf-8") as f:
                    for t in texts:
                        res = model.extract(system, t["text"], sampling)
                        res["cost_usd"] = model.cost_usd(res["input_tokens"], res["output_tokens"])
                        row = {"id": t["id"], "model_key": model_key, "model": model.name,
                               "prompt_version": version, "sampling_key": sampling_key, "sampling": sampling, **res}
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        print(f"  #{t['id']} {row['status']} {row['seconds']:.1f}s")

    summarize(RESULTS, ROOT / "data" / "golden.json")


if __name__ == "__main__":
    main()
