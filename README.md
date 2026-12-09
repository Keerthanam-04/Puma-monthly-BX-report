# PUMA GED Buyer Experience Report Builder

Drop the month's files into one box, review, download the 23-slide PowerPoint with a month-on-month comparison.

## Repo layout
```
app.py                       <- all the code (one file)
requirements.txt             <- Python packages
packages.txt                 <- system package (Carlito font, matches Calibri)
templates/puma_master.pptx   <- master design (do not delete or rename)
baselines/                   <- optional saved snapshots (YYYY-MM.json)
.streamlit/config.toml   .gitignore   README.md
```
Delete any old files not listed here (`puma_report/`, `build_cli.py`, `tests/`, old `.py` files).

## Deploy on Streamlit Cloud
1. Push these files to GitHub (keep the folder structure, especially `templates/puma_master.pptx`).
2. share.streamlit.io -> **Create app** -> your repo -> Branch `main` -> **Main file path: `app.py`** -> Deploy.
3. After pushing changes later: **Manage app -> Reboot app**.

## Monthly use (in the app)
1. Drag **5 files** into the single upload box, in any order:
   - this month's marketplace workbook (`.xlsx`, sheets Shopee / Lazada / TikTok / CSAT & GR)
   - `Conversations.csv` (or the `chat_dashboard.zip` that contains it)
   - top-5 products by issue (`.csv`)
   - top-10 products, all channels (`.xlsx`)
   - **last month's report deck** (`.pptx`) made by this app
   The app recognises each file and shows a checklist.
2. **Analyse files** -> review the numbers and warnings -> edit the 3 recommendations -> **Build PowerPoint** -> download.
3. Keep the deck: every deck stores its full numbers inside the file (hidden), so next month it is the baseline.

Checks built in: all four files must be from the same month (the app names the sheet that is wrong);
files stay uploaded when you switch sidebar options; if the template is missing the app lets you upload it.

## Automatic monthly run (Google Drive)
Drive folder **BX- Puma monthly report**: put each month's 4 files in a folder named `<Month> Month`
(e.g. `December Month`). On days 2-5 of each month a scheduled task builds the deck from the previous month's folder,
saves it in that folder and emails it. The `_app (do not edit)` folder holds the code it uses.
Run without the web page: `python app.py build --in <month folder> --prev <last month folder> --out deck.pptx`

## Team demo (5 minutes)
Files: November's 4 files + `PUMA_GED_Buyer_Experience_Report_October_2026.pptx` (October deck with stored numbers).
1. Open the app. Point out the single upload box and the sidebar ("Last month's report deck" is the default).
2. Drag all 5 files in at once. Show the checklist: each file is recognised, October deck = baseline.
3. **Analyse files**: heading shows "November 2026 vs October 2026"; show the headline metrics, warnings and channel table.
4. Edit one recommendation live, then **Build PowerPoint** and download.
5. Open the deck: cover highlights, slide 3 (Oct vs Nov bars), slide 21 scorecard, slide 22 recommendations.
6. Close with the automation: next month only the 4 new files go into the Drive folder; the report arrives by email.

Settings (FX rates, keyword lists, colours) are in the CONFIG section at the top of `app.py`.
