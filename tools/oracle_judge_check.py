"""Oracle check: does each task's own stored gold answer pass the VeriEnv judge?

If the gold answer ('tool call result') fails, no agent can pass that task either,
however good it is. No servers, browser or model calls; stdlib only.

    python3 -I tools/oracle_judge_check.py [ROOT] [OUT.json]
"""
import sys, json, glob, os, collections, importlib.util
root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_path = sys.argv[2] if len(sys.argv) > 2 else None
p = os.path.join(root, "BrowserGym/browsergym/experiments/src/browsergym/experiments/verienv/judge_dsl.py")
spec = importlib.util.spec_from_file_location("judge_dsl", p); jd = importlib.util.module_from_spec(spec); sys.modules["judge_dsl"]=jd; spec.loader.exec_module(jd)
out = {}
for f in sorted(glob.glob(os.path.join(root, "websites/*/task_instructions.json"))):
    site = f.split("/")[-2]; tasks = json.load(open(f))
    res = collections.Counter(); fails = []
    for i, t in enumerate(tasks):
        j = jd.parse_judge_spec(t.get("judge_for_webagent"))
        gold = t.get("tool call result")
        ans = gold if isinstance(gold, str) else json.dumps(gold)
        try: obj = json.loads(ans)
        except Exception: obj = None
        r = jd.eval_rinfo_checks(j.checks, answer_text=ans, answer_obj=obj, ctx={}, parse_mode=j.parse_mode)
        if not r.passed and isinstance(obj, dict):
            # An agent answers one field in plain text; try each gold field as the answer.
            for v in obj.values():
                a2 = v if isinstance(v, str) else json.dumps(v)
                r2 = jd.eval_rinfo_checks(j.checks, answer_text=a2, answer_obj=None, ctx={}, parse_mode=j.parse_mode)
                if r2.passed: r = r2; break
        res[r.passed] += 1
        if not r.passed: fails.append((i, t.get("difficulty"), str(gold)[:80], r.failure_reason))
    out[site] = {"pass": res[True], "fail": res[False], "examples": fails[:5]}
    print(site, dict(res))
    for x in fails[:4]: print("   ", x)
if out_path:
    json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False)
