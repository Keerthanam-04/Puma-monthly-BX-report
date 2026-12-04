# PUMA GED Buyer Experience Report Builder

Streamlit app that turns the month's four exports into the 22-slide PUMA GED Buyer Experience Report (PPTX), with month-on-month comparison.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)
1. Push this repo to GitHub (client data is git-ignored).
2. share.streamlit.io -> New app -> pick the repo, main file `app.py`.
3. `packages.txt` installs the Carlito font so charts match Calibri.

## Monthly workflow
1. Upload the four files:
   | # | File | Used for |
   |---|------|----------|
   | 1 | Marketplace workbook `.xlsx` (sheets `Shopee`, `Lazada`, `TikTok`, `CSAT& GR`) | volume, response rate/time, marketplace CSAT, guided revenue |
   | 2 | `Conversations.csv` | categories, sentiment, negative drivers, stock/gift mentions |
   | 3 | Top 5 products by issue `.csv` | Return / Refund / Cancellation slide |
   | 4 | Top 10 products, all channels `.xlsx` | product slides per marketplace |
2. Pick the previous-month baseline in the sidebar (see below) and check the FX rates.
3. **Analyse files**, review warnings, edit the three recommendations, **Build PowerPoint**.
4. Download the deck **and the snapshot JSON**. Next month, upload that JSON as the baseline.

## Baseline options
| Source | What you get |
|--------|--------------|
| Snapshot JSON (saved by this app) | full comparison on every slide |
| Previous month's 4 raw files | full comparison |
| Previous month's PPTX | totals, categories, sentiment, stock and negative drivers only. Per-channel volume, response time, CSAT and revenue are charts (pictures) in the deck, so they cannot be read back. Those charts show the current month only |
| `baselines/*.json` in the repo | same as JSON. `2026-10.json` was extracted from the October deck |

## How the numbers are built
- **Channels:** Shopee PH/MY/SG, Lazada PH/MY/SG, TikTok MY. Other rows (e.g. TikTok SG) are excluded and flagged.
- **Response rate:** responded / received (TikTok: 1 - non-responded / assigned). **Avg response time:** conversation-weighted.
- **Platform CSAT:** simple mean of that platform's channel CSAT. A CSAT of 0% is treated as "no ratings".
- **Guided revenue:** local currency x FX (sidebar); TikTok MY is already USD.
- **Categories:** Refund + Return combined as "Return & Refund"; Delay shown as "Shipment / Delay".
- **Stock / gift mentions:** keyword match on buyer message text (`puma_report/config.py`). Treat as indicative.
- **AI CSAT:** only if `Conversations.csv` has a `CSAT_PROXY` column (1-5); otherwise that chart is left out.
- **Un-named products** (32-character ids) are dropped from client-facing slides.
- Commentary and "Note:" call-outs are rule-based (`narrative.py`), please read them before sending.

## Layout
```
app.py                 Streamlit UI
build_cli.py           same engine from the command line
puma_report/
  config.py            channels, colours, FX defaults, keyword lists
  parsing.py           cell parsers (times, money, hashes)
  metrics.py           files -> snapshot dict
  baseline.py          previous-month snapshot (JSON / PPTX)
  narrative.py         deltas, commentary, notes, draft recommendations
  charts.py            matplotlib charts
  deck.py              python-pptx slide builder
baselines/             saved snapshots
tests/                 pytest
```
CLI: `python build_cli.py MP.xlsx Conversations.csv top5.csv top10.xlsx prev.pptx|snapshot.json out.pptx`
