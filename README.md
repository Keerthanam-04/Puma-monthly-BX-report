# PUMA GED Buyer Experience Report Builder

Streamlit app that turns the month's four exports into the 23-slide PUMA GED Buyer Experience Report (PPTX),
laid out like the November 2026 deck and with month-on-month comparison on every slide.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)
1. Push this repo to GitHub **with the folder structure below** (client data is git-ignored).
2. share.streamlit.io -> New app -> repo, branch `main`, main file `app.py`.
3. `packages.txt` installs the Carlito font so charts match Calibri.

```
app.py   build_cli.py   requirements.txt   packages.txt   README.md
.streamlit/config.toml
baselines/2026-10.json
puma_report/  __init__.py config.py parsing.py metrics.py baseline.py narrative.py charts.py deck.py
tests/test_parsing.py
```

## Monthly workflow
1. Upload the four files:
   | # | File | Used for |
   |---|------|----------|
   | 1 | Marketplace workbook `.xlsx` (sheets `Shopee`, `Lazada`, `TikTok`, `CSAT& GR`) | volume, response rate/time, peak day, marketplace CSAT, guided revenue and orders |
   | 2 | `Conversations.csv` | categories, sentiment, negative drivers, stock / restock / gifting, AI CSAT |
   | 3 | Top 5 products by issue `.csv` | Return/Refund products slide |
   | 4 | Top 10 products, all channels `.xlsx` | product slides per marketplace |
2. Baseline = last month. Default is `baselines/<last month>.json` in the repo (October 2026 is included).
3. **Analyse files**, read the warnings, edit the three recommendations, **Build PowerPoint**.
4. Download the deck **and the snapshot JSON**. Commit the JSON to `baselines/` (or upload it next month) so the next report has a full comparison.

## Baseline options
| Source | Comparison you get |
|--------|--------------------|
| `baselines/*.json` (repo) or a snapshot JSON saved by this app | full, every slide |
| Previous month's 4 raw files | full |
| Previous month's PPTX | partial. Charts in a deck are pictures, so per-channel volume, response time, CSAT and revenue cannot be read back from it |

## How the numbers are built (matches the November 2026 deck)
- **Channels:** Shopee PH/MY/SG, Lazada PH/MY/SG, TikTok MY. Other rows (e.g. TikTok SG) are excluded and flagged.
- **Response rate:** responded / received (TikTok: 1 - non-responded / assigned).
- **Avg response time:** per channel = simple mean of the daily values; overall = conversation-weighted mean of the channel values.
- **Platform CSAT:** conversation-weighted over channels with ratings (a 0% channel is shown as reported but left out of the average).
- **AI CSAT:** the export's `CSAT_PROXY` (1-5) if present, otherwise derived: `score = 3 + resolved share + 0.875 x positive share`, shown as %.
- **Peak day:** highest daily total conversations (handles the day/month-swapped Shopee dates).
- **Guided revenue:** local currency x FX (sidebar); TikTok MY is already USD. Conversion = guided orders per 100 conversations.
- **Categories:** tagged chats on the 7 channels; Refund + Return combined as Return/Refund on the enquiry and driver slides.
- **Un-named products** (32-character ids) are left off client slides and counted in the note.
- **Stock / restock / gifting:** keyword match on buyer messages (`config.py`: `STOCK_REGEX`, `RESTOCK_REGEX`, `GIFT_REGEX`). Indicative: counts depend on the keyword list, so tune it and keep it fixed month to month.
- Commentary and every "Note:" box are rule-based (`narrative.py`). Read them before sending.

## CLI
`python build_cli.py MP.xlsx Conversations.csv top5.csv top10.xlsx baselines/2026-10.json out.pptx`
