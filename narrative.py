"""All the wording: deltas, commentary lines, 'Note:' call-outs and draft recommendations.

Everything is plain rule-based text built from the two snapshots, so it can be reviewed and edited.
Tone follows the client brief: positive framing, no firm commitments ("we will work to ..." not "we will fix").
"""
from . import config as C

MINUS = "\u2212"


def _s(v, nd=1, sign=True):
    if v is None:
        return "n/a"
    t = f"{abs(v):,.{nd}f}"
    if float(t.replace(",", "")) == 0:  # avoid "-0.0"
        return t
    return (("+" if v >= 0 else MINUS) if sign else ("" if v >= 0 else MINUS)) + t


def pct(cur, prev):
    return None if cur is None or not prev else (cur - prev) / prev * 100


def pp(cur, prev):
    return None if cur is None or prev is None else cur - prev


def n(v):
    return "n/a" if v is None else f"{v:,.0f}"


def money(v):
    if v is None:
        return "n/a"
    return f"${v / 1e6:,.2f}M" if v >= 1e6 else (f"${v / 1e3:,.1f}K" if v >= 1e3 else f"${v:,.0f}")


def colour(delta, good_when="up"):
    if delta is None or abs(delta) < 1e-9:
        return C.MUTED
    up = delta > 0
    return C.GREEN if (up == (good_when == "up")) else C.RED


def _ch(snap, label, key):
    return (snap or {}).get("channels", {}).get(label, {}).get(key)


def _tot(snap, key):
    return (snap or {}).get("totals", {}).get(key)


class Story:
    """cur / prev snapshots -> every number and sentence the deck needs."""

    def __init__(self, cur, prev):
        self.cur, self.prev = cur, prev or {}
        self.m, self.pm = cur["label"].split()[0], (prev or {}).get("label", "").split()[0] if prev else ""
        self.has_prev = bool(prev)

    # ------------------------------------------------------------ helpers
    def c(self, label, key):
        return _ch(self.cur, label, key)

    def p(self, label, key):
        return _ch(self.prev, label, key)

    def ct(self, key):
        return _tot(self.cur, key)

    def pt(self, key):
        return _tot(self.prev, key)

    def series(self, key, which="cur"):
        f = self.c if which == "cur" else self.p
        return {l: f(l, key) for l in C.CHANNEL_LABELS}

    def pos_share(self, snap, label=None):
        if label is None:
            s = (snap or {}).get("sentiment") or {}
            return s["positive"] / s["total"] * 100 if s.get("total") and s.get("positive") is not None else None
        s = ((snap or {}).get("sentiment_by_channel") or {}).get(label)
        return s["pos"] / s["total"] * 100 if s and s.get("total") else None

    # ------------------------------------------------------------ headline deltas
    def d_conv(self): return pct(self.ct("conversations"), self.pt("conversations"))
    def d_rr(self): return pp(self.ct("response_rate"), self.pt("response_rate"))
    def d_rt(self): return pct(self.ct("avg_rt_min"), self.pt("avg_rt_min"))
    def d_rev(self): return pct(self.ct("revenue_usd"), self.pt("revenue_usd"))

    def top_channel(self):
        conv = {l: self.c(l, "conversations") or 0 for l in C.CHANNEL_LABELS}
        best = max(conv, key=conv.get)
        pconv = {l: self.p(l, "conversations") for l in C.CHANNEL_LABELS}
        pbest = max((l for l in pconv if pconv[l] is not None), key=lambda l: pconv[l], default=None)
        # previous deck only knows its own #1 channel's volume: treat that as the previous #1
        if pbest is None:
            known = [l for l in C.CHANNEL_LABELS if self.p(l, "conversations") is not None]
            pbest = known[0] if known else None
        return best, conv[best], pbest

    # ------------------------------------------------------------ cover cards
    def cover_cards(self):
        P = self.pm
        t = self.cur["totals"]
        out = []
        d = self.d_conv()
        out.append((f"{t['conversations']:,.0f}", "Total Conversations",
                    f"{_s(d)}% MoM ({n(self.pt('conversations'))} \u2192 {n(t['conversations'])})" if d is not None else "All 7 marketplaces",
                    colour(d)))
        d = self.d_rr()
        out.append((f"{t['response_rate']:.2f}%", "Chat Response Rate",
                    f"{_s(d, 2)}pp MoM ({self.pt('response_rate'):.2f}% \u2192 {t['response_rate']:.2f}%)" if d is not None else "Responded / received",
                    colour(d)))
        d = self.d_rt()
        out.append((f"{t['avg_rt_min']:.1f} min", "Avg Response Time",
                    f"{_s(d)}% MoM (vs {self.pt('avg_rt_min'):.1f} min)" if d is not None else "Conversation-weighted",
                    colour(d, "down")))
        s = self.cur.get("sentiment", {})
        ps = self.pos_share(self.prev)
        cs = self.pos_share(self.cur)
        out.append((f"{cs:.1f}%", "Positive Sentiment",
                    f"{s['positive']:,} of {s['total']:,} chats" + (f" ({P}: {ps:.1f}%)" if ps is not None else ""),
                    colour(pp(cs, ps))))
        d = self.d_rev()
        out.append((money(t["revenue_usd"]), "Guided Revenue (all 3 platforms)",
                    f"{_s(d)}% MoM vs {money(self.pt('revenue_usd'))}" if d is not None else "Chat-guided, USD", colour(d)))
        best, bn, pbest = self.top_channel()
        out.append((best, f"Top Channel \u2014 {bn:,.0f} chats",
                    ("Same #1 as " + P) if pbest == best else (f"{P}: {pbest}" if pbest else "Highest chat volume"), C.MUTED))
        return out

    # ------------------------------------------------------------ commentary
    def volume_text(self):
        t = self.ct("conversations")
        rr_low = [l for l in C.CHANNEL_LABELS if (self.c(l, "response_rate") or 100) < 99.5]
        rr = ("Every channel held a response rate above 99.5%." if not rr_low else
              f"Response rate stayed above 99.5% on {7 - len(rr_low)} of 7 channels; "
              + ", ".join(f"{l} ({self.c(l, 'response_rate'):.2f}%)" for l in rr_low) + " had room to improve.")
        known = {l: pct(self.c(l, "conversations"), self.p(l, "conversations")) for l in C.CHANNEL_LABELS}
        known = {k: v for k, v in known.items() if v is not None}
        d = self.d_conv()
        if d is None:
            best, bn, _ = self.top_channel()
            return f"Conversations totalled {t:,.0f} across 7 marketplaces, led by {best} ({bn:,.0f}). {rr}"
        up = sorted([(l, v) for l, v in known.items() if v > 0], key=lambda x: -x[1])[:3]
        dn = [(l, v) for l, v in known.items() if v < 0]
        s = f"Conversations {'rose' if d >= 0 else 'eased'} {_s(d)}% MoM"
        if up:
            s += ", led by " + ", ".join(f"{l} ({_s(v)}%)" for l, v in up)
        s += ". "
        if dn:
            s += ", ".join(f"{l} ({_s(v)}%)" for l, v in dn) + (" were lower. " if len(dn) > 1 else " was lower. ")
        return s + rr

    def rt_text(self):
        t, p = self.ct("avg_rt_min"), self.pt("avg_rt_min")
        fast = sorted([(l, self.c(l, "avg_rt_min")) for l in C.CHANNEL_LABELS if self.c(l, "avg_rt_min") is not None], key=lambda x: x[1])
        under = [l for l, v in fast if v < 50]
        s = f"Overall average response time was {t:.1f} min" + (f" vs {p:.1f} min in {self.pm}. " if p else ". ")
        diffs = {l: self.c(l, "avg_rt_min") - self.p(l, "avg_rt_min") for l in C.CHANNEL_LABELS
                 if self.c(l, "avg_rt_min") is not None and self.p(l, "avg_rt_min") is not None}
        if diffs:
            f = [f"{l} ({_s(v)} min)" for l, v in sorted(diffs.items(), key=lambda x: x[1]) if v < -1][:3]
            if f:
                s += "Replies got faster on " + ", ".join(f) + ". "
        if under:
            s += ", ".join(under) + (" replies" if len(under) == 1 else " reply") + " in under 50 minutes. "
        else:
            s += f"The fastest channel was {fast[0][0]} at {fast[0][1]:.1f} min. "
        return s + "Average response time is conversation-weighted."

    def csat_text(self):
        parts = []
        diffs = {l: pp(self.c(l, "csat"), self.p(l, "csat")) for l in C.CHANNEL_LABELS}
        diffs = {k: v for k, v in diffs.items() if v is not None}
        cs = {l: self.c(l, "csat") for l in C.CHANNEL_LABELS if self.c(l, "csat") is not None}
        if diffs:
            up = [f"{l} ({_s(v)}pp to {self.c(l, 'csat'):.1f}%)" for l, v in diffs.items() if v > 0]
            if up:
                parts.append("CSAT improved on " + ", ".join(up) + ".")
        if cs:
            best = max(cs, key=cs.get)
            parts.append(f"{best} leads marketplace CSAT at {cs[best]:.1f}%.")
        ai = {l: self.c(l, "ai_csat") for l in C.CHANNEL_LABELS if self.c(l, "ai_csat") is not None}
        if ai:
            lo, hi = min(ai.values()), max(ai.values())
            parts.append(f"AI CSAT ranges from {lo:.0f}% to {hi:.0f}% across channels. AI CSAT = chat-analyser score (1\u20135) shown as %.")
        return " ".join(parts) or "Marketplace CSAT by channel is shown above."

    def revenue_text(self):
        t = self.cur["totals"]
        d = self.d_rev()
        fx = self.cur.get("fx", {})
        s = (f"Guided revenue {'grew' if (d or 0) >= 0 else 'eased'} {_s(d)}% MoM to {money(t['revenue_usd'])}. " if d is not None
             else f"Guided revenue totalled {money(t['revenue_usd'])}. ")
        return (s + f"Shopee and Lazada converted at PHP {fx.get('PHP')}, MYR {fx.get('MYR')}, SGD {fx.get('SGD')} per USD. "
                "TikTok MY revenue is as supplied in USD. Totals include all three platforms.")

    def sentiment_text(self):
        s = self.cur["sentiment"]; ps = (self.prev or {}).get("sentiment") or {}
        neu = s["neutral"] / s["total"] * 100
        t = f"Neutral sentiment dominates ({neu:.1f}%) because most chats are routine product enquiries. "
        if ps.get("negative") is not None:
            same = s["negative"] == ps["negative"]
            t += (f"Negative chats held at {s['negative']:,}" if same else
                  f"Negative chats {'fell' if s['negative'] < ps['negative'] else 'rose'} from {ps['negative']:,} to {s['negative']:,}")
            cps, pps = self.pos_share(self.cur), self.pos_share(self.prev)
            if pps is not None:
                t += f", while positive share moved from {pps:.1f}% to {cps:.1f}%"
            t += "; tagging coverage can differ month to month, so read the size of the shift with care."
        return t

    def sentiment_channel_text(self):
        sbc = self.cur["sentiment_by_channel"]
        shares = {l: self.pos_share(self.cur, l) for l in sbc if self.pos_share(self.cur, l) is not None}
        best = max(shares, key=shares.get)
        t = f"{best} keeps the highest positive share in {self.m} ({shares[best]:.1f}%, {sbc[best]['pos']:,} chats). "
        negs = [f"{l} ({sbc[l]['neg']})" for l in C.CHANNEL_LABELS if l in sbc and sbc[l]["neg"] > 0]
        t += ("Negative chats were logged on " + ", ".join(negs) + "." if negs else "No negative chats were logged on any channel.")
        return t

    def stock_text(self):
        bc = self.cur["stock"]["by_channel"]
        tot = sum(bc.values()) or 1
        top = sorted(bc.items(), key=lambda x: -x[1])[:2]
        if not top:
            return "No stock or availability mentions were detected in buyer messages."
        share = sum(v for _, v in top) / tot * 100
        return (" and ".join(f"{k} ({v})" for k, v in top) + f" generate {share:.0f}% of stock questions; "
                "other channels log fewer stock mentions in the " + self.m + " data.")

    def drivers_text(self):
        s = self.cur["sentiment"]["negative"]; ps = ((self.prev or {}).get("sentiment") or {}).get("negative")
        t = f"Negative chats were {s:,} in {self.m}" + (f" vs {ps:,} in {self.pm}. " if ps is not None else ". ")
        if ps is not None and ps != s:
            t += "The change can be attributed to improved communication, changes in tagging practices, or both."
        return t.strip()

    # ------------------------------------------------------------ Note: call-outs (max one per slide)
    def note_volume(self):
        low = [l for l in C.CHANNEL_LABELS if (self.c(l, "response_rate") or 100) < 99]
        if low:
            l = low[0]
            return f"Note: {l} response rate was {self.c(l, 'response_rate'):.2f}% (below 99%); we will work to bring it back up."
        sw = [(l, pct(self.c(l, "conversations"), self.p(l, "conversations"))) for l in C.CHANNEL_LABELS]
        sw = [(l, v) for l, v in sw if v is not None and abs(v) > 25]
        if sw:
            l, v = max(sw, key=lambda x: abs(x[1]))
            return f"Note: {l} conversation volume moved {_s(v)}% MoM."

    def note_rt(self):
        d = self.d_rt()
        if d is not None and d > 0:
            return f"Note: average response time was {self.ct('avg_rt_min'):.1f} min ({_s(d)}% MoM); we will focus on improving reply speed."

    def note_csat(self):
        for l in C.CHANNEL_LABELS:
            d = pp(self.c(l, "csat"), self.p(l, "csat"))
            if d is not None and d < -5:
                return f"Note: {l} CSAT eased {_s(d)}pp to {self.c(l, 'csat'):.1f}%; we will review recent feedback to lift it."
        missing = [l for l in C.CHANNEL_LABELS if self.c(l, "csat") is None]
        if missing:
            return f"Note: no CSAT ratings were recorded for {', '.join(missing)} this month."

    def note_revenue(self):
        d = self.d_rev()
        if d is not None and d < -25:
            return f"Note: guided revenue eased {_s(d)}% MoM; we will keep tracking chat-to-order conversion."

    # ------------------------------------------------------------ draft recommendations (editable in the UI)
    def recommendations(self):
        cs = {l: self.c(l, "csat") for l in C.CHANNEL_LABELS if self.c(l, "csat") is not None}
        rts = {l: self.c(l, "avg_rt_min") for l in C.CHANNEL_LABELS if self.c(l, "avg_rt_min") is not None}
        r1_body = ""
        if cs:
            hi, lo = max(cs, key=cs.get), min(cs, key=cs.get)
            r1_body += f"{hi} leads CSAT at {cs[hi]:.1f}%, while {lo} ({cs[lo]:.1f}%) has the most room to grow. "
        if rts:
            fast, slow = min(rts, key=rts.get), max(rts, key=rts.get)
            r1_body += f"Response time ranges from {rts[fast]:.1f} min on {fast} to {rts[slow]:.1f} min on {slow}; sharing {fast}'s workflow can help lift the slower channels."
        tp = self.cur["top_products"].get("Shopee PH") or []
        r2_body = (f"{tp[0][0]} leads Shopee PH enquiries with {tp[0][1]}. " if tp else "")
        s, ps = self.cur["sentiment"]["negative"], ((self.prev or {}).get("sentiment") or {}).get("negative")
        r2_body += ("Negative chats held at " + f"{s:,}." if ps == s else
                    f"Negative chats moved from {ps:,} to {s:,}." if ps is not None else f"{s:,} negative chats were recorded.")
        st = self.cur["stock"]
        pst = ((self.prev or {}).get("stock") or {}).get("mentions")
        r3_body = f"Gift-related enquiries show interest in gifting options, with {self.cur.get('gift_enquiries', 0):,} recorded. "
        r3_body += f"Stock enquiries were {st['mentions']:,}" + (f" ({_s(pct(st['mentions'], pst))}% vs {pst:,})" if pst else "")
        if st["lines"]:
            r3_body += f", with {st['lines'][0][0].replace(' line', '')} the top-demanded range."
        return [
            {"title": "CSAT & Response Time Improvement", "tag": "QUICK WIN", "body": r1_body.strip()},
            {"title": "Top Product Enquiries & Negative Chat Reduction", "tag": "FOCUS AREA", "body": r2_body.strip()},
            {"title": "Capture Gifting & Restock Demand", "tag": "OPPORTUNITY", "body": r3_body.strip()},
        ]
