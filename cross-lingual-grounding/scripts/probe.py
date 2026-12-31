import os, json, urllib.request
def call(state, questions, model="jev-latest"):
    body = {"state": state, "model": model, "questions": questions}
    req = urllib.request.Request("https://api.typesafe.ai/v1/systemone", json.dumps(body).encode(),
        {"Authorization": "Bearer "+os.environ["TYPESAFE_API_KEY"], "Content-Type": "application/json"})
    import time
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            raise SystemExit(f"HTTP {e.code}: {e.read().decode()[:500]}")
        except (urllib.error.URLError, TimeoutError):
            if i==3: raise
            time.sleep(2*(i+1))
if __name__ == "__main__":
    r = call("screen ki roshni kam karo", {"q": {"type":"choice","instructions":"Which button does the user want pressed?",
      "criteria":{"brightness_down":"Make the screen dimmer","brightness_up":"Make the screen brighter","volume_down":"Lower the sound volume"}}})
    print(json.dumps(r, indent=1))
