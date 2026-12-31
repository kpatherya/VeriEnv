Same wish, five scripts: Say "screen ki roshni kam karo" and your laptop dims, with live probability bars showing the agent choosing. It teaches you cross-lingual grounding.

Your first 30 minutes: Give Jev six button labels and one command in five phrasings, then compare the probabilities. You'll need a TypeSafe API key, but no desktop setup.

Useful for the paper: VeriEnv's answer checker rejects "१५" and "১৫" when the answer is "15", so correct Hindi or Bengali answers could score zero.

I took your stack to be Cua Driver, TypeSafe's Jev and Nous Research's Hermes Agent.

## Running the scripts

All commands run from the repository root. They need Python 3 (standard library only) and a TypeSafe API key in `.keys`:

```
export TYPESAFE_API_KEY=<your key>
```

`.keys` is listed in `.gitignore`, so the key is not committed.

1. **Check the connection and key** with [scripts/diagnose.py](scripts/diagnose.py). It tests DNS, TCP, TLS and an authenticated request, and never prints the key. A failure at DNS, TCP or TLS is a network problem. A 401 means the key is wrong.

   ```
   source .keys && python3 scripts/diagnose.py
   ```

2. **Run the experiment** with [scripts/exp.py](scripts/exp.py). It sends 25 requests: five commands, one of them off-menu ("play music"), each phrased in English, Hinglish, Hindi, Bengali and Tamil, against six buttons. It prints a row per command and per-language accuracy for the Choice (in both option orders) and the per-button Nouls. It also writes `scripts/rows.json`.

   ```
   source .keys && PYTHONPATH=scripts python3 scripts/exp.py
   ```

   [scripts/probe.py](scripts/probe.py) is the shared API helper that `exp.py` imports. Run it directly for a single test call.


3. **Drive the real Calculator in any language** with [scripts/bolo.py](scripts/bolo.py). Type a sum in Hindi, Bengali, Tamil, Hinglish or English. Jev grounds each word onto the operator buttons it reads live from Calculator's accessibility tree. Cua Driver then presses the buttons in the background, and code reads the display back to check the answer. `--ui hi` relaunches Calculator in Hindi, so a Bengali command has to be matched to Hindi button labels. macOS has no Bengali or Tamil Calculator, so `--ui bn` and `--ui ta` fall back to English. Each turn is written to `scripts/bolo_log.jsonl` with the exact Jev payloads.

   ```
   source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --ui hi            # interactive
   source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --ui hi "আটকে চার দিয়ে ভাগ করো"
   source .keys && PYTHONPATH=scripts python3 scripts/bolo.py --dry-run "saat guna aath"
   ```

   It needs Cua Driver with Accessibility permission (`cua-driver permissions status`) and Calculator in Basic mode.

### Some previous conversational context

Q) I want to build my enthusiasm and momentum for web agents / computer use and my multilingual cross-transfer research on VeriEnv. Having fun, low-pressure side projects helps me generate ideas, stay inspired, and sustain energy during PhD work.
What I want to build with: Cua × Jev / Hermes (my stack for computer-use agents).
Constraints for these ideas:
Scope: Small, playful projects I can build and demo in one afternoon or a weekend (no heavy infra or week-long data labeling).
Vibe: Visually fun, surprising, or immediately useful in my day-to-day life—things that make me want to record a quick screen demo.
Language angle: Bonus points if they playfully touch my target languages (e.g., Hindi, Bengali, or cross-lingual web browsing) without feeling like a chore.
What I need from you: Suggest 4–5 concrete mini-project ideas. For each one, give me:
The pitch: What it does and why it's actually fun to watch/use.
How Cua × Jev / Hermes fit together: A 1–2 sentence sketch of the architecture or loop.
Direct skill transfer to VeriEnv: Exactly which trick, failure mode, or pattern I'll learn that carries over to my multilingual web agent paper (e.g., DOM/UI fragility, cross-lingual grounding, outcome verification).
First 30-minute step: A tiny starting point so I can jump in right away without overthinking.
End with a quick recommendation on which single idea to try first if I just want the fastest dopamine hit and highest inspiration-per-hour.
Ans) You have five project ideas, and Same wish, five scripts is the one to try first. None are built or tested yet.
Same wish, five scripts: Say "screen ki roshni kam karo" and your laptop dims, with live probability bars showing the agent choosing. It teaches you cross-lingual grounding.
Wikipedia wormhole race: Hindi and Bengali agents race between two articles using only links. It teaches you language-independent verification.
Antakshari DJ: The agent plays a song starting with your song's last akshar. It teaches you script handling.
Third Umpire: An agent files an arXiv paper with Hindi cricket commentary, then an umpire rules on whether it really did. It teaches you to catch false success.
Gaslight the agent: The apartments site switches language mid-task. It's the closest to your paper and could become an ablation.
Your first 30 minutes: Give Jev six button labels and one command in five phrasings, then compare the probabilities. You'll need a TypeSafe API key, but no desktop setup.
Useful for the paper: VeriEnv's answer checker rejects "१५" and "১৫" when the answer is "15", so correct Hindi or Bengali answers could score zero.