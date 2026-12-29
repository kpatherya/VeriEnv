# GharKhoj (घरखोज): a Hindi-native rental-listings site

The first culturally native site for the multilingual VeriEnv benchmark, and the template
for student-built sites. GharKhoj is a **fictional** brand: the layout follows reference
screenshots of real Indian rental portals, but the name, logo and data are invented, so
the site can't be mistaken for a real service.

## What makes it native, not translated

- Hindi interface and Hindi data (titles, owner names, descriptions), written for Hindi readers.
- Indian rental concepts an agent has to understand: BHK, PG rooms for women or men,
  builder floors, security deposits counted in months of rent (10 months is common in
  Bengaluru), maintenance charges, the owner's tenant preference (families or bachelors),
  which direction the home faces, distance to the metro, and rupee amounts written with
  Indian digit grouping (₹12,50,000) and in lakh.
- Places that trip up literal matching: two different Indira Nagars (इंदिरानगर in Bengaluru,
  इंदिरा नगर in Lucknow), and spellings with and without a nukta (व्हाइटफ़ील्ड / व्हाइटफील्ड),
  which search treats as the same.

## Determinism (lesson from the weather site)

Everything an agent can be asked about is stored in the seeded database. Nothing depends
on today's date or a live API, and the seed uses a fixed `random.Random` with hand-written
Hindi lists (no Faker), so `python -m app.seed` produces the same data on every machine.

## Layout

| Path | What |
|---|---|
| `backend/app/` | FastAPI app (`main.py`), models, deterministic seed, Hindi labels |
| `backend/tests/` | API + SDK tests on a throwaway database |
| `sdk/gharkhoj_sdk/` | Python SDK, used to compute every task's gold answer |
| `frontend/` | Hindi Next.js frontend (next step, built from reference screenshots) |
| `ports.json` | frontend 12600, backend 12601 |

## Run

```bash
cd websites/gharkhoj
python -m pip install -r backend/requirements.txt
bash start_servers.sh          # backend at http://127.0.0.1:12601 (docs at /docs)
bash reset_servers.sh          # stop and restore the seeded database
cd backend && python -m unittest discover -s tests
```

Demo accounts: `demo1@gharkhoj.test` to `demo5@gharkhoj.test`, password `Ghar@2027`.
`demo1` starts with two homes in its shortlist.

## Data at a glance

6 cities × 4 localities × 10 listings = 240 listings: 122 flats, 43 PG rooms, 34 builder
floors, 30 independent houses, 11 villas. Cities: दिल्ली, मुंबई, बेंगलुरु, पुणे, लखनऊ, जयपुर.

## Reference screenshots

Put reference screenshots in `websites/gharkhoj/reference/`. That folder is gitignored:
screenshots of real sites stay on your machine and are not committed to the public fork.
