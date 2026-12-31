import json, collections
from probe import call
B = {  # six buttons
 "brightness_down":"Makes the screen dimmer","brightness_up":"Makes the screen brighter",
 "volume_down":"Makes the sound quieter","volume_up":"Makes the sound louder",
 "mute":"Silences all sound","wifi_toggle":"Turns the wifi connection on or off"}
cmds = {
 "brightness_down": {"en":"make the screen dimmer","hinglish":"screen ki roshni kam karo","hi":"स्क्रीन की रोशनी कम करो","bn":"স্ক্রিনের আলো কমাও","ta":"திரையின் வெளிச்சத்தை குறைக்கவும்"},
 "volume_up": {"en":"turn the sound up","hinglish":"awaaz badhao","hi":"आवाज़ बढ़ाओ","bn":"আওয়াজ বাড়াও","ta":"ஒலியை அதிகரிக்கவும்"},
 "wifi_toggle": {"en":"switch off the wifi","hinglish":"wifi band karo","hi":"वाईफ़ाई बंद करो","bn":"ওয়াইফাই বন্ধ করো","ta":"வைஃபையை அணைக்கவும்"},
 "mute": {"en":"silence everything","hinglish":"sab kuch chup karo","hi":"सब कुछ म्यूट करो","bn":"সব চুপ করো","ta":"அனைத்தையும் ஒலியடக்கு"},
 None: {"en":"play some music","hinglish":"gaana chalao","hi":"गाना चलाओ","bn":"গান চালাও","ta":"பாட்டு போடு"},
}
Q = "Which button does the user want pressed?"
def choice(crit): return {"type":"choice","instructions":Q,"criteria":crit}
def questions():
    qs = {"fwd": choice(B), "rev": choice(dict(reversed(list(B.items()))))}
    for k,d in B.items():
        qs["n_"+k] = {"type":"noul","instructions":f"The user wants the button that '{d.lower()}' pressed."}
    qs["any"] = {"type":"noul","instructions":"The user's command can be carried out by one of these buttons: dim screen, brighten screen, quieter sound, louder sound, mute, wifi toggle."}
    return qs
rows=[]
for gold, langs in cmds.items():
    for lang, text in langs.items():
        a = call({"command": text}, questions())["answers"]
        n = {k[2:]: a[k]["noul"] for k in a if k.startswith("n_")}
        rows.append(dict(gold=gold, lang=lang, text=text, fwd=a["fwd"]["choice"], fwdp=a["fwd"]["probabilities"].get(a["fwd"]["choice"]),
                         rev=a["rev"]["choice"], noul_top=max(n,key=n.get), noul_gold=n.get(gold), noul_max=max(n.values()), any=a["any"]["noul"]))
json.dump(rows, open(__import__("os").path.join(__import__("os").path.dirname(__file__),"rows.json"),"w"), ensure_ascii=False, indent=1)
for r in rows:
    print(f'{str(r["gold"]):16}{r["lang"]:9} fwd={r["fwd"]:16}{r["fwdp"]:.2f} rev={r["rev"]:16} noulTop={r["noul_top"]:16}{r["noul_max"]:.2f} any={r["any"]:.2f}')
for name,f in [("fwd",lambda r:r["fwd"]),("rev",lambda r:r["rev"]),("noul",lambda r:r["noul_top"] if r["noul_max"]>0.7 else None)]:
    by=collections.defaultdict(lambda:[0,0])
    for r in rows:
        if r["gold"] is None: continue
        by[r["lang"]][1]+=1; by[r["lang"]][0]+= f(r)==r["gold"]
    print(name, dict(by))
