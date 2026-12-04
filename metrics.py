"""Turns the four monthly files into one JSON-serialisable 'snapshot' of the month."""
import json
import re
from collections import Counter

import pandas as pd

from . import config as C
from .parsing import find_col, is_hash_name, to_minutes, to_number, wmean

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]


def month_label(ym):
    y, m = ym.split("-")
    return f"{MONTH_NAMES[int(m) - 1]} {y}"


# ----------------------------------------------------------------- MP workbook
def _sheet(sheets, key):
    for name, df in sheets.items():
        if name.strip().lower().startswith(key):
            return df
    return None


def _num_col(df, *names):
    c = find_col(df, *names)
    return pd.to_numeric(df[c], errors="coerce") if c else pd.Series([None] * len(df), index=df.index, dtype=float)


def compute_mp(mp_file, fx, warnings):
    sheets = pd.read_excel(mp_file, sheet_name=None)
    sh, lz, tk = _sheet(sheets, "shopee"), _sheet(sheets, "lazada"), _sheet(sheets, "tiktok")
    cg = next((df for n, df in sheets.items() if "csat" in n.lower()), None)
    for name, df in (("Shopee", sh), ("Lazada", lz), ("TikTok", tk)):
        if df is None:
            raise ValueError(f"The marketplace workbook has no '{name}' sheet.")

    ch = {}

    def put(label, **kw):
        ch.setdefault(label, {}).update(kw)

    # Shopee: Chat Enquired / Responded Chats / Avg. Response Time (time-of-day)
    for country, g in sh.groupby(find_col(sh, "Country")):
        if ("Shopee", country) not in C.CHANNELS:
            continue
        conv = _num_col(g, "Chat Enquired")
        resp = _num_col(g, "Responded Chats")
        rt = [to_minutes(v) for v in g[find_col(g, "Avg. Response Time")]]
        put(f"Shopee {country}", conversations=float(conv.sum()), responded=float(resp.sum()),
            avg_rt_min=wmean(rt, conv.tolist()),
            orders=float(_num_col(g, "Guided Orders").sum()),
            revenue_local=float(_num_col(g, "Guided Revenue").sum()))

    # Lazada: Received Conversations / Responded Conversations / Average Response Time
    for country, g in lz.groupby(find_col(lz, "Country")):
        if ("Lazada", country) not in C.CHANNELS:
            continue
        conv = _num_col(g, "Received Conversations")
        resp = _num_col(g, "Responded Conversations")
        rt = [to_minutes(v) for v in g[find_col(g, "Average Response Time")]]
        put(f"Lazada {country}", conversations=float(conv.sum()), responded=float(resp.sum()),
            avg_rt_min=wmean(rt, conv.tolist()),
            orders=float(_num_col(g, "Guided Orders").sum()),
            revenue_local=float(_num_col(g, "Guided Revenue").sum()))

    # TikTok: Assigned chats / Non-responded chats / Avg. first response time ('658.3min')
    tcountry = find_col(tk, "Country")
    g = tk[tk[tcountry] == "MY"] if tcountry else tk
    conv = _num_col(g, "Assigned chats")
    nonresp = _num_col(g, "Non-responded chats").fillna(0)
    rt = [to_minutes(v) for v in g[find_col(g, "Avg. first response time")]]
    put("TikTok MY", conversations=float(conv.sum()), responded=float(conv.sum() - nonresp.sum()),
        avg_rt_min=wmean(rt, conv.tolist()), orders=None, revenue_local=None)

    # Marketplace CSAT + guided revenue sheet ("CSAT& GR")
    if cg is not None:
        cc, cch, ccs, cgr = (find_col(cg, "Country"), find_col(cg, "Channel"),
                             find_col(cg, "CSAT"), find_col(cg, "Guided Revenue"))
        for _, r in cg.iterrows():
            plat = str(r[cch]).strip().title().replace("Tiktok", "TikTok") if cch else ""
            label = f"{plat} {r[cc]}"
            if label not in ch:
                continue
            v = to_number(r[ccs]) if ccs else None
            if v is not None:
                v = v * 100 if v <= 1 else v
            ch[label]["csat"] = v
            gr = to_number(r[cgr]) if cgr else None
            if gr is not None:
                ch[label]["revenue_local"] = gr
    else:
        warnings.append("No 'CSAT & GR' sheet found: marketplace CSAT and guided revenue totals fall back to daily sums.")

    for label, d in ch.items():
        conv = d.get("conversations") or 0
        d["response_rate"] = (d["responded"] / conv * 100) if conv else None
        country = label.split()[1]
        if label.startswith("TikTok"):
            d["revenue_usd"] = d.get("revenue_local")  # supplied in USD
        else:
            rate = fx.get(C.CURRENCY[country], 1.0)
            d["revenue_usd"] = d["revenue_local"] * rate if d.get("revenue_local") is not None else None
        d["currency"] = "USD" if label.startswith("TikTok") else C.CURRENCY[country]
        if d.get("csat") == 0:
            warnings.append(f"{label}: CSAT is 0.0% in the workbook. Treated as 'no ratings' and left out of the platform average. Please confirm.")
            d["csat"] = None
    for label in C.CHANNEL_LABELS:
        if label not in ch:
            warnings.append(f"{label}: no rows found in the marketplace workbook.")
    return ch


# --------------------------------------------------------------- Conversations
def _message_text(s):
    """SUMMARY cells hold JSON-in-JSON ('{"text": ...}' / '{"txt": ...}'). Return the message text."""
    if not isinstance(s, str):
        return ""
    try:
        v = json.loads(s)
        if isinstance(v, str):
            v = json.loads(v)
        if isinstance(v, dict):
            return str(v.get("text") or v.get("txt") or "")
    except Exception:
        pass
    m = re.search(r'(?:text|txt)\\*"\s*:\s*\\*"(.*)', s)
    return m.group(1) if m else ""


def compute_conversations(conv_file, warnings):
    df = pd.read_csv(conv_file, low_memory=False)
    need = ["PLATFORM", "COUNTRY", "ISSUE_TYPE", "SENTIMENT"]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f"Conversations.csv is missing column(s): {', '.join(missing)}")
    df["channel"] = df["PLATFORM"].astype(str) + " " + df["COUNTRY"].astype(str)
    out_of_scope = ~df["channel"].isin(C.CHANNEL_LABELS)
    if out_of_scope.any():
        counts = df.loc[out_of_scope, "channel"].value_counts().to_dict()
        warnings.append("Conversations outside the 7 reporting channels were excluded: "
                        + ", ".join(f"{k} ({v:,})" for k, v in counts.items()) + ".")
    site_map = df[~out_of_scope].groupby("SITE_NICK_NAME_ID")["channel"].agg(lambda s: s.mode().iat[0]).to_dict() \
        if "SITE_NICK_NAME_ID" in df.columns else {}
    d = df[~out_of_scope].copy()

    # month
    ym = None
    if "DATE" in d.columns:
        per = pd.to_datetime(d["DATE"], errors="coerce").dt.to_period("M").dropna()
        if len(per):
            ym = str(per.mode().iat[0])

    out = {"tagged_total": int(d["ISSUE_TYPE"].notna().sum()), "conv_rows": int(len(d))}

    # categories (Return + Refund combined, etc.)
    cat = d["ISSUE_TYPE"].dropna().map(lambda x: C.CATEGORY_MAP.get(x, x)).value_counts()
    out["categories"] = {k: int(v) for k, v in cat.items()}

    # top 3 enquiry types per channel (Return / Refund kept separate)
    te = {}
    for label, g in d.groupby("channel"):
        vc = g["ISSUE_TYPE"].dropna().map(lambda x: C.ENQUIRY_MAP.get(x, x)).value_counts()
        te[label] = {"top": [[k, int(v)] for k, v in vc.head(3).items()], "total": int(vc.sum())}
    out["top_enquiries"] = te

    # sentiment
    s = d["SENTIMENT"].fillna("Neutral")
    out["sentiment"] = {"total": int(len(d)), "positive": int((s == "Positive").sum()),
                        "negative": int((s == "Negative").sum()), "neutral": int((s == "Neutral").sum())}
    out["sentiment_by_channel"] = {
        label: {"pos": int((g["SENTIMENT"] == "Positive").sum()),
                "neg": int((g["SENTIMENT"] == "Negative").sum()), "total": int(len(g))}
        for label, g in d.groupby("channel")}
    drivers = {}
    for issue, g in d.groupby("ISSUE_TYPE"):
        drivers[issue] = {"neg": int((g["SENTIMENT"] == "Negative").sum()), "total": int(len(g))}
    out["negative_drivers"] = drivers

    # stock / availability + gifting (buyer message text)
    text = d["SUMMARY"].map(_message_text) if "SUMMARY" in d.columns else pd.Series([""] * len(d), index=d.index)
    stock = text.str.contains(C.STOCK_REGEX, case=False, regex=True, na=False)
    restock = text.str.contains(C.RESTOCK_REGEX, case=False, regex=True, na=False)
    gift = text.str.contains(C.GIFT_REGEX, case=False, regex=True, na=False)
    out["gift_enquiries"] = int(gift.sum())
    sd = d[stock]
    lines = Counter()
    prods = Counter()
    if "PRODUCT_NAME" in sd.columns:
        for name in sd["PRODUCT_NAME"].dropna():
            for p in [x.strip() for x in str(name).split(",")]:
                if not p or is_hash_name(p):
                    continue
                prods[p] += 1
                for rx, line in C.PRODUCT_LINES:
                    if re.search(rx, p, re.I):
                        lines[line] += 1
                        break
    out["stock"] = {
        "mentions": int(stock.sum()), "restock": int((stock & restock).sum()),
        "by_channel": {k: int(v) for k, v in sd["channel"].value_counts().items()},
        "lines": [[k, int(v)] for k, v in lines.most_common(3)],
        "products": [[k, int(v)] for k, v in prods.most_common(8)],
    }

    # AI CSAT (only when the export carries the score)
    ai = {}
    col = find_col(d, "CSAT_PROXY", "AI_CSAT", "CSAT_SCORE")
    if col:
        for label, g in d.groupby("channel"):
            v = pd.to_numeric(g[col], errors="coerce").dropna()
            if len(v):
                ai[label] = float(v.mean() / 5 * 100)
    else:
        warnings.append("Conversations.csv has no CSAT_PROXY column, so the AI CSAT chart is left out. Add the column to bring it back.")
    out["ai_csat"] = ai
    return d, site_map, ym, out


# ----------------------------------------------------------------- Products
def compute_top_products(top10_file, site_map, warnings):
    t = pd.read_excel(top10_file)
    cid, cname = find_col(t, "CHANNEL_ID"), find_col(t, "CHANNEL_NAME")
    pn, cnt = find_col(t, "PRODUCT_NAME"), find_col(t, "ENQUIRY_COUNT")
    res = {l: [] for l in C.CHANNEL_LABELS}
    for _, r in t.iterrows():
        label = site_map.get(r[cid]) if cid else None
        if label is None and cid:  # fall back to site-id prefix + CHANNEL_NAME
            plat = str(r[cid]).split("-")[0].title().replace("Tiktok", "TikTok")
            guess = f"{plat} {str(r[cname]).split('_')[-1]}" if cname else ""
            label = guess if guess in res else None
        if label in res and not is_hash_name(str(r[pn])):
            res[label].append([str(r[pn]).strip(), int(r[cnt])])
    for label in res:
        res[label] = sorted(res[label], key=lambda x: -x[1])[:10]
        if not res[label]:
            warnings.append(f"{label}: no product enquiry rows in the Top-10 file (slide will say data not available).")
    return res


def _tokens(name):
    """Stemmed word set used to match product names across files (colour / [NEW] / plural differences)."""
    n = re.sub(r"\[.*?\]|\(.*?\)", " ", str(name).lower())
    toks = re.findall(r"[a-z0-9]+", n)
    stop = {"puma", "unisex", "men", "mens", "women", "womens", "and", "the"}
    return {t[:-1] if len(t) > 3 and t.endswith("s") else t for t in toks if t not in stop}


def compute_issue_products(top5_file, d, warnings):
    t = pd.read_csv(top5_file)
    ic, pc, nc = (find_col(t, "Issue Type"), find_col(t, "Product Name"), find_col(t, "Enquiry Count"))
    d = d.copy()
    d["_tok"] = d["PRODUCT_NAME"].map(lambda x: _tokens(x) if isinstance(x, str) else set())
    out, dropped = {}, 0
    for issue in ["Refund", "Return", "Cancellation"]:
        g = t[t[ic] == issue]
        rows_issue = d[d["ISSUE_TYPE"] == issue]
        items = []
        for _, r in g.sort_values(nc, ascending=False).iterrows():
            name = str(r[pc]).strip()
            if is_hash_name(name):
                dropped += 1
                continue
            tk = _tokens(name)
            hit = rows_issue[rows_issue["_tok"].map(lambda s: bool(tk) and tk <= s)]
            chans = [k for k, _ in Counter(hit["channel"]).most_common()]
            items.append({"name": name, "count": int(r[nc]), "channels": chans})
        out[issue] = {"total": int(len(rows_issue)), "items": items[:4]}
    if dropped:
        warnings.append(f"{dropped} un-named product id(s) in the issue file were left off slide 16 (named products only).")
    return out


# -------------------------------------------------------------------- Snapshot
def compute_snapshot(mp_file, conv_file, top5_file, top10_file, fx=None, ym_override=None):
    fx = {**C.DEFAULT_FX, **(fx or {})}
    warnings = []
    channels = compute_mp(mp_file, fx, warnings)
    d, site_map, ym, conv = compute_conversations(conv_file, warnings)
    ym = ym_override or ym
    if not ym:
        raise ValueError("Could not work out the report month from Conversations.csv (DATE column).")

    tot_conv = sum(c["conversations"] for c in channels.values())
    tot_resp = sum(c["responded"] for c in channels.values())
    rt = wmean([c.get("avg_rt_min") for c in channels.values()], [c["conversations"] for c in channels.values()])
    rev = sum(c["revenue_usd"] or 0 for c in channels.values())

    def plat_csat(p):
        v = [c["csat"] for k, c in channels.items() if k.startswith(p) and c.get("csat") is not None]
        return sum(v) / len(v) if v else None

    totals = {
        "conversations": tot_conv, "response_rate": tot_resp / tot_conv * 100 if tot_conv else None,
        "avg_rt_min": rt, "revenue_usd": rev,
        "revenue_shopee": sum(c["revenue_usd"] or 0 for k, c in channels.items() if k.startswith("Shopee")),
        "revenue_lazada": sum(c["revenue_usd"] or 0 for k, c in channels.items() if k.startswith("Lazada")),
        "revenue_tiktok": sum(c["revenue_usd"] or 0 for k, c in channels.items() if k.startswith("TikTok")),
        "orders_shopee": sum(c["orders"] or 0 for k, c in channels.items() if k.startswith("Shopee")),
        "orders_lazada": sum(c["orders"] or 0 for k, c in channels.items() if k.startswith("Lazada")),
        "csat_shopee": plat_csat("Shopee"), "csat_lazada": plat_csat("Lazada"), "csat_tiktok": plat_csat("TikTok"),
    }
    for label, v in conv["ai_csat"].items():
        channels[label]["ai_csat"] = v
    snap = {
        "month": ym, "label": month_label(ym), "channels": channels, "totals": totals,
        "fx": fx, "top_products": compute_top_products(top10_file, site_map, warnings),
        "issue_products": compute_issue_products(top5_file, d, warnings),
        "warnings": warnings, "complete": True,
    }
    snap.update({k: v for k, v in conv.items() if k != "ai_csat"})
    return snap


def snapshot_to_json(snap):
    return json.dumps(snap, indent=2, ensure_ascii=False, default=float)
