"""bolo: say a sum in any language, and the real macOS Calculator does it.

    source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --ui hi "সাতকে আট দিয়ে গুণ করো"
    source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --ui bn          # interactive
    source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --dry-run "saat guna aath"

The loop, one turn per command:
  1. Observe: Cua Driver reads Calculator's accessibility tree. With --ui hi|bn|ta
     Calculator is relaunched in that language, so the button labels Jev sees are
     Hindi/Bengali/Tamil while the command can be in any other language.
  2. Ground: one Jev request asks, per word, which live operator button it means
     (by its on-screen label), or whether it is a number or filler; and, per word,
     which number 0-100 it names. A companion Noul asks whether the command is a
     two-number sum at all, so "gaana chalao" is refused instead of forced onto a button.
  3. Order: for subtract/divide only, a second request asks which number comes first
     (Hindi/Bengali often name the divisor first: "दो से आठ को भाग दो").
  4. Act: Cua Driver presses the buttons through accessibility (no mouse, works in the
     background) while the terminal shows Jev's probabilities.
  5. Verify: code reads the display, normalizes its digits (Devanagari/Bengali/Tamil
     digits, separators, bidi marks) and compares it with the expected answer computed
     in Python. It prints the raw display too, which is the VeriEnv checker lesson.

Every turn is appended to scripts/bolo_log.jsonl with the exact Jev payloads.
"""
import argparse, json, os, re, subprocess, sys, time, unicodedata
from probe import call

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "bolo_log.jsonl")
BUNDLE = "com.apple.calculator"

# Calculator's keypad in tree order. Labels change with the UI language; the layout
# does not, so code maps positions to meaning while Jev only ever sees the live labels.
KEYPAD = ["delete", "all_clear", "percent", "divide", "7", "8", "9", "multiply",
          "4", "5", "6", "subtract", "1", "2", "3", "add", "change_sign", "0", "point", "equals"]
OPS = ["add", "subtract", "multiply", "divide"]
SYMBOL = {"add": "+", "subtract": "-", "multiply": "×", "divide": "÷"}

# --- tiny terminal UI ---------------------------------------------------------------
C = {"dim": "\033[2m", "b": "\033[1m", "g": "\033[32m", "r": "\033[31m", "y": "\033[33m",
     "c": "\033[36m", "m": "\033[35m", "x": "\033[0m"}
if not sys.stdout.isatty():
    C = {k: "" for k in C}
def bar(p, w=24):
    full = int(round(p * w))
    col = C["g"] if p >= 0.7 else C["y"] if p >= 0.3 else C["dim"]
    return f"{col}{'█' * full}{C['dim']}{'·' * (w - full)}{C['x']} {p:4.2f}"
def say(s=""):
    print(s, flush=True)

# --- Cua Driver ---------------------------------------------------------------------
SESSION = "bolo"  # tokens belong to the session that read them

def cua(tool, args):
    if tool in ("get_window_state", "click"):
        args = {**args, "session": SESSION}
    out = subprocess.run(["cua-driver", "call", tool, json.dumps(args, ensure_ascii=False)],
                         capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise SystemExit(f"cua-driver {tool} failed: {out.stderr.strip() or out.stdout.strip()}")
    return json.loads(out.stdout)

def calculator_window(ui):
    """Return (pid, window_id). With ui set, relaunch Calculator in that language."""
    if ui:
        subprocess.run(["osascript", "-e", 'quit app "Calculator"'], capture_output=True)
        time.sleep(1.5)
        subprocess.run(["open", "-a", "Calculator", "--args", "-AppleLanguages", f"({ui})"], check=True)
        time.sleep(2.5)
    else:
        cua("launch_app", {"bundle_id": BUNDLE})
        time.sleep(1)
    apps = [a for a in cua("list_apps", {}).get("apps", []) if a.get("bundle_id") == BUNDLE and a.get("pid")]
    if not apps:
        raise SystemExit("Calculator is not running")
    pid = apps[0]["pid"]
    for _ in range(10):
        wins = cua("list_windows", {"pid": pid})["windows"]
        if wins:
            return pid, wins[0]["window_id"]
        time.sleep(0.5)
    raise SystemExit("Calculator has no window")

def read_ui(pid, wid):
    """Snapshot the window: keypad {meaning: (label, token)} and the raw display text."""
    st = cua("get_window_state", {"pid": pid, "window_id": wid, "tree_format": "elements",
                                  "include_screenshot": False})
    buttons = [e for e in st["elements"] if e["role"] == "AXButton" and e.get("label")]
    if len(buttons) < len(KEYPAD):
        raise SystemExit("Calculator is not in Basic mode (View > Basic), or its tree changed")
    keypad = {k: (b["label"], b["element_token"]) for k, b in zip(KEYPAD, buttons)}
    for k in "0123456789":  # digit labels must agree with the layout, or we stop
        if norm_number(keypad[k][0]) != float(k):
            raise SystemExit(f"Unexpected keypad layout: {k} is labelled {keypad[k][0]!r}")
    # Calculator shows two lines: the last expression ("12+9") above the result ("21").
    # The result is the lower one. Reading the upper one is a checker bug that marks
    # every correct run as failed, which is the same failure VeriEnv's checker has.
    texts = [o for o in st.get("observations", []) + st["elements"] if o.get("role") == "AXStaticText"]
    texts.sort(key=lambda o: o.get("frame", {}).get("y", 0))
    display = (texts[-1].get("value") or texts[-1].get("label") or "") if texts else ""
    return keypad, display

# --- numbers: everything numeric happens in code ----------------------------------
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen " \
       "fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def english(n):
    if n < 20: return ONES[n]
    if n == 100: return "one_hundred"
    return TENS[n // 10] + ("" if n % 10 == 0 else "_" + ONES[n % 10])
NUMBER_WORDS = {english(n): f"The number {n}" for n in range(101)}
WORD_VALUE = {english(n): n for n in range(101)}

def norm_number(s):
    """'\u200e५६', '৫,৬০০', '−7.5' -> float, or None. Any Unicode decimal digits count."""
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf")      # bidi marks etc.
    s = s.replace("−", "-").replace("\u00a0", "").replace(",", "").replace("٬", "").strip()
    s = "".join(str(unicodedata.decimal(ch)) if unicodedata.decimal(ch, None) is not None else ch for ch in s)
    try:
        return float(s)
    except ValueError:
        return None

def literal_number(word):
    """A word written with digits in any script ('15', '१५', '১৫') needs no model."""
    core = word.strip(".,!?।")
    if core and all(unicodedata.decimal(ch, None) is not None for ch in core):
        return int(norm_number(core))
    return None

# --- Jev questions: all wording lives here ------------------------------------------
def grounding_questions(words, keypad):
    ops = {keypad[k][0]: f"The calculator button labelled '{keypad[k][0]}'" for k in OPS}
    role = {**ops,
            "number": "A word that names a number, including when a grammatical ending is attached to it",
            "other_word": "A word that names neither a number nor an operation, such as a verb or a postposition"}
    qs = {"is_sum": {"type": "noul",
                     "instructions": "`command` asks to combine two numbers with one arithmetic operation.",
                     "criteria": {"true": "For example: seven times eight, 15 minus 4",
                                  "false": "The command asks for something else, such as playing music or opening an app"}}}
    for i in range(len(words)):
        qs[f"role_{i}"] = {"type": "choice", "instructions": f"In `command`, what does the word `words.w{i}` do?",
                           "criteria": role}
        qs[f"num_{i}"] = {"type": "choice", "instructions": f"Which number does the word `words.w{i}` name?",
                          "criteria": NUMBER_WORDS}
    for i in range(len(words) - 1):  # speculative: only read when both words are numbers
        qs[f"joined_{i}"] = {"type": "noul",
                             "instructions": f"In `command`, the words `words.w{i}` and `words.w{i + 1}` together name one single number.",
                             "criteria": {"true": "The two words form one number, as in 'twenty five' meaning 25",
                                          "false": "The words are two separate numbers in the calculation"}}
    return qs

def order_question(op, a_word, b_word, a, b):
    what = {"subtract": "Which number does the user take something away from?",
            "divide": "Which number does the user want divided (split up)?"}[op]
    return {"first": {"type": "choice", "instructions": f"In `command`, {what[0].lower() + what[1:]}",
                      "criteria": {f"first_{a_word}": f"The number {a}, written '{a_word}'",
                                   f"second_{b_word}": f"The number {b}, written '{b_word}'"}}}

# --- one turn -----------------------------------------------------------------------
def turn(command, pid, wid, dry_run=False):
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "command": command}
    keypad, _ = read_ui(pid, wid)
    words = command.split()
    state = {"command": command, "words": {f"w{i}": w for i, w in enumerate(words)}}
    qs = grounding_questions(words, keypad)
    rec["request_1"] = {"state": state, "questions": qs}
    t0 = time.time()
    a = call(state, qs)["answers"]
    rec["answers_1"] = a
    say(f"\n{C['b']}{command}{C['x']}   {C['dim']}(Jev, {time.time() - t0:.1f}s, {len(qs)} questions){C['x']}")

    p_sum = a["is_sum"]["noul"]
    say(f"  {'is a two-number sum':28}{bar(p_sum)}")
    label_to_op = {keypad[k][0]: k for k in OPS}
    tokens = []  # (word, kind, value, word index)
    for i, w in enumerate(words):
        r = a[f"role_{i}"]
        top = r["choice"]
        probs = sorted(r["probabilities"].items(), key=lambda kv: -kv[1])
        lit = literal_number(w)
        if lit is not None:
            tokens.append((w, "number", lit, i)); kind = f"{C['c']}{lit}{C['x']} {C['dim']}(digits, read by code){C['x']}"
        elif top == "number":
            n = a[f"num_{i}"]; v = WORD_VALUE[n["choice"]]
            tokens.append((w, "number", v, i)); kind = f"{C['c']}{v}{C['x']}  {C['dim']}p={n['probabilities'][n['choice']]:.2f}{C['x']}"
        elif top in label_to_op:
            op = label_to_op[top]; tokens.append((w, "op", op, i)); kind = f"{C['m']}{top}{C['x']} {C['dim']}({SYMBOL[op]}){C['x']}"
        else:
            kind = f"{C['dim']}·{C['x']}"
        say(f"  {w:26.26}  {bar(probs[0][1], 12)}  {kind}")

    # Compounds like "twenty five": Jev judges whether adjacent number words are one
    # number; code does the arithmetic. (A code-only rule here merged Tamil
    # "இருபதை நான்கால் வகு", 20 ÷ 4, into 24: a language-specific shortcut that
    # silently broke another language.)
    merged = []
    for t in tokens:
        prev = merged[-1] if merged else None
        if (prev and t[1] == prev[1] == "number" and t[3] == prev[3] + 1
                and prev[2] >= 20 and prev[2] % 10 == 0 and 0 < t[2] < 10
                and a[f"joined_{prev[3]}"]["noul"] > 0.7):
            say(f"  {C['dim']}{prev[0]} + {t[0]} read as one number ({a[f'joined_{prev[3]}']['noul']:.2f}){C['x']}")
            merged[-1] = (prev[0] + " " + t[0], "number", prev[2] + t[2], t[3])
        else:
            merged.append(t)
    nums = [t for t in merged if t[1] == "number"]
    ops = [t[2] for t in merged if t[1] == "op"]

    # Truth table, in code
    if p_sum < 0.3:
        return finish(rec, "refused", f"{C['y']}Not a sum, so I touch nothing.{C['x']}")
    if len(nums) != 2 or len(set(ops)) != 1:
        return finish(rec, "unparsed", f"{C['y']}Need two numbers and one operation; got {len(nums)} numbers, ops {ops}.{C['x']}")
    if p_sum < 0.7:
        say(f"  {C['y']}Unsure this is a sum ({p_sum:.2f}); going ahead because you asked.{C['x']}")
    op = ops[0]
    (aw, _, x, _), (bw, _, y, _) = nums
    if op in ("subtract", "divide") and x != y:
        q2 = order_question(op, aw, bw, x, y)
        rec["request_2"] = {"state": state, "questions": q2}
        a2 = call(state, q2)["answers"]["first"]; rec["answers_2"] = a2
        p_first = a2["probabilities"][f"first_{aw}"]
        say(f"  {'starts from ' + str(x) + ' (not ' + str(y) + ')':28}{bar(p_first)}")
        if a2["choice"].startswith("second_"):
            x, y = y, x
    expected = {"add": x + y, "subtract": x - y, "multiply": x * y, "divide": x / y if y else None}[op]
    plan = ["all_clear", *str(x), op, *str(y), "equals"]
    rec.update(expr=f"{x} {SYMBOL[op]} {y}", expected=expected, plan=plan)
    say(f"  {C['b']}→ {x} {SYMBOL[op]} {y}{C['x']}   pressing: " +
        " ".join(keypad[k][0] for k in plan))
    if dry_run or expected is None:
        return finish(rec, "dry_run" if dry_run else "div_by_zero", "")

    for k in plan:
        cua("click", {"pid": pid, "element_token": keypad[k][1]})
        time.sleep(0.12)
    time.sleep(0.3)
    _, display = read_ui(pid, wid)
    got = norm_number(display)
    ok = got is not None and abs(got - expected) < 1e-6 * max(1, abs(expected))
    rec.update(display_raw=display, display_value=got, verified=ok)
    shown = display.encode("unicode_escape").decode() if display != display.strip("\u200e\u200f") else display
    msg = (f"  display {shown!r} → {got}   expected {expected:g}   " +
           (f"{C['g']}{C['b']}✓ verified{C['x']}" if ok else f"{C['r']}{C['b']}✗ mismatch{C['x']}"))
    return finish(rec, "verified" if ok else "mismatch", msg)

def finish(rec, outcome, msg):
    rec["outcome"] = outcome
    if msg: say(msg)
    with open(LOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="*", help="the sum, in any language; omit for interactive mode")
    ap.add_argument("--ui", help="relaunch Calculator in this UI language first: en, hi, bn, ta ...")
    ap.add_argument("--dry-run", action="store_true", help="ground and plan, but press nothing")
    args = ap.parse_args()
    if not os.environ.get("TYPESAFE_API_KEY"):
        raise SystemExit("Set TYPESAFE_API_KEY first: source .keys")
    pid, wid = calculator_window(args.ui)
    keypad, _ = read_ui(pid, wid)
    say(f"{C['dim']}Calculator pid {pid}, window {wid}; operator buttons Jev sees: " +
        ", ".join(keypad[k][0] for k in OPS) + C["x"])
    if args.command:
        turn(" ".join(args.command), pid, wid, args.dry_run)
        return
    say("Type a sum in any language (empty line quits).")
    while True:
        try:
            line = input(f"{C['b']}bolo> {C['x']}").strip()
        except EOFError:
            break
        if not line:
            break
        turn(line, pid, wid, args.dry_run)

if __name__ == "__main__":
    main()
