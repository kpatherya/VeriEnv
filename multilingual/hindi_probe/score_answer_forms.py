"""Score hand-written correct answers (English and Hindi forms) with the VeriEnv judge.

No browser, servers or model calls. This measures the evaluator, not an agent:
does a correct answer, written the way a Hindi-speaking user or agent might write it, pass?

    python3 -I multilingual/hindi_probe/score_answer_forms.py [--judge path/to/judge_dsl.py]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_JUDGE = ROOT / "BrowserGym/browsergym/experiments/src/browsergym/experiments/verienv/judge_dsl.py"


def load_judge(path):
    spec = importlib.util.spec_from_file_location("verienv_judge_dsl_probe", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default=str(DEFAULT_JUDGE))
    ap.add_argument("--json-out")
    args = ap.parse_args()
    jd = load_judge(args.judge)
    probe = json.loads((HERE / "answer_forms.hi.json").read_text(encoding="utf-8"))
    forms = list(probe[0]["answers"].keys())
    totals = {f: 0 for f in forms}
    rows = []
    for p in probe:
        row = {"task": f'{p["site"]}#{p["task_index"]}'}
        for f in forms:
            a = p["answers"][f]
            try:
                obj = json.loads(a)
            except Exception:
                obj = None
            r = jd.eval_rinfo_checks(p["checks"], answer_text=a, answer_obj=obj, ctx={})
            row[f] = r.passed
            totals[f] += r.passed
        rows.append(row)
    w = max(len(r["task"]) for r in rows)
    print("task".ljust(w), *[f[:28].ljust(28) for f in forms])
    for r in rows:
        print(r["task"].ljust(w), *[("pass" if r[f] else "FAIL").ljust(28) for f in forms])
    print("TOTAL".ljust(w), *[f"{totals[f]}/{len(rows)}".ljust(28) for f in forms])
    if args.json_out:
        Path(args.json_out).write_text(json.dumps({"rows": rows, "totals": totals}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
