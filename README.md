# Carbon Footprint Dashboard

A web application that estimates a household's carbon footprint from what it actually
consumes — and refuses to hand back a single number.

The usual carbon calculator gives you "4.2 tonnes" and walks away. That precision is
fake: the same 300 kWh of electricity is somewhere between 100 and 165 kg of CO₂e
depending on which grid factor you use and which year it came from. This project shows
the formula, the source of every factor and the range it implies, so the number can be
argued with instead of trusted.

![tests](https://github.com/noura-st/karbon-dashboard/actions/workflows/tests.yml/badge.svg)

## What it does

| | |
|---|---|
| Consumption entry | Six categories: electricity, natural gas, car, public transport, flights, meat meals |
| Explainable estimate | `quantity × factor = kg CO₂e` is displayed for every line, not just the total |
| Uncertainty range | Lower and upper bound derived from each factor's own min/max values |
| Reference comparison | Turkey average, world average, 1.5 °C target |
| What-if scenario | Try changes without saving them, see the difference in kg and % |
| Rule-based suggestions | Every suggestion is generated from a formula, not from a model |
| History and trend | Records stored in SQLite, change over time plotted |
| CSV export | Excel-compatible download (`;` separator) |
| The page's own footprint | Static assets' carbon cost, shown live in the footer |

## Quick start

```bash
git clone https://github.com/noura-st/karbon-dashboard.git
cd karbon-dashboard
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000`.

> Use `python -m uvicorn` rather than plain `uvicorn`: on Windows, Smart App Control
> blocks the unsigned `uvicorn.exe`.

## Mobile (PWA)

The same codebase runs in two shapes:

- **Web** — any desktop browser.
- **Mobile** — responsive layout plus a web app manifest and service worker, so it
  can be added to a phone home screen and opened offline (the shell is cached;
  API calls stay live and are never cached).

```powershell
python tools/make_icons.py   # regenerate app/static/icons/ once
```

The service worker is served from `/sw.js` (not `/static/sw.js`) with a
`Service-Worker-Allowed: /` header so it can control the whole site.

Note: browsers only enable the install prompt over `localhost` or HTTPS. For a
demo on the same Wi-Fi, `--host 0.0.0.0` is enough to open the page on a phone;
for phones on mobile data, put an HTTPS tunnel or a host in front of it.

## Tests

```bash
python -m pytest -q
python -m app.services.footprint
```

61 tests covering calculation accuracy, uncertainty bounds, SVG slice counts, scenario
arithmetic, suggestion rules, real HTTP flows (404/422 paths), CSV output and the
static-asset carbon budget. Integration tests use a temporary database and never touch
real data.

## Architecture

```
app/
  main.py              FastAPI setup, /static, error handler
  config.py            Paths and title
  db.py                SQLite: entries table, CRUD
  routers/pages.py     HTML pages
  routers/api.py       JSON endpoints
  services/
    calculations.py    Pure calculation engine (knows nothing about HTTP)
    insights.py        Scenario + target gap + suggestion rules
    charts.py          SVG generation (server-side)
    footprint.py       The page's own carbon measurement
    entries.py         Entry flow: validate → calculate → write
  templates/           Jinja2: index, history, error
  static/              style.css, app.js (no libraries)
data/
  factors.json         Emission factors + source + uncertainty
  benchmarks.json      Reference values + source
tests/                 pytest
```

Dependencies point one way: `router → service → db`. The service layer knows nothing
about the database, the database layer knows nothing about HTML — which is why the
calculation engine and the chart generator can be tested without starting a server.

## Explainability

1. **The formula, with numbers** — `300 kWh × 0.443 = 132.9 kg`
2. **Source and year** — every factor carries its citation in `data/factors.json`
3. **The range** — lower and upper bound from the factor's own min/max

Factors live in data, not in code. When the IEA publishes a new value, no code changes;
a factor without a source is rejected by a test.

## Sustainable by construction

- No chart library: charts are plain SVG generated on the server (~17.5 KB of static
  assets instead of ~200 KB for Chart.js)
- No CDN, no web font, no analytics, no third-party requests
- Measured with the Sustainable Web Design model (`1 GB ≈ 0.81 kWh`) times the grid
  factor (`0.443 kg CO₂e/kWh`) → **one visit ≈ 6.33 mg CO₂e**
- `tests/test_footprint.py` enforces a 150 KB asset budget; adding a heavy dependency
  turns CI red

## Limitations

- Factors are annual averages, not hourly or marginal grid intensity
- Reference values are fossil CO₂; the app produces consumption-based CO₂e, so the
  comparison is order-of-magnitude only
- Radiative forcing index (RFI) is not included for flights
- No authentication — designed for single-user, local use

## Sources

- IEA, *Emissions Factors 2023* — grid electricity
- UK DESNZ/DEFRA, *Conversion factors 2024* — fuels and transport
- Poore & Nemecek (2018), *Science* — food (DOI: 10.1126/science.aaq0216)
- IPCC AR6 WG3 (2022) — 1.5 °C target
- Global Carbon Budget 2023 / Our World in Data — per-capita emissions
- Sustainable Web Design Model v4 — page energy estimate

## License

MIT
