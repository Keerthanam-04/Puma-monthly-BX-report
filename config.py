"""Constants: channels, colours, FX defaults, keyword lists. Edit here, not in the code."""

CHANNELS = [
    ("Shopee", "PH"), ("Shopee", "MY"), ("Shopee", "SG"),
    ("Lazada", "PH"), ("Lazada", "MY"), ("Lazada", "SG"),
    ("TikTok", "MY"),
]
CHANNEL_LABELS = [f"{p} {c}" for p, c in CHANNELS]
SHORT = {l: l.replace(" ", "\n") for l in CHANNEL_LABELS}

# Currency of each marketplace file (TikTok MY revenue is supplied in USD)
CURRENCY = {"PH": "PHP", "MY": "MYR", "SG": "SGD"}
DEFAULT_FX = {"PHP": 0.0175, "MYR": 0.238, "SGD": 0.77, "USD": 1.0}  # per 1 local unit -> USD

# ISSUE_TYPE -> category label used in the category slide
CATEGORY_MAP = {
    "Refund": "Return & Refund", "Return": "Return & Refund",
    "Delay": "Shipment / Delay", "Damaged Item": "Damaged/Wrong Item",
    "Wrong Item": "Damaged/Wrong Item", "Promotion Issue": "Vouchers & Promotions",
    "Voucher": "Vouchers & Promotions",
}
# ISSUE_TYPE -> label used on the "top enquiries by marketplace" slide
ENQUIRY_MAP = {"Delay": "Shipment / Delay", "Damaged Item": "Damaged/Wrong Item"}

# Stock / availability detection on buyer messages
STOCK_REGEX = r"\b(?:in stock|out of stock|oos|sold out|restock|re-stock|back in stock|stocks?|stok|ready stock|available|availability|avail)\b"
RESTOCK_REGEX = r"(?:restock|re-stock|back in stock|when.{0,30}(?:available|stock|avail)|babalik|balik|bila.{0,20}stok|kailan.{0,20}stock)"
GIFT_REGEX = r"\bgift(?:s|ing)?\b|regalo|hadiah"

# Product line grouping for "products most asked for stock" (first match wins)
PRODUCT_LINES = [
    (r"ferrari", "Scuderia Ferrari line"),
    (r"backpack|\bbag\b|bags|waist bag|tote|duffel", "Bags/Backpacks line"),
    (r"9-t|suede", "9-T Suede line"),
    (r"speedcat", "Speedcat line"),
    (r"softride", "Softride line"),
    (r"cilia", "Cilia Mode line"),
    (r"caracal", "Caracal line"),
    (r"smash", "Smash line"),
    (r"jersey|fam |malaya|milan|switzerland", "Jerseys / Football line"),
    (r"tacklette", "Tacklette line"),
    (r"c25k", "C25K line"),
    (r"ascenso", "Ascenso line"),
    (r"\btee\b|polo|t-shirt", "Tees / Polos line"),
]

# Palette (matches the October deck)
BG = "1A1A2E"; CARD = "20203A"; CARD2 = "252545"; BORDER = "3A3A5A"; HEADER = "3A3A66"
RED = "E63946"; GOLD = "FFC300"; GREEN = "4ADE80"; BLUE = "4A90D9"; SLATE = "4C5270"
WHITE = "FFFFFF"; TXT = "E4E6F2"; MUTED = "CCCCCC"; GREY = "888888"
PIE_COLORS = ["E63946", "FFC300", "4C5270", "2EC4B6", "4A90D9", "B388EB", "F4A261", "8A8FB0", "4ADE80", "FF8FA3"]
