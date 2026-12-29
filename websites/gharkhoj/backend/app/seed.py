"""Deterministic seed for GharKhoj. Run: python -m app.seed

Uses a fixed random.Random and hand-written Hindi data, with no Faker and no dates
taken from today, so every run produces the identical database. Task answers stored in
task_instructions.json depend on that.
"""
from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta

from .db import Base, SessionLocal, engine, DB_PATH
from .labels import PG_FOR
from .models import Amenity, City, Listing, Locality, Shortlist, User

SEED = 20261229

CITIES = [
    # slug, name_hi, name_en, state_hi, base rent for a 1 BHK flat (INR/month)
    ("delhi", "दिल्ली", "Delhi", "दिल्ली", 18000),
    ("mumbai", "मुंबई", "Mumbai", "महाराष्ट्र", 30000),
    ("bengaluru", "बेंगलुरु", "Bengaluru", "कर्नाटक", 20000),
    ("pune", "पुणे", "Pune", "महाराष्ट्र", 15000),
    ("lucknow", "लखनऊ", "Lucknow", "उत्तर प्रदेश", 8000),
    ("jaipur", "जयपुर", "Jaipur", "राजस्थान", 9000),
]

LOCALITIES = {
    # slug, name_hi, name_en, rent multiplier
    "delhi": [
        ("lajpat-nagar", "लाजपत नगर", "Lajpat Nagar", 1.2),
        ("dwarka", "द्वारका", "Dwarka", 0.9),
        ("rohini", "रोहिणी", "Rohini", 0.8),
        ("saket", "साकेत", "Saket", 1.4),
    ],
    "mumbai": [
        ("andheri-east", "अंधेरी पूर्व", "Andheri East", 1.0),
        ("bandra-west", "बांद्रा पश्चिम", "Bandra West", 1.8),
        ("powai", "पवई", "Powai", 1.2),
        ("goregaon", "गोरेगांव", "Goregaon", 0.9),
    ],
    "bengaluru": [
        ("koramangala", "कोरमंगला", "Koramangala", 1.3),
        ("whitefield", "व्हाइटफ़ील्ड", "Whitefield", 0.9),
        ("hsr-layout", "एचएसआर लेआउट", "HSR Layout", 1.15),
        ("bengaluru-indiranagar", "इंदिरानगर", "Indiranagar", 1.4),
    ],
    "pune": [
        ("hinjewadi", "हिंजवड़ी", "Hinjewadi", 0.9),
        ("kothrud", "कोथरूड", "Kothrud", 1.0),
        ("baner", "बाणेर", "Baner", 1.15),
        ("viman-nagar", "विमान नगर", "Viman Nagar", 1.2),
    ],
    "lucknow": [
        ("gomti-nagar", "गोमती नगर", "Gomti Nagar", 1.3),
        ("hazratganj", "हज़रतगंज", "Hazratganj", 1.2),
        ("aliganj", "अलीगंज", "Aliganj", 0.9),
        ("lucknow-indira-nagar", "इंदिरा नगर", "Indira Nagar", 1.0),
    ],
    "jaipur": [
        ("malviya-nagar", "मालवीय नगर", "Malviya Nagar", 1.1),
        ("vaishali-nagar", "वैशाली नगर", "Vaishali Nagar", 1.0),
        ("c-scheme", "सी-स्कीम", "C-Scheme", 1.4),
        ("mansarovar", "मानसरोवर", "Mansarovar", 0.85),
    ],
}

AMENITIES = [
    ("lift", "लिफ़्ट"),
    ("power_backup", "पावर बैकअप"),
    ("security", "24x7 सुरक्षा"),
    ("gym", "जिम"),
    ("pool", "स्विमिंग पूल"),
    ("gas_pipeline", "पाइप्ड गैस"),
    ("ro_water", "आरओ पानी"),
    ("club_house", "क्लब हाउस"),
    ("park", "पार्क"),
    ("cctv", "सीसीटीवी"),
    ("wifi", "वाई-फ़ाई"),
    ("meals", "भोजन शामिल"),
    ("housekeeping", "हाउसकीपिंग"),
]

SOCIETIES = [
    "गुलमोहर रेज़िडेंसी", "सनशाइन अपार्टमेंट्स", "हरियाली हाइट्स", "ग्रीन वैली", "शांति कुंज",
    "आनंद विहार सोसाइटी", "नीलगिरि टावर्स", "सरस्वती एन्क्लेव", "कावेरी अपार्टमेंट्स",
    "अरावली हाइट्स", "गंगा रेज़िडेंसी", "पंचवटी सोसाइटी", "चंदन विहार", "आम्रपाली ग्रीन्स",
]
PG_NAMES = ["सखी", "आशियाना", "सुकून", "अपना घर", "स्टूडेंट नेस्ट", "कम्फ़र्ट स्टे"]
OWNERS = [
    "राजेश शर्मा", "सुनीता वर्मा", "अमित पटेल", "प्रिया नायर", "मोहम्मद आरिफ़", "अनीता देशपांडे",
    "विक्रम सिंह", "कविता अय्यर", "सुरेश रेड्डी", "फ़ातिमा शेख़", "हरप्रीत कौर", "अर्जुन मेहता",
    "नेहा गुप्ता", "संजय कुलकर्णी", "मीनाक्षी राव", "रवि चौहान", "पूजा बनर्जी", "अनिल जोशी",
    "शबनम क़ुरैशी", "दीपक मिश्रा", "लक्ष्मी नारायणन", "रोहित खन्ना", "स्वाति पाटिल", "इमरान ख़ान",
]
AGENTS = ["स्टार प्रॉपर्टीज़", "आशियाना रियल्टी", "घर-द्वार एस्टेट्स", "सुविधा होम्स"]
BUILDERS = ["नीलकंठ बिल्डर्स", "शुभ निर्माण", "आकाशगंगा डेवलपर्स"]
IMAGES = [
    "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688",
    "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267",
    "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2",
    "https://images.unsplash.com/photo-1484154218962-a197022b5858",
    "https://images.unsplash.com/photo-1493809842364-78817add7ffb",
    "https://images.unsplash.com/photo-1505691938895-1758d7feb511",
]
DEMO_USERS = [
    ("demo1@gharkhoj.test", "आरव शर्मा", "9810000001"),
    ("demo2@gharkhoj.test", "दिव्या सिंह", "9810000002"),
    ("demo3@gharkhoj.test", "कबीर मल्होत्रा", "9810000003"),
    ("demo4@gharkhoj.test", "ईशा राव", "9810000004"),
    ("demo5@gharkhoj.test", "ज़ैन अहमद", "9810000005"),
]
DEMO_PASSWORD = "Ghar@2027"

FURNISH_MULT = {"furnished": 1.2, "semi": 1.05, "unfurnished": 1.0}
BHK_MULT = {1: 1.0, 2: 1.6, 3: 2.3, 4: 3.2}
AREA = {1: (450, 650), 2: (800, 1150), 3: (1200, 1700), 4: (1900, 2600)}
FACINGS = ["east", "west", "north", "south", "north_east", "north_west", "south_east", "south_west"]


def hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"pbkdf2${salt}${dk.hex()}"


def _round(n: float, step: int = 500) -> int:
    return int(round(n / step) * step)


def _description(rng: random.Random, l: dict, locality_hi: str, city_hi: str) -> str:
    from .labels import FURNISHING, PROPERTY_TYPE, TENANT

    parts = []
    if l["property_type"] == "pg":
        parts.append(f"{locality_hi}, {city_hi} में साफ़-सुथरा पीजी।")
        parts.append("कमरे में बिस्तर, अलमारी और पढ़ने की मेज़ है।")
    else:
        parts.append(f"{locality_hi}, {city_hi} में {l['bhk']} BHK {PROPERTY_TYPE[l['property_type']]} किराए पर उपलब्ध है।")
        parts.append(f"घर {FURNISHING[l['furnishing']]} है और {l['area_sqft']} वर्ग फ़ुट का है।")
        if l["tenant_preference"] != "any":
            parts.append(f"मालिक की पसंद: {TENANT[l['tenant_preference']]}।")
    if l["metro_km"] is not None:
        parts.append(f"नज़दीकी मेट्रो स्टेशन {l['metro_km']} किमी दूर है।")
    parts.append(rng.choice([
        "बाज़ार और स्कूल पैदल दूरी पर हैं।",
        "आस-पास अस्पताल और बैंक हैं।",
        "शांत और हरा-भरा इलाक़ा।",
        "मुख्य सड़क से थोड़ा अंदर, इसलिए शोर कम है।",
    ]))
    return " ".join(parts)


def build(db) -> None:
    rng = random.Random(SEED)

    amenities = {}
    for i, (code, name) in enumerate(AMENITIES, start=1):
        a = Amenity(id=i, code=code, name_hi=name)
        db.add(a)
        amenities[code] = a

    loc_id = 0
    listing_id = 0
    for c_id, (slug, name_hi, name_en, state_hi, base) in enumerate(CITIES, start=1):
        city = City(id=c_id, slug=slug, name_hi=name_hi, name_en=name_en, state_hi=state_hi)
        db.add(city)
        for l_slug, l_hi, l_en, mult in LOCALITIES[slug]:
            loc_id += 1
            loc = Locality(id=loc_id, city_id=c_id, slug=l_slug, name_hi=l_hi, name_en=l_en)
            db.add(loc)
            for _ in range(10):
                listing_id += 1
                ptype = rng.choices(
                    ["flat", "builder_floor", "independent_house", "villa", "pg"],
                    weights=[50, 15, 12, 5, 18],
                )[0]
                bhk = None if ptype == "pg" else (rng.choice([3, 4]) if ptype == "villa" else rng.choices([1, 2, 3, 4], weights=[25, 40, 25, 10])[0])
                furnishing = rng.choice(["furnished", "semi", "unfurnished"])
                if ptype == "pg":
                    rent = _round(rng.uniform(0.45, 0.8) * base * mult, 500)
                    deposit = rent
                    maintenance = 0
                    area = rng.randint(12, 20) * 10
                    total_floors = rng.randint(2, 5)
                    floor = rng.randint(0, total_floors - 1)
                    tenant = "bachelors"
                    pg_for = rng.choice(["women", "men", "any"])
                    title = f"{rng.choice(PG_NAMES)} पीजी ({PG_FOR[pg_for]}), {l_hi}"
                else:
                    tmult = {"flat": 1.0, "builder_floor": 0.95, "independent_house": 1.1, "villa": 2.0}[ptype]
                    rent = _round(base * mult * BHK_MULT[bhk] * tmult * FURNISH_MULT[furnishing] * rng.uniform(0.9, 1.1))
                    if slug == "bengaluru":
                        months = rng.choice([3, 6, 10, 10])
                    elif slug == "mumbai":
                        months = rng.choice([3, 4, 6])
                    else:
                        months = rng.choice([1, 2, 2, 3])
                    deposit = rent * months
                    maintenance = _round(rng.uniform(1000, 5000)) if ptype in ("flat", "villa") else 0
                    lo, hi = AREA[bhk]
                    area = rng.randint(lo // 10, hi // 10) * 10
                    if ptype == "villa":
                        area = int(area * 1.4) // 10 * 10
                    if ptype == "flat":
                        total_floors = rng.randint(4, 22)
                        floor = rng.randint(0, total_floors)
                    elif ptype == "builder_floor":
                        total_floors = rng.randint(3, 4)
                        floor = rng.randint(0, total_floors)
                    else:
                        total_floors, floor = 2, 0
                    tenant = rng.choices(["family", "bachelors", "any"], weights=[45, 15, 40])[0]
                    pg_for = None
                    if ptype == "flat":
                        title = f"{rng.choice(SOCIETIES)} में {bhk} BHK फ़्लैट, {l_hi}"
                    elif ptype == "builder_floor":
                        title = f"{bhk} BHK बिल्डर फ़्लोर, {l_hi}"
                    elif ptype == "independent_house":
                        title = f"{bhk} BHK स्वतंत्र मकान, {l_hi}"
                    else:
                        title = f"{bhk} BHK विला, {l_hi}"
                posted_by = rng.choices(["owner", "agent", "builder"], weights=[60, 30, 10])[0]
                owner = {"owner": OWNERS, "agent": AGENTS, "builder": BUILDERS}[posted_by]
                metro = None if rng.random() < 0.15 else round(rng.uniform(0.3, 6.0), 1)
                l = dict(property_type=ptype, bhk=bhk, furnishing=furnishing, area_sqft=area,
                         tenant_preference=tenant, metro_km=metro)
                listing = Listing(
                    id=listing_id,
                    title_hi=title,
                    locality_id=loc_id,
                    property_type=ptype,
                    bhk=bhk,
                    pg_for=pg_for,
                    rent=rent,
                    deposit=deposit,
                    maintenance=maintenance,
                    area_sqft=area,
                    furnishing=furnishing,
                    floor=floor,
                    total_floors=total_floors,
                    facing=rng.choice(FACINGS),
                    tenant_preference=tenant,
                    pets_allowed=rng.random() < 0.3,
                    parking=rng.choices(["car", "bike", "none"], weights=[45, 35, 20])[0],
                    metro_km=metro,
                    available_from=date(2027, 1, 1) + timedelta(days=rng.randint(0, 80)),
                    posted_on=date(2026, 12, 27) - timedelta(days=rng.randint(0, 45)),
                    posted_by=posted_by,
                    owner_name_hi=rng.choice(owner),
                    description_hi=_description(rng, l, l_hi, name_hi),
                    image_url=rng.choice(IMAGES) + "?w=800&q=70",
                )
                codes = ["security", "cctv", "power_backup"]
                if ptype == "pg":
                    codes += ["wifi", "meals", "housekeeping", "ro_water"]
                else:
                    codes += ["lift", "gym", "pool", "gas_pipeline", "ro_water", "club_house", "park"]
                k = rng.randint(2, min(7, len(codes)))
                chosen = rng.sample(codes, k)
                if ptype in ("independent_house", "villa"):
                    chosen = [c for c in chosen if c not in ("lift", "club_house")]
                listing.amenities = [amenities[c] for c in sorted(chosen, key=lambda c: amenities[c].id)]
                db.add(listing)

    for u_id, (email, name, phone) in enumerate(DEMO_USERS, start=1):
        db.add(User(id=u_id, email=email, name=name, phone=phone,
                    password_hash=hash_password(DEMO_PASSWORD, f"seed-{u_id}")))
    db.flush()
    # demo1 starts with two shortlisted homes, so "what is in my shortlist" tasks have an answer.
    db.add(Shortlist(user_id=1, listing_id=12))
    db.add(Shortlist(user_id=1, listing_id=57))


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        build(db)
        db.commit()
    print(f"Seeded {DB_PATH}")


if __name__ == "__main__":
    main()
