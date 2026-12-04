"""Builds the 22-slide PPTX (10 x 5.625 in, navy theme) from a Story + chart images."""
import io
import math

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import charts as ch
from . import config as C
from .narrative import MINUS, _s, colour, money, n, pct, pp

W, H = 10.0, 5.625


def rgb(h):
    return RGBColor.from_string(h)


class Deck:
    def __init__(self, story, recs=None):
        self.st = story
        self.cur, self.prev = story.cur, story.prev
        self.label = story.cur["label"]
        self.m, self.pm = story.m, story.pm
        self.recs = recs or story.recommendations()
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.no = 0

    # ------------------------------------------------------------------ primitives
    def slide(self, notes=None, footer=True):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(C.BG)
        self.no += 1
        if footer and self.no > 1:
            self.text(s, 0.4, 5.3, 8.0, 0.22, f"PUMA Buyer Experience Report  |  {self.label}  |  This report is prepared by BX Team",
                      8, C.GREY)
            self.text(s, 9.1, 5.3, 0.5, 0.22, str(self.no), 8, C.GREY, align="r")
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def text(self, s, x, y, w, h, text, size=10, color=C.WHITE, bold=False, font="Calibri", align="l",
             anchor="t", italic=False):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        paras = text if isinstance(text, list) else [text]
        for i, p in enumerate(paras):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}[align]
            t, kw = (p if isinstance(p, tuple) else (p, {}))
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = kw.get("font", font); f.size = Pt(kw.get("size", size)); f.bold = kw.get("bold", bold)
            f.italic = italic
            f.color.rgb = rgb(kw.get("color", color))
        return tb

    def rect(self, s, x, y, w, h, fill=C.CARD, line=C.BORDER, rounded=False, lw=0.75):
        shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            shp.adjustments[0] = 0.06
        shp.shadow.inherit = False
        if fill:
            shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill)
        else:
            shp.fill.background()
        if line:
            shp.line.color.rgb = rgb(line); shp.line.width = Pt(lw)
        else:
            shp.line.fill.background()
        return shp

    def title(self, s, t, sub=None):
        self.text(s, 0.4, 0.22, 9.2, 0.5, t, 22, C.WHITE, True, "Cambria")
        if sub:
            self.text(s, 0.4, 0.74, 9.2, 0.3, sub, 11, C.GOLD)

    def stat(self, s, x, y, w, h, big, label, sub=None, sub_color=C.MUTED, big_size=22):
        self.rect(s, x, y, w, h, C.CARD2, C.BORDER, rounded=True)
        self.text(s, x + 0.15, y + 0.08, w - 0.3, 0.42, big, big_size, C.WHITE, True, "Cambria")
        self.text(s, x + 0.15, y + 0.08 + 0.42 + 0.02, w - 0.3, 0.22, label, 9.5, C.MUTED)
        if sub:
            self.text(s, x + 0.15, y + 0.08 + 0.42 + 0.24, w - 0.3, 0.22, sub, 9, sub_color, True)

    def pic(self, s, png, x, y, w, h, panel=True):
        """Place a PNG inside the box (x,y,w,h), keeping its aspect ratio, on a card."""
        if panel:
            self.rect(s, x, y, w, h, C.CARD, C.BORDER, rounded=True)
        im = Image.open(io.BytesIO(png))
        ar = im.width / im.height
        pw, ph = (w - 0.12, (w - 0.12) / ar)
        if ph > h - 0.12:
            ph, pw = h - 0.12, (h - 0.12) * ar
        s.shapes.add_picture(io.BytesIO(png), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))

    def commentary(self, s, text, note=None, y=4.62):
        paras = [(text, {})]
        if note:
            paras.append((note, {"color": C.GOLD, "bold": True}))
        self.text(s, 0.4, y, 9.2, 0.66, paras, 9, C.MUTED)

    def table(self, s, rows, x, y, col_w, row_h=0.3, size=9, aligns=None, bold_first_col=False, header=True):
        nrows, ncols = len(rows), len(rows[0])
        gf = s.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * nrows))
        tbl = gf.table
        tblPr = gf._element.graphic.graphicData.tbl.tblPr
        tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
        sid = tblPr.find(qn("a:tableStyleId"))
        if sid is None:
            sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
        sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid
        for j, w in enumerate(col_w):
            tbl.columns[j].width = Inches(w)
        for i in range(nrows):
            tbl.rows[i].height = Inches(row_h)
            for j in range(ncols):
                cell = tbl.cell(i, j)
                val = rows[i][j]
                txt, col = (val if isinstance(val, tuple) else (val, None))
                hdr = header and i == 0
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.02)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf = cell.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                a = (aligns[j] if aligns else "l")
                p.alignment = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}[a]
                r = p.add_run(); r.text = str(txt)
                r.font.name = "Calibri"; r.font.size = Pt(size)
                r.font.bold = hdr or (bold_first_col and j == 0)
                r.font.color.rgb = rgb(col or (C.WHITE if hdr or (bold_first_col and j == 0) else C.TXT))
                tcPr = cell._tc.get_or_add_tcPr()
                for tag in ("a:lnB", "a:lnT", "a:lnR", "a:lnL"):
                    ln = etree.Element(qn(tag), w="6350")
                    sf = etree.SubElement(ln, qn("a:solidFill"))
                    etree.SubElement(sf, qn("a:srgbClr"), val=C.BORDER)
                    tcPr.insert(0, ln)
                cell.fill.solid()
                cell.fill.fore_color.rgb = rgb(C.HEADER if hdr else (C.CARD if i % 2 else C.CARD2))
        return gf

    def message(self, s, text):
        self.rect(s, 1.2, 1.7, 7.6, 1.6, C.CARD2, C.BORDER, rounded=True)
        self.text(s, 1.5, 1.7, 7.0, 1.6, text, 12, C.MUTED, align="c", anchor="m")

    # ------------------------------------------------------------------ small helpers
    def has_prev(self, key):
        return any(self.st.p(l, key) is not None for l in C.CHANNEL_LABELS)

    def vs(self):
        return f"{self.m} vs {self.pm}" if self.prev else self.m

    # ------------------------------------------------------------------ slides
    def build(self):
        for fn in (self.s_cover, self.s_volume, self.s_rt, self.s_csat, self.s_revenue, self.s_categories,
                   self.s_top_enq, self.s_products, self.s_stock, self.s_stock_products, self.s_issue_products,
                   self.s_sentiment, self.s_sentiment_ch, self.s_drivers, self.s_scorecard, self.s_recs, self.s_close):
            fn()
        return self.prs

    def s_cover(self):
        st = self.st
        s = self.slide(footer=False)
        self.rect(s, 0, 0, 3.3, H, C.RED, None)
        self.text(s, 0.35, 0.45, 2.7, 0.25, "BUYER EXPERIENCE REPORT", 8, C.WHITE, True)
        self.text(s, 0.35, 0.95, 2.7, 0.7, "PUMA GED", 28, C.WHITE, True, "Cambria")
        self.text(s, 0.35, 1.7, 2.7, 0.35, self.label.upper(), 13, C.GOLD, True)
        self.text(s, 0.35, 4.6, 2.6, 0.45, "Shopee PH\u00b7MY\u00b7SG | Lazada PH\u00b7MY\u00b7SG | TikTok MY", 8, C.WHITE)
        self.text(s, 3.6, 0.4, 6.0, 0.3, "KEY HIGHLIGHTS", 10, C.GOLD, True)
        for i, (big, label, sub, col) in enumerate(st.cover_cards()):
            self.stat(s, 3.6 + (i % 2) * 3.05, 0.8 + (i // 2) * 1.4, 2.9, 1.25, big, label, sub, col)
        self.text(s, 3.6, 5.3, 6.0, 0.22, f"PUMA Buyer Experience Report  |  {self.label}  |  This report is prepared by BX Team", 8, C.GREY)

    def s_volume(self):
        st, t = self.st, self.cur["totals"]
        txt = st.volume_text()
        s = self.slide(notes=txt)
        self.title(s, "Chat Volume & Response Rate", f"PUMA | {self.m} \u2014 7 marketplaces")
        d, dr = st.d_conv(), st.d_rr()
        self.stat(s, 0.4, 1.15, 2.95, 0.95, f"{t['conversations']:,.0f}", "Total Conversations",
                  f"{_s(d)}% MoM ({n(st.pt('conversations'))} \u2192 {n(t['conversations'])})" if d is not None else None, colour(d), 20)
        self.stat(s, 3.52, 1.15, 2.95, 0.95, f"{t['response_rate']:.2f}%", "Overall Chat Response Rate",
                  f"{_s(dr, 2)}pp MoM ({st.pt('response_rate'):.2f}% \u2192 {t['response_rate']:.2f}%)" if dr is not None else None, colour(dr), 20)
        if st.pt("conversations"):
            net = t["conversations"] - st.pt("conversations")
            self.stat(s, 6.65, 1.15, 2.95, 0.95, _s(net, 0), "Net New Conversations", f"vs {st.pt('conversations'):,.0f} in {self.pm}", C.MUTED, 20)
        else:
            self.stat(s, 6.65, 1.15, 2.95, 0.95, f"{st.top_channel()[0]}", "Top Channel", f"{st.top_channel()[1]:,.0f} chats", C.MUTED, 20)
        conv = st.series("conversations")
        rr = st.series("response_rate")
        lo = min(v for v in rr.values() if v is not None)
        self.pic(s, ch.bars(conv, "Conversations by channel", "{:,.0f}", ch.RED, (4.5, 2.35)), 0.4, 2.2, 4.5, 2.35)
        self.pic(s, ch.bars(rr, "Response rate by channel (%)", "{:.2f}", ch.GOLD, (4.5, 2.35),
                            ylim=(math.floor(lo * 2) / 2 - 0.5, 100.15)), 5.1, 2.2, 4.5, 2.35)
        self.commentary(s, txt, st.note_volume())

    def s_rt(self):
        st = self.st
        txt = st.rt_text()
        s = self.slide(notes=txt)
        sub = f"How fast we're replying by channel \u2014 {self.pm} vs {self.m}" if self.has_prev("avg_rt_min") else f"How fast we're replying by channel \u2014 {self.m}"
        self.title(s, "Response Time & Service Efficiency", sub)
        png = ch.grouped(st.series("avg_rt_min"), st.series("avg_rt_min", "prev"), self.m, self.pm,
                         "Average response time by channel (min)", "{:.1f}", (9.0, 3.3))
        self.pic(s, png, 0.4, 1.15, 9.2, 3.4)
        self.commentary(s, txt, st.note_rt())

    def s_csat(self):
        st = self.st
        txt = st.csat_text()
        s = self.slide(notes=txt)
        sub = f"Customer satisfaction by channel \u2014 {self.m} vs {self.pm}" if self.has_prev("csat") else f"Customer satisfaction by channel \u2014 {self.m}"
        self.title(s, "CSAT: Marketplace & AI", sub)
        has_ai = any(st.c(l, "ai_csat") is not None for l in C.CHANNEL_LABELS)
        mk = lambda key, title, size: ch.grouped(st.series(key), st.series(key, "prev"), self.m, self.pm, title, "{:.1f}", size, ylim=(0, 105))
        if has_ai:
            self.pic(s, mk("csat", "Marketplace CSAT (%)", (4.4, 3.3)), 0.4, 1.15, 4.5, 3.4)
            self.pic(s, mk("ai_csat", "AI CSAT (%)", (4.4, 3.3)), 5.1, 1.15, 4.5, 3.4)
        else:
            self.pic(s, mk("csat", "Marketplace CSAT (%)", (9.0, 3.3)), 0.4, 1.15, 9.2, 3.4)
        self.commentary(s, txt, st.note_csat())

    def s_revenue(self):
        st, t = self.st, self.cur["totals"]
        txt = st.revenue_text()
        s = self.slide(notes=txt)
        self.title(s, "Guided Revenue", f"Chat-guided revenue \u2014 {self.vs()} (USD)")
        rev = {l: (st.c(l, "revenue_usd") / 1000 if st.c(l, "revenue_usd") is not None else None) for l in C.CHANNEL_LABELS}
        prv = {l: (st.p(l, "revenue_usd") / 1000 if st.p(l, "revenue_usd") is not None else None) for l in C.CHANNEL_LABELS}
        self.pic(s, ch.grouped(rev, prv, self.m, self.pm, "Guided revenue by channel (USD thousands)", "{:.1f}", (5.0, 3.3)), 0.4, 1.15, 5.3, 3.4)
        cards = [
            (money(t["revenue_usd"]), "Total Guided Revenue (all 3 platforms)", pct(t["revenue_usd"], st.pt("revenue_usd")), st.pt("revenue_usd"), None),
            (money(t["revenue_shopee"]), f"Shopee Guided Revenue ({t['orders_shopee']:,.0f} orders)", pct(t["revenue_shopee"], st.pt("revenue_shopee")), st.pt("revenue_shopee"), None),
            (money(t["revenue_lazada"]), f"Lazada Guided Revenue ({t['orders_lazada']:,.0f} orders)", pct(t["revenue_lazada"], st.pt("revenue_lazada")), st.pt("revenue_lazada"), None),
            (money(t["revenue_tiktok"]), "TikTok MY Guided Revenue", pct(t["revenue_tiktok"], st.pt("revenue_tiktok")), st.pt("revenue_tiktok"), None),
        ]
        for i, (big, lab, d, pv, _) in enumerate(cards):
            self.rect(s, 5.9, 1.15 + i * 0.86, 3.7, 0.78, C.CARD2, C.BORDER, rounded=True)
            self.text(s, 6.05, 1.2 + i * 0.86, 1.5, 0.35, big, 17, C.WHITE, True, "Cambria")
            self.text(s, 6.05, 1.55 + i * 0.86, 3.4, 0.18, lab, 8.5, C.MUTED)
            if d is not None:
                self.text(s, 7.5, 1.26 + i * 0.86, 2.0, 0.3, f"{_s(d)}% MoM", 11, colour(d), True, align="r")
                self.text(s, 7.5, 1.55 + i * 0.86, 2.0, 0.18, f"vs {money(pv)}", 8.5, C.MUTED, align="r")
        self.commentary(s, txt, st.note_revenue())

    def s_categories(self):
        st = self.st
        cats, pcats = self.cur.get("categories", {}), (self.prev or {}).get("categories") or {}
        total = self.cur["tagged_total"]
        s = self.slide(notes=f"{total:,} tagged conversations across {len(cats)} categories.")
        self.title(s, "Enquiry Category Breakdown", f"What buyers are messaging about \u2014 tagged categories, {self.label} ({total:,} conversations)")
        self.pic(s, ch.donut(cats, "", "tagged chats", (4.3, 3.9)), 0.4, 1.15, 4.4, 3.95)
        names = sorted(set(cats) | set(pcats), key=lambda k: (-cats.get(k, 0), -pcats.get(k, 0)))[:11]
        if pcats:
            rows = [["Category", self.m, self.pm]] + [[k, f"{cats.get(k, 0):,}", f"{pcats.get(k, 0):,}"] for k in names]
            self.table(s, rows, 5.0, 1.15, [2.4, 1.1, 1.1], 0.3, 9, ["l", "r", "r"], True)
        else:
            rows = [["Category", self.m]] + [[k, f"{cats.get(k, 0):,}"] for k in names]
            self.table(s, rows, 5.0, 1.15, [3.2, 1.4], 0.3, 9, ["l", "r"], True)

    def s_top_enq(self):
        st = self.st
        te = self.cur["top_enquiries"]
        s = self.slide(notes="Top 3 enquiry categories per channel.")
        self.title(s, "Top Enquiries by Marketplace", f"Top 3 enquiry categories per channel \u2014 {self.label} (7 channels)")
        data = {l: (te[l]["top"][0][0], te[l]["top"][0][1], te[l]["total"]) for l in C.CHANNEL_LABELS if l in te and te[l]["top"]}
        self.pic(s, ch.top_enquiry(data, (9.0, 1.9)), 0.4, 1.1, 9.2, 1.95)
        rows = [["Channel", "#1 Enquiry", "#2 Enquiry", "#3 Enquiry"]]
        for l in C.CHANNEL_LABELS:
            tops = te.get(l, {}).get("top", [])
            rows.append([l] + [f"{k} ({v:,})" for k, v in tops] + [""] * (3 - len(tops)))
        self.table(s, rows, 0.4, 3.15, [1.6, 2.5, 2.5, 2.6], 0.245, 8.5, bold_first_col=True)

    def _product_table(self, s, items, x, y, w, row_h=0.35, size=9.5, enq="Enquiries"):
        rows = [["#", "Product", enq]] + [[str(i + 1), nm, str(c)] for i, (nm, c) in enumerate(items)]
        self.table(s, rows, x, y, [0.45, w - 1.45, 1.0], row_h, size, ["c", "l", "r"])

    def s_products(self):
        tp = self.cur["top_products"]
        for label in ("Shopee PH", "Shopee MY", "Shopee SG", "Lazada PH"):
            s = self.slide(notes=f"Top products by enquiry volume on {label}.")
            self.title(s, f"Top 10 Products Enquired \u2014 {label}", f"Top products by enquiry volume \u2014 {self.label}")
            if tp.get(label):
                self._product_table(s, tp[label], 0.4, 1.15, 9.2)
            else:
                self.message(s, f"Product-level enquiry data for {label} was not available for {self.label}.")
        s = self.slide(notes="Top products by enquiry volume on Lazada MY and Lazada SG.")
        self.title(s, "Top Products \u2014 Lazada MY & Lazada SG", f"Top products by enquiry volume \u2014 {self.label}")
        for x, label in ((0.4, "Lazada MY"), (5.1, "Lazada SG")):
            self.text(s, x, 1.12, 4.5, 0.3, label, 12, C.GOLD, True)
            if tp.get(label):
                self._product_table(s, tp[label], x, 1.5, 4.5, 0.35, 8.5, "Enq.")
            else:
                self.text(s, x, 1.55, 4.5, 0.5, "Product-level data not available.", 10, C.MUTED)
        s = self.slide(notes="Top products by enquiry volume on TikTok MY.")
        self.title(s, "Top 10 Products Enquired \u2014 TikTok MY", f"Top products by enquiry volume \u2014 {self.label}")
        if tp.get("TikTok MY"):
            self._product_table(s, tp["TikTok MY"], 0.4, 1.15, 9.2)
        else:
            self.message(s, f"TikTok MY product-level enquiry data was not available for {self.label}.")

    def s_stock(self):
        st, sk = self.st, self.cur["stock"]
        psk = (self.prev or {}).get("stock") or {}
        txt = st.stock_text()
        s = self.slide(notes=txt)
        self.title(s, f"Restock & Upsell Signals \u2014 {self.label}", "Stock/availability mentions from buyer messages")
        d = pct(sk["mentions"], psk.get("mentions"))
        self.stat(s, 0.4, 1.15, 2.95, 0.95, f"{sk['mentions']:,}", "Stock / OOS Mentions (all MPs)",
                  f"{_s(d)}% MoM vs {psk['mentions']:,}" if d is not None else None, colour(d, "down"), 20)
        share = sk["restock"] / sk["mentions"] * 100 if sk["mentions"] else 0
        self.stat(s, 3.52, 1.15, 2.95, 0.95, f"{sk['restock']:,}", "Restock-intent Mentions", f"{share:.0f}% of stock mentions", C.MUTED, 20)
        pi = self.cur["categories"].get("Product Inquiry", 0)
        self.stat(s, 6.65, 1.15, 2.95, 0.95, f"{pi:,}", "Product Inquiries", f"{pi / self.cur['tagged_total'] * 100:.1f}% of all chats", C.MUTED, 20)
        bc = {l: sk["by_channel"].get(l, 0) for l in C.CHANNEL_LABELS}
        self.pic(s, ch.bars(bc, "Stock mentions by channel", "{:,.0f}", ch.GOLD, (5.2, 2.35)), 0.4, 2.2, 5.5, 2.35)
        for i in range(3):
            y = 2.2 + i * 0.8
            self.rect(s, 6.1, y, 3.5, 0.72, C.CARD2, C.BORDER, rounded=True)
            self.text(s, 6.2, y + 0.1, 0.5, 0.5, f"#{i + 1}", 18, C.GOLD, True, "Cambria", anchor="m")
            if i < len(sk["lines"]):
                nm, c = sk["lines"][i]
                self.text(s, 6.75, y + 0.1, 2.8, 0.28, nm, 11, C.WHITE, True)
                self.text(s, 6.75, y + 0.4, 2.8, 0.22, f"{c} stock mentions on named products", 8.5, C.MUTED)
            else:
                self.text(s, 6.75, y + 0.1, 2.8, 0.5, "Not enough named products", 9, C.MUTED, anchor="m")
        self.commentary(s, txt)

    def s_stock_products(self):
        pr = self.cur["stock"]["products"]
        s = self.slide(notes="Named products in stock / restock chats.")
        self.title(s, "Products Most Asked About for Stock", f"Named products in stock / restock chats \u2014 {self.label}")
        if pr:
            self._product_table(s, pr, 0.4, 1.15, 9.2, 0.38, 10, "Stock chats")
        else:
            self.message(s, "No named products were linked to stock chats this month.")

    def s_issue_products(self):
        ip = self.cur["issue_products"]
        s = self.slide(notes="Most-cited products by issue type.")
        self.title(s, "Top Return, Refund & Cancellation Products", f"Most-cited products by issue type, with channel breakdown \u2014 {self.label}")
        for ci, (issue, col) in enumerate((("Refund", C.RED), ("Return", C.GOLD), ("Cancellation", C.BLUE))):
            x = 0.4 + ci * 3.1
            blk = ip.get(issue, {"total": 0, "items": []})
            self.rect(s, x, 1.12, 3.0, 0.4, C.CARD2, col)
            self.text(s, x + 0.1, 1.12, 2.8, 0.4, f"{issue} \u2014 {blk['total']:,} chats", 11, col, True, anchor="m")
            for i, it in enumerate(blk["items"]):
                y = 1.6 + i * 0.88
                self.rect(s, x, y, 3.0, 0.8, C.CARD, C.BORDER)
                self.text(s, x + 0.1, y + 0.05, 2.25, 0.42, it["name"], 8.5, C.WHITE, True)
                self.text(s, x + 2.45, y + 0.04, 0.45, 0.42, str(it["count"]), 15, C.WHITE, True, "Cambria", "r")
                ch_txt = " \u00b7 ".join(it["channels"][:4]) if it["channels"] else "n/a"
                self.text(s, x + 0.1, y + 0.52, 2.8, 0.26, f"Channels: {ch_txt}", 7.5, C.MUTED)

    def s_sentiment(self):
        st = self.st
        cs, ps = self.cur["sentiment"], (self.prev or {}).get("sentiment") or {}
        txt = st.sentiment_text()
        s = self.slide(notes=txt)
        self.title(s, "Buyer Sentiment Overview", f"Overall sentiment distribution \u2014 {self.vs()}")
        self.pic(s, ch.sentiment_donuts(ps if ps.get("total") else None, cs, self.pm or "Previous", self.m), 0.4, 1.15, 5.6, 3.35)
        rows = [("Positive", "positive", C.GREEN), ("Negative", "negative", C.RED), ("Neutral", "neutral", C.MUTED)]
        for i, (lab, key, col) in enumerate(rows):
            y = 1.15 + i * 1.13
            share = cs[key] / cs["total"] * 100
            sub = f"{cs[key]:,} chats"
            if ps.get("total") and ps.get(key) is not None:
                sub += f"  ({self.pm[:3]}: {ps[key] / ps['total'] * 100:.1f}%, {ps[key]:,})"
            self.rect(s, 6.2, y, 3.4, 1.05, C.CARD2, C.BORDER, rounded=True)
            self.text(s, 6.4, y + 0.1, 3.0, 0.45, f"{share:.1f}%", 22, C.WHITE, True, "Cambria")
            self.text(s, 6.4, y + 0.55, 3.0, 0.2, lab, 9.5, C.MUTED)
            self.text(s, 6.4, y + 0.76, 3.0, 0.2, sub, 9, col, True)
        self.commentary(s, txt)

    def s_sentiment_ch(self):
        st = self.st
        cb, pb = self.cur["sentiment_by_channel"], (self.prev or {}).get("sentiment_by_channel") or {}
        txt = st.sentiment_channel_text()
        s = self.slide(notes=txt)
        self.title(s, "Sentiment by Marketplace", f"Positive & negative sentiment per channel \u2014 {self.vs()} (7 channels)")
        cur = {l: st.pos_share(self.cur, l) for l in C.CHANNEL_LABELS}
        prv = {l: st.pos_share(self.prev, l) for l in C.CHANNEL_LABELS} if pb else {}
        self.pic(s, ch.grouped(cur, prv, self.m, self.pm, "Positive sentiment share (%)", "{:.1f}", (4.2, 3.2)), 0.4, 1.1, 4.4, 3.45)
        if pb:
            rows = [["Channel", f"{self.m[:3]} Pos", f"{self.m[:3]} Neg", f"{self.pm[:3]} Pos", f"{self.pm[:3]} Neg", f"{self.m[:3]} Pos %", f"{self.pm[:3]} Pos %"]]
            for l in C.CHANNEL_LABELS:
                c, p = cb.get(l, {}), pb.get(l, {})
                rows.append([l, str(c.get("pos", "n/a")), str(c.get("neg", "n/a")), str(p.get("pos", "n/a")), str(p.get("neg", "n/a")),
                             f"{st.pos_share(self.cur, l):.1f}%" if st.pos_share(self.cur, l) is not None else "n/a",
                             f"{st.pos_share(self.prev, l):.1f}%" if st.pos_share(self.prev, l) is not None else "n/a"])
            self.table(s, rows, 4.95, 1.15, [1.0, 0.6, 0.6, 0.6, 0.6, 0.62, 0.63], 0.38, 8, ["l"] + ["r"] * 6, True)
        else:
            rows = [["Channel", "Pos", "Neg", "Pos %"]] + [[l, str(cb[l]["pos"]), str(cb[l]["neg"]), f"{st.pos_share(self.cur, l):.1f}%"] for l in C.CHANNEL_LABELS if l in cb]
            self.table(s, rows, 4.95, 1.15, [1.8, 0.9, 0.9, 1.05], 0.38, 9, ["l", "r", "r", "r"], True)
        self.commentary(s, txt)

    def s_drivers(self):
        st = self.st
        cd, pd_ = self.cur["negative_drivers"], (self.prev or {}).get("negative_drivers") or {}
        txt = st.drivers_text()
        s = self.slide(notes=txt)
        cs, ps = self.cur["sentiment"]["negative"], ((self.prev or {}).get("sentiment") or {}).get("negative")
        self.title(s, "Negative Sentiment Drivers", f"Root causes of negative buyer sentiment \u2014 {self.label} ({cs:,} negative chats" + (f" vs {ps:,} in {self.pm})" if ps is not None else ")"))
        names = sorted(set(cd) | set(pd_), key=lambda k: (-(cd.get(k, {}).get("neg", 0)), -(pd_.get(k, {}).get("neg") or 0)))[:4]
        rows = [(k, (pd_.get(k, {}).get("neg") if pd_ else None), cd.get(k, {}).get("neg", 0)) for k in names]
        self.pic(s, ch.drivers_bars(rows, self.pm, self.m, (5.0, 3.2)), 0.4, 1.1, 5.2, 3.4)
        for i, k in enumerate(names):
            y = 1.15 + i * 0.84
            c, p = cd.get(k, {"neg": 0, "total": 0}), pd_.get(k)
            self.rect(s, 5.8, y, 3.8, 0.76, C.CARD2, C.BORDER)
            self.text(s, 5.95, y + 0.06, 3.5, 0.22, f"#{i + 1}  {k}", 10.5, C.WHITE, True)
            line = f"{c['neg']} neg chat{'s' if c['neg'] != 1 else ''}" + (f"  ({self.pm[:3]}: {p['neg']})" if p else "")
            self.text(s, 5.95, y + 0.3, 3.5, 0.2, line, 9, C.RED, True)
            share = c["neg"] / c["total"] * 100 if c.get("total") else None
            if share is not None:
                self.text(s, 5.95, y + 0.52, 3.5, 0.2, f"{share:.2f}% of {k} chats", 8.5, C.MUTED)
        self.commentary(s, txt)

    def s_scorecard(self):
        st, t, pt = self.st, self.cur["totals"], (self.prev or {}).get("totals", {})
        sc, ps = self.cur["sentiment"], (self.prev or {}).get("sentiment") or {}
        s = self.slide(notes="Full scorecard.")
        self.title(s, f"{self.m} vs {self.pm} \u2014 Full Scorecard" if self.prev else f"{self.m} \u2014 Full Scorecard", "All key metrics side-by-side")

        def row(label, cur_txt, prev_txt, delta_txt, col):
            return [label, cur_txt, prev_txt, (delta_txt, col)]
        def dpct(c, p, good="up"):
            d = pct(c, p); return (f"{_s(d)}%" if d is not None else "n/a", colour(d, good))
        def dpp(c, p, good="up", nd=1):
            d = pp(c, p); return (f"{_s(d, nd)}pp" if d is not None else "n/a", colour(d, good))
        f1 = lambda v, suf="": "n/a" if v is None else f"{v:.1f}{suf}"
        pos_c, pos_p = st.pos_share(self.cur), st.pos_share(self.prev)
        neg_c = sc["negative"] / sc["total"] * 100
        neg_p = ps["negative"] / ps["total"] * 100 if ps.get("total") and ps.get("negative") is not None else None
        rows = [["Metric", self.label, (self.prev or {}).get("label", "Previous month"), "MoM Change"]]
        spec = [
            ("Total Chat Volume", f"{t['conversations']:,.0f}", n(pt.get("conversations")), dpct(t["conversations"], pt.get("conversations"))),
            ("Chat Response Rate", f"{t['response_rate']:.2f}%", f"{pt['response_rate']:.2f}%" if pt.get("response_rate") else "n/a", dpp(t["response_rate"], pt.get("response_rate"), nd=2)),
            ("Avg Response Time", f"{t['avg_rt_min']:.1f} min", f1(pt.get("avg_rt_min"), " min"), dpct(t["avg_rt_min"], pt.get("avg_rt_min"), "down")),
            ("Shopee CSAT", f1(t.get("csat_shopee"), "%"), f1(pt.get("csat_shopee"), "%"), dpp(t.get("csat_shopee"), pt.get("csat_shopee"))),
            ("TikTok MY CSAT", f1(t.get("csat_tiktok"), "%"), f1(pt.get("csat_tiktok"), "%"), dpp(t.get("csat_tiktok"), pt.get("csat_tiktok"))),
            ("Lazada CSAT", f1(t.get("csat_lazada"), "%"), f1(pt.get("csat_lazada"), "%"), dpp(t.get("csat_lazada"), pt.get("csat_lazada"))),
            ("Guided Revenue (all 3 platforms)", money(t["revenue_usd"]), money(pt.get("revenue_usd")), dpct(t["revenue_usd"], pt.get("revenue_usd"))),
            ("Positive Sentiment", f"{pos_c:.1f}% ({sc['positive']:,})", (f"{pos_p:.1f}% ({ps['positive']:,})" if pos_p is not None else "n/a"), dpp(pos_c, pos_p)),
            ("Negative Sentiment", f"{neg_c:.1f}% ({sc['negative']:,})", (f"{neg_p:.1f}% ({ps['negative']:,})" if neg_p is not None else "n/a"), dpp(neg_c, neg_p, "down")),
            ("Stock / OOS Mentions", f"{self.cur['stock']['mentions']:,}", n(((self.prev or {}).get('stock') or {}).get('mentions')),
             dpct(self.cur["stock"]["mentions"], ((self.prev or {}).get("stock") or {}).get("mentions"), "down")),
        ]
        for lab, c_, p_, (dt, col) in spec:
            rows.append([lab, c_, p_, (dt, col)])
        self.table(s, rows, 0.4, 1.15, [3.4, 2.0, 2.0, 1.8], 0.35, 10, ["l", "r", "r", "r"], True)

    def s_recs(self):
        s = self.slide(notes="Recommendations and next steps.")
        self.title(s, "Recommendations & Next Steps", f"Priority actions derived from {self.label} findings")
        tag_col = {"QUICK WIN": C.GREEN, "FOCUS AREA": C.GOLD, "OPPORTUNITY": C.BLUE}
        for i, r in enumerate(self.recs[:3]):
            y = 1.2 + i * 1.2
            self.rect(s, 0.4, y, 9.2, 1.08, C.CARD2, C.BORDER, rounded=True)
            self.text(s, 0.6, y + 0.1, 6.9, 0.3, r["title"], 12, C.WHITE, True)
            self.text(s, 7.7, y + 0.1, 1.7, 0.3, r["tag"], 9, tag_col.get(r["tag"].upper(), C.GOLD), True, align="r")
            self.text(s, 0.6, y + 0.45, 8.8, 0.6, r["body"], 9.5, C.MUTED)

    def s_close(self):
        s = self.slide()
        self.text(s, 0.5, 1.7, 9.0, 0.5, "PUMA GED", 20, C.GOLD, True, "Cambria", "c")
        self.text(s, 0.5, 2.2, 9.0, 0.9, "Thank you", 40, C.WHITE, True, "Cambria", "c")
        self.text(s, 0.5, 3.2, 9.0, 0.4, f"{self.label}  |  Buyer Experience Report", 12, C.MUTED, align="c")
