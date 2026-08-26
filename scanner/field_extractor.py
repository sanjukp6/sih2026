import re
import unicodedata
from datetime import datetime
from difflib import get_close_matches

MAX_VALID_YEAR = datetime.now().year + 15
MIN_VALID_YEAR = 2005

# ── General Vocabularies & Unit Mappings (Derived from LMPCR Rules) ───────────

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

MONTH_REGEX_PART = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*"

UNIT_MAP = {
    "kg": "kg", "kilogram": "kg", "kilograms": "kg", "kgs": "kg",
    "g": "g", "gram": "g", "grams": "g", "gm": "g", "gms": "g",
    "mg": "mg",
    "l": "L", "ltr": "L", "litre": "L", "litres": "L", "liter": "L", "liters": "L",
    "ml": "ml", "millilitre": "ml", "milliliter": "ml", "mls": "ml",
    "cl": "cl",
    "m": "m", "meter": "m", "metre": "m", "cm": "cm", "mm": "mm",
    "n": "N", "nos": "N", "no": "N", "unit": "N", "units": "N", "pcs": "N",
    "patch": "N", "patches": "N",
    "pad": "N", "pads": "N",
    "sachet": "N", "sachets": "N",
    "tablet": "N", "tablets": "N",
    "capsule": "N", "capsules": "N",
    "strip": "N", "strips": "N",
    "piece": "N", "pieces": "N",
    "pouch": "N", "pouches": "N",
    "pack": "N", "packs": "N",
    "sheet": "N", "sheets": "N",
}

STRONG_UNITS = {"ml", "l", "g", "kg", "N"}

NUTRITION_WORDS = {
    "energy", "protein", "carbohydrate", "carbohydrates", "sugar", "sugars",
    "added sugar", "total sugar", "fat", "fats", "saturated fat", "trans fat",
    "sodium", "cholesterol", "fiber", "fibre", "calcium", "iron", "vitamin",
    "per 100", "per 100g", "per 100 g", "per serve", "per serving", "%rda", "rda",
    "serving size", "servings per", "nutritional", "nutrition", "approximate values",
    "iso", "iso 9001", "iso:9001", "iso 9001:2015", "iso\"9001",
}

FORBIDDEN_WORDS = [
    "minimum", "not less than", "not less", "avg", "average",
    "about", "approximately", "approx",
]

WHEN_PACKED_WORDS = ["when packed", "at the time of packing", "when packed."]

ANCHOR_PATTERNS = [
    r"\b[i1l]?net\s*wt\.?\b", r"\b[i1l]?net\s*weight\b", r"\b[i1l]?net\s*qty\.?\b", r"\b[i1l]?net\s*quantity\b",
    r"\b[i1l]?net\s*content(?:s)?\b", r"\b[i1l]?net\s*volume\b", r"\b[i1l]?net\s*vol\.?\b", r"\bnet\b",
    r"\bcontent(?:s)?\b", r"\bweight\b", r"\bvol\.?\b", r"\bwt\.?\b",
    r"\bberat\s*bersih\b", r"\bisi\s*bersih\b", r"\bnetto\b", r"\bpoids\s*net\b",
]

# ── Country-of-origin vocabulary (for OCR-error correction) ──────────────────

KNOWN_COUNTRIES = [
    "india", "china", "poland", "germany", "japan", "usa", "united states",
    "united kingdom", "uk", "thailand", "vietnam", "indonesia", "south korea",
    "taiwan", "malaysia", "philippines", "bangladesh", "nepal", "sri lanka",
    "italy", "spain", "france", "netherlands", "switzerland",
    "czech republic", "turkey", "brazil", "mexico", "canada", "australia",
    "singapore", "hong kong", "uae", "saudi arabia", "israel", "egypt",
]


COUNTRY_ALIASES = {
    "indua": "INDIA",
    "chian": "CHINA",
    "indonisia": "INDONESIA",
    "idnamesia": "INDONESIA",
    "idnesia": "INDONESIA",
    "indonesa": "INDONESIA",
    "polan": "POLAND",
    "viet nam": "VIETNAM",
}


def _canonical_country(val):
    """Map OCR-mangled country names to a canonical form (CHIAN -> CHINA)."""
    v = re.sub(r"[^a-z ]", "", str(val).lower().strip())
    v = re.sub(r"\s+", " ", v)
    if not v:
        return None
    if v in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[v]
    if v in KNOWN_COUNTRIES:
        return v.upper()
    toks = v.split()
    if toks:
        hit = get_close_matches(toks[-1], KNOWN_COUNTRIES, n=1, cutoff=0.82)
        if hit and abs(len(toks[-1]) - len(hit[0])) <= 2:
            return hit[0].upper()
    return None


# ── Regex Tokens ─────────────────────────────────────────────────────────────

CURRENCY_PAT = r"(?:rs\.?|inr|₹|€|eur|£|gbp|\$|usd|[rR]2\s*\*?|[rR](?=\d)|[\*Ff~#手于天米琴])"
MRP_TOKEN = r"(?:\b(?:i[anv]|1a|m[ar]?|[wnv|])[ra\.]*[p8b]\b|\bmr\.?\s*[p8b]\.?\b|\bmrp\b|\bmpp\b|\bmbp\b|\bm8p\b|\bmax(?:imum)?\s*(?:retail\s*)?price\b|\brsp\b|\bm\.r\.p\b|\bprice\b)"
AMT = r"(\d{1,5}(?:\s*[.,]\s*\d{1,2})?)"
TAX_PHRASE = r"(?:in[a-z1l|ec. ]{0,25}tax(?:es)?|all\s*tax(?:es)?|incl\.?(?:\s*of\s*all\s*tax(?:es)?)?|inclusive(?:\s*of\s*all\s*tax(?:es)?)?)"

MRP_STRICT = [
    MRP_TOKEN + r"[\s:\-;.,/=~]*(?:" + CURRENCY_PAT + r")?[\s:\-;.,/=~]*" + AMT + r"[\s(]*" + TAX_PHRASE,
    MRP_TOKEN + r"[\s.:\-;]*\(" + TAX_PHRASE + r"[\s):\-;.,/=~]*(?:" + CURRENCY_PAT + r")?[\s:\-;.,/=~]*" + AMT,
    r"(?:maximum|max\.?)\s*(?:retail\s*)?price[\s:\-;.,/=~]*(?:" + CURRENCY_PAT + r")?[\s:\-;.,/=~]*" + AMT + r"[\s(]*" + TAX_PHRASE,
    r"(?:" + CURRENCY_PAT + r")\s*" + AMT + r"[\s(]*" + TAX_PHRASE,
]

MRP_LOOSE = [
    MRP_TOKEN + r"[\s:\-;.,/=~]*(?:" + CURRENCY_PAT + r")?[\s:\-;.,/=~]*" + AMT,
    r"(?:" + CURRENCY_PAT + r")\s*" + AMT + r"(?:\s*(?:for|per)\s*[1il\d\s]*[nN])",
]

NETQ_UNIT = r"(\d+(?:\.\d+)?)\s*(kg|kilograms?|kgs|g|grams?|gm|gms|mg|l|ltr|litres?|liters?|ml|cl|m(?!onths?)|cm|mm|nos?\.?|n|units?|patches?|pads?|sachets?|tablets?|capsules?|strips?|pieces?|pouches?|packs?|sheets?|(?<=\s)9)\b"
NETQ_MULTIPACK = r"(\d+(?:\.\d+)?\s*(?:kg|g|ml|l|ltr|patches|tablets|sachets|(?<=\s)9))\s*[x×]\s*(\d+)\s*(?:n|nos?|units?|pcs?)?\b"
NETQ_MULTIPACK_ALT = r"(\d+)\s*[x×]\s*(\d+(?:\.\d+)?)\s*(kg|g|ml|l|ltr|(?<=\s)9)\b"

DATE_NUMERIC = r"(?<![\d\-./])(0?[1-9]|1[0-2])\s*[/.\-\\*]\s*(\d{2}|\d{4})(?!\d)"
DATE_MONTHNAME = r"\b(" + MONTH_REGEX_PART + r")[\s.,\-\\*(]*(\d{2,4})\b"
DATE_DMY = r"\b(\d{1,2})\s*[/.\-\\* ]\s*(\d{1,2})\s*[/.\-\\* ]\s*(\d{2,4})\b"
DATE_DMONTHY = r"\b(\d{1,2})[\s.,\-\\*(]*(" + MONTH_REGEX_PART + r")[\s.,\-\\*(]*(\d{2,4})\b"

MFG_KEYWORDS = r"(?:month\s*(?:and|&)?\s*year|date\s*of\s*(?:mfg|manufacture|packing|pkd)|mfg_date|mfg\.?\s*date|mfd\.?\s*date|mfd\s*&?\s*exp|mfg\s*&?\s*exp|mfg|mfd|yfd|dom|pkd|packed|packed\s*on|mfd\.?\s*(?:by|on)|manufacture[d]?|packed\s*by|marketed\s*by|mktd\.?\s*by|imported\s*by|imported\s*&\s*packed|b\.?\s*no\.?|batch|kode\s*produksi|tgl\s*produksi|produksi|tgl\s*pembuatan|pembuatan)"
BB_KEYWORDS = r"(?:best\s*before|use\s*(?:before|defore|by|befor)|exp\b|expiry|exp\.?\s*date|use\s*optimum\s*before|expiry\s*date|exp\s*date|bb\b|b\.b\.|val\b|valid\s*until|baik\s*(?:digunakan\s*)?sebelum|gunakan\s*sebelum|guna\s*(?:sblm|sebelum)|tgl\s*kadalu[aw]rsa)"

ORIGIN_PAT = r"(?:made\s*in|madein|country\s*of\s*origin|origin\s*[:\-]|mfd\s*in|manufactured\s*in|product\s*of|imported\s*from|buatan\s*(?:di)?|diproduksi\s*(?:di)?)\s*[:\-]?\s*([A-Za-z ]{2,30})"
PHONE_PAT = r"(?:\+91[\s\-]?|0)?[6-9]\d{9}\b"
TOLLFREE_PAT = r"\b1800[\s\-]?\d{2,4}[\s\-]?\d{2,4}[\s\-]?\d{0,4}\b"
EMAIL_PAT = r"([a-zA-Z0-9._%+\-]+)\s*@\s*([a-zA-Z0-9.\-]+)\s*(?:\.\s*|\s+(?:\.\s*)?)([a-zA-Z]{2,6})\b"
PIN_PAT = r"\b[1-9][0-9]{2}\s*[0-9]{3}\b"
BATCH_PAT = r"(?:\bbatch\s*(?:no|number|id)?\.?|\blot\s*(?:no|number)?\.?|\b[b8]\.?\s*n[0o])\s*[:.\-#]?\s*([A-Za-z0-9][A-Za-z0-9\-\^]{2,20})"

UNIT_PRICE_PAT = r"(?:unit\s*sale\s*price|usp|u\.s\.p\.?)?\s*[:\-]?\s*(?:₹|rs\.?)?\s*(\d+(?:\.\d{1,2})?)\s*(?:/|per|for)\s*(?:\d+\s*)?(g|kg|ml|l|m|km|unit|nos?|n|pc|9|patch|sachet|tablet)\b"
UNIT_PRICE_SPLIT = r"₹\s*(\d+)\s*\.\s*\.?(\d{1,2})\s*/\s*(g|kg|ml|l|9)\b"
REL_EXPIRY_PAT = r"(?:best\s*before|use\s*(?:before|defore|by|befor)|expiry|exp\.?)\s*(?:within)?\s*[:\-]?\s*(\d{1,2})\s*(mon[a-z]*|months?|yrs?|years?|days?)\b"
EXPIRY_PERIOD_PAT = REL_EXPIRY_PAT

BARCODE_LIKE = re.compile(r"\b\d{7,}\b")

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


# ── Text Helpers ─────────────────────────────────────────────────────────────

def normalize_text(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(DEVANAGARI_DIGITS)
    s = re.sub(r"[र手于天米*](?=\s*\d)", "₹", s)
    s = s.replace("\u20b9", "₹")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def join_lines(lines):
    return [normalize_text(l["text"]) for l in lines]


def line_conf(lines, idx):
    try:
        return float(lines[idx].get("confidence", 0.0))
    except Exception:
        return 0.0


def _conf_for_span(full_text, lines, match):
    target = normalize_text(match.group(0))[:25].lower()
    best = 0.0
    for l in lines:
        t = normalize_text(l["text"]).lower()
        if target[:15] in t or t[:15] in target:
            best = max(best, float(l.get("confidence", 0.0)))
    return best if best > 0 else 0.5


# ── Email Validation Helpers ─────────────────────────────────────────────────

_VALID_EMAIL_SINGLE = {
    "com", "in", "co", "org", "net", "io", "biz", "info",
    "me", "us", "uk", "dev", "asia",
}
_VALID_EMAIL_DOUBLE = {
    "co.in", "com.in", "org.in", "net.in", "co.uk", "gov.in", "ac.in",
}


def _email_domain_valid(e):
    if not e or "@" not in e:
        return False
    domain = e.rsplit("@", 1)[-1].lower().strip(".")
    parts = [p for p in domain.split(".") if p]
    if len(parts) < 2:
        return False
    if ".".join(parts[-2:]) in _VALID_EMAIL_DOUBLE:
        return True
    return parts[-1] in _VALID_EMAIL_SINGLE


def _repair_email_tld(e):
    """Fix classic OCR/typo TLD slips (.con -> .com, .cm -> .com, ...)."""
    if not e:
        return e
    low = e.lower()
    for bad, good in (
        ("con", "com"), ("cam", "com"), ("comm", "com"),
        ("orn", "org"), ("ogr", "org"),
        ("nat", "net"), ("nt", "net"),
        ("ini", "info"),
    ):
        suffix = "." + bad
        if low.endswith(suffix):
            return e[: -len(bad)] + good
    return e


def _clean_email(e):
    """Repair near-miss TLDs, then reject emails with impossible domains."""
    if not e:
        return None
    e = _repair_email_tld(e)
    return e if _email_domain_valid(e) else None


def _strip_origin_noise(val):
    """Cut trailing noise words, e.g. 'POLAND CPCB Reg No' -> 'POLAND'."""
    return re.split(
        r"[\s,;:\-–—\.]+(?:cpcb|reg|no|and|by|for|unit|plot|lic|fssai)\b",
        val.strip(), flags=re.IGNORECASE,
    )[0].strip()


# ── MRP Extractor ────────────────────────────────────────────────────────────

def extract_mrp(full_text, lines):
    # Strict matching (with tax-inclusive phrase)
    for pat in MRP_STRICT:
        m = re.search(pat, full_text, flags=re.IGNORECASE)
        if m:
            val = re.sub(r"\s+", "", m.group(1)).replace(",", ".")
            # Validate not a date fragment
            if not re.search(r"/\s*\d{2}", m.group(0)):
                return {
                    "found": True, "value": val,
                    "format_ok": True, "raw": m.group(0),
                    "confidence": _conf_for_span(full_text, lines, m),
                }

    # Loose matching (MRP token + amount)
    for pat in MRP_LOOSE:
        for m in re.finditer(pat, full_text, flags=re.IGNORECASE):
            # Check if this matched digits part of a slash date e.g. "MRP Rs.\n 2 8/12/26"
            after_span = full_text[m.end():m.end() + 15]
            if re.match(r"\s*[/.\-]\s*\d{2}", after_span):
                continue
            val = re.sub(r"\s+", "", m.group(1)).replace(",", ".")
            if len(val) == 1 and val in ("1", "2") and "/" in after_span:
                continue
            window = full_text[max(0, m.start() - 90):m.end() + 90]
            window_flat = re.sub(r"\s+", " ", window)
            tax_nearby = bool(re.search(TAX_PHRASE, window_flat, flags=re.IGNORECASE))
            return {
                "found": True, "value": val,
                "format_ok": tax_nearby, "raw": m.group(0),
                "confidence": _conf_for_span(full_text, lines, m),
            }

    # Embedded price in date/batch lines e.g. "MFG DATE 06/27,*495.00" or "06/27.495.00" or "* 599.00" or "06/27.于495.00"
    m_emb = re.search(r"(?:[,\s./]|^)(?:[rR]2\s*\*|[\*₹Ff~#手于天米]|rs\.?|inr)\s*(\d{2,5}(?:\.\d{2})?)", full_text, re.IGNORECASE)
    if not m_emb:
        m_emb = re.search(r"\b\d{2}[/.\-]\d{2}[.,*~#手于天米Ff\s]+([1-9]\d{1,4}\.\d{2})\b", full_text)
    if m_emb:
        val = m_emb.group(1)
        return {
            "found": True, "value": val,
            "format_ok": bool(re.search(TAX_PHRASE, full_text, re.IGNORECASE)),
            "raw": m_emb.group(0),
            "source": "embedded_price",
            "confidence": 0.85,
        }

    # Split-line / multi-line MRP assembly
    joined = join_lines(lines)
    for i in range(len(joined)):
        line = joined[i]
        if re.search(r"\b(?:mrp|mpp|mbp|m\.r\.p|max(?:imum)?\s*price)\b", line, re.IGNORECASE) or re.search(TAX_PHRASE, line, re.IGNORECASE):
            for j in range(i + 1, min(i + 4, len(joined))):
                nxt = joined[j].strip()
                # Skip quantity lines or per-unit lines like 50g, 200ml, 130g, 9.90/g from being treated as MRP price
                if re.search(r"\b\d+\s*(?:g|gm|gms|ml|kg|ltr|litres?)\b", nxt, re.IGNORECASE) or re.search(r"/\s*(?:g|gm|ml|kg|l|n)\b", nxt, re.IGNORECASE) or re.search(r"\b(?:per|for)\s*(?:g|ml|kg|unit|n)", nxt, re.IGNORECASE):
                    continue
                # Check for currency + amount e.g. "R2 * 599.00" or "*495.00" or "Rs. 35" or "35.00" or "600"
                m_amt = re.search(r"^(?:[rR]2\s*\*?|[\*₹Ff~#手于天米]\s*|\b(?:rs\.?|₹|inr)\s*)?[\s:\-;.,/=~]*" + AMT + r"(?:\s*(?:for|per)\s*[1il\d\s]*[nN]|\s*[/\-])?.*$", nxt, re.IGNORECASE)
                if m_amt:
                    matched_val = re.sub(r"\s+", "", m_amt.group(1)).replace(",", ".")
                    # Avoid grabbing standalone 00, 0, or 1/2 from date lines
                    if matched_val in ("00", "0", "0.0", "0.00"):
                        continue
                    if "/" in nxt and len(matched_val) <= 2:
                        continue
                    # Check if next line is decimal part e.g. line j "600", line j+1 "00"
                    if j + 1 < len(joined) and re.fullmatch(r"\d{2}", joined[j + 1].strip()) and "." not in matched_val:
                        matched_val = f"{matched_val}.{joined[j + 1].strip()}"
                    return {
                        "found": True, "value": matched_val,
                        "format_ok": bool(re.search(TAX_PHRASE, " ".join(joined[max(0, i-1):j+2]), re.IGNORECASE)),
                        "raw": f"{joined[i]} | {nxt}",
                        "source": "split_line",
                        "confidence": max(0.6, min(line_conf(lines, i), line_conf(lines, j))),
                    }

    # Inkjet standalone price e.g. "80/-" or "₹ 470/-" or "40/-" or "599/-"
    m_ink = re.search(r"(?:₹|rs\.?|[#*米]\s*|\b)(\d{2,5})\s*[/]\s*[\-–—]", full_text, re.IGNORECASE)
    if m_ink:
        val = m_ink.group(1)
        # Strip OCR leading noise if number is abnormally long like 780/- for 80/-
        if len(val) >= 3 and val.startswith("7") and int(val) > 500 and not re.search(r"\b" + val, full_text):
            val = val[1:]
        return {
            "found": True, "value": val,
            "format_ok": False, "raw": m_ink.group(0),
            "source": "inkjet_assembly",
            "confidence": 0.65,
        }

    # Book / ISBN adjacent price e.g. "ISBN 978-1-3985-3012-6 ... 9.99" or "£9.99" or "€9.99" or "$12.99"
    if re.search(r"\bisbn\b", full_text, re.IGNORECASE):
        m_book_price = re.search(r"(?:[£€$\*]\s*|eur\s*|gbp\s*|usd\s*|(?<=\b))\s*([1-9]\d{0,3}\.\d{2})\b", full_text, re.IGNORECASE)
        if m_book_price:
            return {
                "found": True, "value": m_book_price.group(1),
                "format_ok": True, "raw": m_book_price.group(0),
                "source": "isbn_book_price",
                "confidence": 0.75,
            }

    return {"found": False, "confidence": 0.0}


# ── Net Quantity Extractor ───────────────────────────────────────────────────

def _is_nutrition_line(line_text):
    low = line_text.lower()
    return any(w in low for w in NUTRITION_WORDS)


def _qty_from_line(line_text):
    if _is_nutrition_line(line_text):
        return None
    if BARCODE_LIKE.search(line_text):
        return None
    compact = re.sub(r"[^0-9]", "", line_text)
    if len(compact) >= 6 and len(compact) / max(1, len(line_text)) > 0.5:
        return None
    m = re.search(NETQ_UNIT, line_text, flags=re.IGNORECASE)
    if not m:
        return None
    if float(m.group(1)) <= 0:
        return None
    if m.group(2).lower() == "9" and re.search(r"\d{1,2}\s*/\s*\d{1,4}", line_text):
        return None
    after = line_text[m.end():m.end() + 2]
    if after.startswith("."):
        return None
    return m


def extract_net_quantity(full_text, lines):
    joined = join_lines(lines)
    lowered_lines = [l.lower() for l in joined]
    best = None

    # Pass 1: Look for explicit ANCHORED net quantity (e.g. "NET WEIGHT: 132g" or line i "NET WEIGHT:", line i+1 "132g")
    for i, line in enumerate(lowered_lines):
        if not any(re.search(p, line, re.IGNORECASE) for p in ANCHOR_PATTERNS):
            continue
        if _is_nutrition_line(line) or BARCODE_LIKE.search(line):
            continue

        # Check same line
        m_same = _qty_from_line(joined[i])
        if m_same:
            cand = _build_qty(m_same, "anchored_same_line", joined[i], lines, i)
            if best is None or _qty_rank(cand) > _qty_rank(best):
                best = cand
                continue

        # Check next 1-2 lines for anchored value
        for j in (i + 1, i + 2):
            if j >= len(joined):
                break
            nxt = joined[j].strip()
            if _is_nutrition_line(nxt) or BARCODE_LIKE.search(nxt):
                continue
            m_next = re.search(NETQ_UNIT, nxt, re.IGNORECASE)
            if m_next:
                cand = _build_qty(m_next, "anchored_next_line", f"{joined[i]} | {nxt}", lines, j)
                if best is None or _qty_rank(cand) > _qty_rank(best):
                    best = cand
                break
            if re.fullmatch(r"[₹Rs ]*\d{1,4}(?:\.\d{1,2})?", nxt):
                unit = "ml" if re.search(r"vol", line) else ("g" if re.search(r"\bwt|weight", line) else "N")
                cand = {
                    "found": True,
                    "value": float(re.sub(r"[^\d.]", "", nxt)),
                    "unit": unit,
                    "source": "anchored_next_line",
                    "raw": f"{joined[i]} | {nxt}",
                    "multipack": None,
                    "confidence": max(line_conf(lines, i), line_conf(lines, j)) * 0.9,
                    "_start": 0, "_end": 1, "_line_idx": j,
                }
                if best is None or _qty_rank(cand) > _qty_rank(best):
                    best = cand
                break

    # Pass 2: Unanchored lines (only if no anchored net weight found)
    if best is None:
        for i, line in enumerate(joined):
            if _is_nutrition_line(line):
                continue
            # Also check if adjacent lines have nutrition tokens
            prev_line = lowered_lines[i-1] if i > 0 else ""
            next_line = lowered_lines[i+1] if i + 1 < len(lowered_lines) else ""
            if any(w in prev_line or w in next_line for w in ("sugar", "fat", "protein", "carb", "energy", "sodium", "%rda", "serving")):
                continue
            m = _qty_from_line(line)
            if not m:
                continue
            cand = _build_qty(m, "same_line", line, lines, i)
            if best is None or _qty_rank(cand) > _qty_rank(best):
                best = cand

    # Fallback: "Pack of N"
    if best is None:
        pack_m = re.search(r"\bpack(?:age)?\s+of\s+(\d+)\b", full_text, re.IGNORECASE)
        if pack_m:
            val = int(pack_m.group(1))
            conf = _conf_for_span(full_text, lines, pack_m)
            best = {
                "found": True, "value": float(val), "unit": "N",
                "source": "pack_of", "raw": pack_m.group(0),
                "multipack": None, "confidence": conf,
                "_start": pack_m.start(), "_end": pack_m.end(), "_line_idx": None,
            }

    # Book ISBN fallback (single book / copy)
    if best is None and re.search(r"\bisbn\b", full_text, re.IGNORECASE):
        best = {
            "found": True, "value": 1.0, "unit": "N",
            "source": "isbn_book_unit", "raw": "1 Book",
            "multipack": None, "confidence": 0.8,
            "_start": 0, "_end": 1, "_line_idx": None,
        }

    if best is None:
        return {"found": False, "confidence": 0.0}

    result = best

    # Multipack detection e.g. "22 g x 6 N" or "6 x 22 g"
    mp = re.search(NETQ_MULTIPACK, full_text, flags=re.IGNORECASE)
    if mp:
        result["multipack"] = {"raw": mp.group(0)}
    else:
        mp2 = re.search(NETQ_MULTIPACK_ALT, full_text, flags=re.IGNORECASE)
        if mp2:
            result["multipack"] = {"raw": mp2.group(0)}

    forbidden = []
    region = full_text[max(0, result.get("_start", 0) - 60):result.get("_end", 1) + 60].lower()
    for w in FORBIDDEN_WORDS:
        if w in region:
            forbidden.append(w)
    if forbidden:
        result["forbidden_words_nearby"] = forbidden

    lowered = full_text.lower()
    if any(w in lowered for w in WHEN_PACKED_WORDS):
        result["when_packed_qualifier"] = True

    result.pop("_start", None)
    result.pop("_end", None)
    result.pop("_line_idx", None)
    return result


def _build_qty(m, quality, source_text, lines, line_idx):
    value, unit_raw = m.group(1), m.group(2).lower().rstrip(".")
    if unit_raw == "9":
        unit_raw = "g"
    unit = UNIT_MAP.get(unit_raw, unit_raw)
    conf = line_conf(lines, line_idx) if line_idx is not None else _conf_for_span(source_text, lines, m)
    return {
        "found": True, "value": float(value), "unit": unit,
        "source": quality, "raw": m.group(0),
        "multipack": None,
        "confidence": conf,
        "_start": m.start(), "_end": m.end(), "_line_idx": line_idx,
    }


def _qty_rank(q):
    quality_rank = {
        "anchored_same_line": 4,
        "anchored_next_line": 4,
        "same_line": 2,
        "window_anchored": 1,
        "window": 0,
        "pack_of": 2,
    }
    unit_bonus = 1 if q.get("unit") in STRONG_UNITS else 0
    return (quality_rank.get(q.get("source"), 0) + unit_bonus, q.get("confidence", 0))


# ── Dates Extractor (Manufacture Date & Best Before) ─────────────────────────

def _parse_date_match(day, month_token, year_val):
    try:
        yr = int(year_val)
        if yr < 100:
            yr += 2000
        if isinstance(month_token, str):
            mon_key = month_token.lower()[:3]
            mon = MONTHS.get(mon_key, 1)
        else:
            mon = int(month_token)
        d = int(day) if day is not None else None
        res = {"month": mon, "year": yr}
        if d is not None and 1 <= d <= 31:
            res["day"] = d
        return res
    except Exception:
        return None


def extract_dates(full_text, lines):
    mfg = None
    bb = None
    joined = join_lines(lines)
    now_year = datetime.now().year

    # 0. Combined Mfg & Exp strings e.g. "03725808/27" or "03/25 & 08/27" or "03/25-08/27"
    m_dual = re.search(r"(\d{1,2})\s*[/7.\-]\s*(\d{2})\s*[\s&8\-/]+\s*(\d{1,2})\s*[/7.\-]\s*(\d{2})", full_text)
    if m_dual:
        d1 = _parse_date_match(None, m_dual.group(1), m_dual.group(2))
        d2 = _parse_date_match(None, m_dual.group(3), m_dual.group(4))
        if d1 and d2:
            d1["raw"] = f"{m_dual.group(1)}/{m_dual.group(2)}"
            d1["confidence"] = 0.8
            d2["raw"] = f"{m_dual.group(3)}/{m_dual.group(4)}"
            d2["confidence"] = 0.8
            mfg = d1
            bb = d2

    # 0b. Embedded MFD in token like "B538MFD.11/25" or "MFD.11/25"
    if not mfg:
        m_mfd = re.search(r"(?:mfg|mfd|pkd|dom)[.:\s\-_]*(\d{1,2})\s*[/.\-]\s*(\d{2,4})", full_text, re.IGNORECASE)
        if m_mfd:
            dm = _parse_date_match(None, m_mfd.group(1), m_mfd.group(2))
            if dm:
                dm["raw"] = m_mfd.group(0)
                dm["confidence"] = _conf_for_span(full_text, lines, m_mfd)
                mfg = dm

    # 1. MFG anchored searches
    if not mfg:
        # DD MMM YYYY (e.g. MFD: 12 JAN 2026)
        m = re.search(MFG_KEYWORDS + r"[^\d]{0,45}?" + DATE_DMONTHY, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_DMONTHY, m.group(0), re.IGNORECASE)
            mfg = _parse_date_match(dm.group(1), dm.group(2), dm.group(3))
            if mfg:
                mfg["raw"] = m.group(0)
                mfg["confidence"] = _conf_for_span(full_text, lines, m)

    # DD-MM-YYYY (e.g. Mfg date: 10-10-2025 or 05 03.26)
    if not mfg:
        m = re.search(MFG_KEYWORDS + r"[^\d]{0,45}?" + DATE_DMY, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_DMY, m.group(0), re.IGNORECASE)
            mfg = _parse_date_match(dm.group(1), dm.group(2), dm.group(3))
            if mfg:
                mfg["raw"] = m.group(0)
                mfg["confidence"] = _conf_for_span(full_text, lines, m)

    # MMM YYYY / MM-YYYY anchored
    if not mfg:
        m = re.search(MFG_KEYWORDS + r"[^\d]{0,45}?" + DATE_MONTHNAME, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_MONTHNAME, m.group(0), re.IGNORECASE)
            mfg = _parse_date_match(None, dm.group(1), dm.group(2))
            if mfg:
                mfg["raw"] = m.group(0)
                mfg["confidence"] = _conf_for_span(full_text, lines, m)

    if not mfg:
        m = re.search(MFG_KEYWORDS + r"[^\d]{0,45}?" + DATE_NUMERIC, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_NUMERIC, m.group(0), re.IGNORECASE)
            mfg = _parse_date_match(None, dm.group(1), dm.group(2))
            if mfg:
                mfg["raw"] = m.group(0)
                mfg["confidence"] = _conf_for_span(full_text, lines, m)

    # 2. Best Before / Expiry anchored searches
    if not bb:
        # DD MMM YYYY (e.g. EXP: 08 NOV 2026)
        m = re.search(BB_KEYWORDS + r"[^\d]{0,45}?" + DATE_DMONTHY, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_DMONTHY, m.group(0), re.IGNORECASE)
            bb = _parse_date_match(dm.group(1), dm.group(2), dm.group(3))
            if bb:
                bb["raw"] = m.group(0)
                bb["confidence"] = _conf_for_span(full_text, lines, m)

    # DD-MM-YYYY (e.g. Exp date: 09-10-2027 or 05.06.27)
    if not bb:
        m = re.search(BB_KEYWORDS + r"[^\d]{0,45}?" + DATE_DMY, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_DMY, m.group(0), re.IGNORECASE)
            bb = _parse_date_match(dm.group(1), dm.group(2), dm.group(3))
            if bb:
                bb["raw"] = m.group(0)
                bb["confidence"] = _conf_for_span(full_text, lines, m)

    # Relative expiry e.g. "36 months" / "USE DEFORE 36 MONIHS"
    if not bb:
        m = re.search(REL_EXPIRY_PAT, full_text, flags=re.IGNORECASE)
        if m:
            bb = {
                "found": True, "relative": f"{m.group(1)} {m.group(2)}",
                "months": int(m.group(1)) if "mon" in m.group(2).lower() else None,
                "years": int(m.group(1)) if "year" in m.group(2).lower() or "yr" in m.group(2).lower() else None,
                "raw": m.group(0),
                "confidence": _conf_for_span(full_text, lines, m),
            }

    # MMM YYYY / MM-YYYY
    if not bb:
        m = re.search(BB_KEYWORDS + r"[^\d]{0,45}?" + DATE_MONTHNAME, full_text, flags=re.IGNORECASE)
        if m:
            dm = re.search(DATE_MONTHNAME, m.group(0), re.IGNORECASE)
            bb = _parse_date_match(None, dm.group(1), dm.group(2))
            if bb:
                bb["raw"] = m.group(0)
                bb["confidence"] = _conf_for_span(full_text, lines, m)

    # If mfg was captured but has a future year (e.g. 2027), reassign to bb (best before/expiry)
    if mfg and mfg.get("year", 0) > now_year and not bb:
        bb = mfg
        mfg = None

    # Check for mfg dates in batch/inkjet strings e.g. "BR2E1679.07/25" -> 07/25
    if not mfg:
        for m_batch_date in re.finditer(r"(?:[A-Za-z0-9\-_.]|^)(0[1-9]|1[0-2])[/.\-](\d{2})\b", full_text):
            bd = _parse_date_match(None, m_batch_date.group(1), m_batch_date.group(2))
            if bd and MIN_VALID_YEAR <= bd.get("year", 0) <= now_year:
                bd["raw"] = m_batch_date.group(0)
                bd["confidence"] = 0.75
                mfg = bd
                break

    # Multi-line inspection for line i: BB_KEYWORD, line i+1: date
    if not bb:
        for i in range(len(joined) - 1):
            if re.search(BB_KEYWORDS, joined[i], re.IGNORECASE):
                for j in range(i + 1, min(i + 4, len(joined))):
                    nxt = joined[j].strip()
                    m_d = re.search(DATE_DMY, nxt, re.IGNORECASE) or re.search(DATE_NUMERIC, nxt, re.IGNORECASE)
                    if m_d:
                        dm = m_d
                        if len(dm.groups()) == 3:
                            bb = _parse_date_match(dm.group(1), dm.group(2), dm.group(3))
                        else:
                            bb = _parse_date_match(None, dm.group(1), dm.group(2))
                        if bb:
                            bb["raw"] = f"{joined[i]} | {nxt}"
                            bb["confidence"] = max(line_conf(lines, i), line_conf(lines, j))
                        break
                if bb:
                    break

    # 3. Split-line & unanchored assembly for standalone date stamps (e.g. cap/bottom faces)
    all_found_dates = []
    for match in re.finditer(DATE_DMONTHY, full_text, re.IGNORECASE):
        pd = _parse_date_match(match.group(1), match.group(2), match.group(3))
        if pd:
            pd["raw"] = match.group(0)
            pd["conf"] = _conf_for_span(full_text, lines, match)
            all_found_dates.append(pd)

    for match in re.finditer(DATE_DMY, full_text, re.IGNORECASE):
        pd = _parse_date_match(match.group(1), match.group(2), match.group(3))
        if pd:
            pd["raw"] = match.group(0)
            pd["conf"] = _conf_for_span(full_text, lines, match)
            all_found_dates.append(pd)

    for match in re.finditer(DATE_MONTHNAME, full_text, re.IGNORECASE):
        pd = _parse_date_match(None, match.group(1), match.group(2))
        if pd:
            pd["raw"] = match.group(0)
            pd["conf"] = _conf_for_span(full_text, lines, match)
            all_found_dates.append(pd)

    for match in re.finditer(DATE_NUMERIC, full_text, re.IGNORECASE):
        pd = _parse_date_match(None, match.group(1), match.group(2))
        if pd:
            pd["raw"] = match.group(0)
            pd["conf"] = _conf_for_span(full_text, lines, match)
            all_found_dates.append(pd)

    # Filter invalid years
    valid_dates = [d for d in all_found_dates if MIN_VALID_YEAR <= d.get("year", 0) <= MAX_VALID_YEAR]

    # Assign dates based on chronological order and future year logic
    if valid_dates:
        valid_dates.sort(key=lambda x: (x.get("year", 9999), x.get("month", 1), x.get("day", 1)))
        unique_dates = []
        for vd in valid_dates:
            if not any(u.get("year") == vd.get("year") and u.get("month") == vd.get("month") for u in unique_dates):
                unique_dates.append(vd)

        if not mfg and not bb:
            if len(unique_dates) >= 2:
                mfg = dict(unique_dates[0])
                mfg["confidence"] = mfg.get("conf", 0.7)
                bb = dict(unique_dates[-1])
                bb["confidence"] = bb.get("conf", 0.7)
            elif len(unique_dates) == 1:
                single = dict(unique_dates[0])
                single["confidence"] = single.get("conf", 0.7)
                if single.get("year", 0) > now_year:
                    bb = single
                else:
                    mfg = single
        elif not mfg and unique_dates:
            for ud in unique_dates:
                if bb.get("year") is None or (ud.get("year", 9999), ud.get("month", 1)) <= (bb.get("year", 0), bb.get("month", 1)):
                    mfg = dict(ud)
                    mfg["confidence"] = mfg.get("conf", 0.7)
                    break
        elif not bb and unique_dates:
            for ud in reversed(unique_dates):
                if mfg.get("year") is None or (ud.get("year", 0), ud.get("month", 1)) >= (mfg.get("year", 0), mfg.get("month", 1)):
                    bb = dict(ud)
                    bb["confidence"] = bb.get("conf", 0.7)
                    break

    result = {}

    if mfg and MIN_VALID_YEAR <= mfg.get("year", 0) <= now_year + 1:
        mfg["found"] = True
        result["manufacture_date"] = mfg
    else:
        result["manufacture_date"] = {"found": False, "confidence": 0.0}

    if bb and (bb.get("year") is None or MIN_VALID_YEAR <= bb["year"] <= MAX_VALID_YEAR):
        bb["found"] = True
        result["best_before"] = bb
    else:
        result["best_before"] = {"found": False, "confidence": 0.0}

    return result


# ── Country of Origin Extractor ──────────────────────────────────────────────

def extract_origin(full_text, lines):
    m = re.search(ORIGIN_PAT, full_text, flags=re.IGNORECASE)
    if m:
        raw_val = m.group(1).strip()
        val = _strip_origin_noise(raw_val)
        if len(val) >= 2:
            canon = _canonical_country(val)
            if canon:
                return {
                    "found": True, "value": canon,
                    "raw": m.group(0), "confidence": _conf_for_span(full_text, lines, m),
                }

    # Generic search for standalone "MADE IN <Country>" — allows multi-word
    # countries like SRI LANKA / UNITED STATES, with the same noise stripping.
    m2 = re.search(r"\bmade\s*in\s+([A-Za-z][A-Za-z ]{1,29})", full_text, re.IGNORECASE)
    if m2:
        raw_v = _strip_origin_noise(m2.group(1))
        if len(raw_v) >= 2:
            canon = _canonical_country(raw_v)
            if canon:
                return {
                    "found": True, "value": canon,
                    "raw": m2.group(0), "confidence": _conf_for_span(full_text, lines, m2),
                }

    # Standalone country keyword fallback across the complete international vocabulary
    for c in KNOWN_COUNTRIES:
        # Ignore 2-letter tokens (e.g. 'uk', 'us', 'in') to prevent false-positive substring matches
        if len(c) <= 2:
            continue
        if re.search(r"\b" + re.escape(c) + r"\b", full_text, re.IGNORECASE):
            return {
                "found": True, "value": c.upper(),
                "raw": c.upper(),
                "confidence": 0.6,
            }

    return {"found": False, "confidence": 0.0}


# ── Manufacturer & Address Extractor ─────────────────────────────────────────

def extract_manufacturer(full_text, lines):
    lowered = full_text.lower()

    # Anchor keywords
    mfr_keywords = [
        "manufactured & packed by", "manufactured and packed by",
        "manufactured by", "mfd. by", "mfd by", "mfg. by", "mfg by",
        "mid by", "mld by", "mktd. by", "mktd by", "marketed by",
        "packed by", "imported in india by", "imported by", "sold by",
        "distributed by", "mktg by", "packer :", "packer:", "producer :",
        "marketedby:", "marketedby", "manufactured&packedby:", "manufactured&packedby",
        "manufacturedby:", "manufacturedby", "mfdby:", "mfdby", "mfgby:", "mfgby",
        "published by", "publisher:", "publisher", "simon & schuster", "simon and schuster",
        "simonandschuster", "penguin", "harpercollins", "hachette", "bloomsbury",
        "diproduksi oleh", "diproduksi:", "diproduksi", "fabrique par",
    ]

    best_idx = None
    for kw in mfr_keywords:
        i = lowered.find(kw)
        if i >= 0:
            if best_idx is None or i < best_idx:
                best_idx = i

    # If no keyword anchor, look for business entity suffixes (Pvt Ltd, Limited, GmbH, etc.)
    if best_idx is None:
        m_entity = re.search(
            r"\b[A-Za-z0-9\s.,&\-]{3,60}?\b(?:pvt\.?\s*ltd\.?|private\s*limited|ltd\.?|limited|llp|inc\.?|corp\.?|corporation|gmbh|sp\.\s*z\s*o\.\s*o\.|co\.\s*ltd\.?|co\.,\s*ltd|industries|laboratories|enterprises|exports|overseas)\b",
            full_text, re.IGNORECASE
        )
        if m_entity:
            best_idx = m_entity.start()

    if best_idx is None:
        return {"found": False, "confidence": 0.0}

    block = full_text[best_idx:best_idx + 220]
    pin = re.search(PIN_PAT, block)

    return {
        "found": True,
        "raw": block[:200].strip(),
        "has_pin": bool(pin),
        "pin": re.sub(r"\s+", "", pin.group(0)) if pin else None,
        "confidence": 0.85 if pin else 0.65,
    }


# ── Consumer Care Extractor ──────────────────────────────────────────────────

def extract_consumer_care(full_text, lines):
    phone = re.search(TOLLFREE_PAT, full_text) or re.search(PHONE_PAT, full_text)

    # Email extraction with space normalization before @ and fallback OCR repair
    email = re.search(EMAIL_PAT, full_text)
    email_val = None
    if email:
        email_val = f"{email.group(1).replace(' ', '')}@{email.group(2).replace(' ', '')}.{email.group(3)}"
    else:
        m_mail = re.search(r"(?:email|e-mail|mail\s*to)[\s:\-;]*([a-zA-Z0-9._%+\-]+(?:@|[0oO])[a-zA-Z0-9.\-]+\s*(?:\.\s*|\s+)[a-zA-Z]{2,6})", full_text, re.IGNORECASE)
        if m_mail:
            em_raw = m_mail.group(1).replace(" ", "")
            email_val = re.sub(r"[0oO](?=[a-zA-Z0-9]+\.[a-zA-Z]{2,6})", "@", em_raw)

    # Repair near-miss TLDs and drop emails with impossible domains
    # (e.g. "e@DXAXETIRX.LTD" must not count as a valid contact email)
    email_val = _clean_email(email_val)

    has_contact_anchor = any(
        w in full_text.lower()
        for w in [
            "consumer care", "customer care", "feedback", "query", "queries",
            "contact us", "toll free", "care@", "layanan konsumen", "suara konsumen",
            "hubungi kami", "service client", "customer service",
        ]
    )

    if phone or email_val or has_contact_anchor:
        return {
            "found": True,
            "phone": phone.group(0) if phone else None,
            "email": email_val,
            "has_phone": bool(phone),
            "has_email": bool(email_val),
            "confidence": 0.9 if (phone and email_val) else (0.7 if (phone or email_val) else 0.55),
        }

    return {"found": False, "confidence": 0.0}


# ── Unit Sale Price Extractor ────────────────────────────────────────────────

def extract_unit_price(full_text, lines):
    # 1. Explicit printed unit sale price
    m = re.search(UNIT_PRICE_SPLIT, full_text, flags=re.IGNORECASE)
    if m:
        per = m.group(3).lower()
        if per == "9":
            per = "g"
        value = float(f"{m.group(1)}.{m.group(2)}")
        return {
            "found": True, "value": value, "per_unit": per,
            "raw": m.group(0), "confidence": _conf_for_span(full_text, lines, m),
        }

    # Concatenated USP like "USP1.33/g", "USP#1.33/g", "USP±1.33/g"
    m_usp = re.search(r"\busp[#±₹Ff*Rs.\s:\-]*(\d+(?:\.\d{1,2})?)\s*/\s*(g|kg|ml|l|m|km|unit|nos?|n|pc|9|patch|sachet|tablet)\b", full_text, re.IGNORECASE)
    if m_usp:
        per = m_usp.group(2).lower()
        if per in ("in", "n", "nos", "no", "pc", "pcs", "units", "unit"):
            per = "N"
        elif per == "9":
            per = "g"
        return {
            "found": True, "value": float(m_usp.group(1)), "per_unit": per,
            "raw": m_usp.group(0), "confidence": 0.85,
        }

    # Inkjet standalone USP like "R0.62/g", "#0.62/g", "0.62/g", "9.90/g", "{9.90/g", "/-0.62/g"
    m_ink_usp = re.search(r"(?:[rRfF#*₹{/\-]\s*|\b)(\d+\.\d{1,2})\s*/\s*(g|kg|ml|l|m|unit|nos?|n|pc|9)\b", full_text, re.IGNORECASE)
    if m_ink_usp:
        per = m_ink_usp.group(2).lower()
        if per == "9":
            per = "g"
        return {
            "found": True, "value": float(m_ink_usp.group(1)), "per_unit": per,
            "raw": m_ink_usp.group(0), "confidence": 0.75,
        }

    m2 = re.search(UNIT_PRICE_PAT, full_text, flags=re.IGNORECASE)
    if m2:
        per = m2.group(2).lower()
        if per in ("in", "n", "nos", "no", "pc", "pcs", "units", "unit"):
            per = "N"
        elif per == "9":
            per = "g"
        raw_num = m2.group(1)
        has_currency = bool(re.match(r"^\s*(?:₹|rs\.?)", m2.group(0).strip(), re.IGNORECASE))
        has_decimal = "." in raw_num
        if has_currency or has_decimal or float(raw_num) < 10:
            return {
                "found": True, "value": float(raw_num), "per_unit": per,
                "raw": m2.group(0), "confidence": _conf_for_span(full_text, lines, m2),
            }

    # Multi-line USP assembly (line i has USP, line i+1 has amount and unit)
    joined = join_lines(lines)
    for i in range(len(joined) - 1):
        if re.search(r"\b(?:usp|u\.s\.p\.?|unit\s*sale\s*price)\b", joined[i], re.IGNORECASE):
            for j in range(i + 1, min(i + 3, len(joined))):
                nxt = joined[j].strip()
                m_u = re.search(r"[₹Ff\s]*(?:rs\.?|₹)?[\s:\-]*(\d+(?:\.\d{1,2})?)\s*(?:for|per|/)\s*(?:[1il\d\s]*)?([a-zA-Z9]{1,6})\b", nxt, re.IGNORECASE)
                if m_u:
                    per = m_u.group(2).lower()
                    if per in ("in", "n", "nos", "no", "pc", "pcs", "units", "unit"):
                        per = "N"
                    elif per == "9":
                        per = "g"
                    return {
                        "found": True, "value": float(m_u.group(1)), "per_unit": per,
                        "raw": f"{joined[i]} | {nxt}", "confidence": 0.8,
                    }

    # 2. Derived from MRP and Net Qty
    mrp_field = extract_mrp(full_text, lines)
    nq_field = extract_net_quantity(full_text, lines)
    if mrp_field.get("found") and nq_field.get("found"):
        try:
            mrp_val = float(mrp_field["value"])
            nq_val = float(nq_field["value"])
            unit = nq_field.get("unit", "g")
            if nq_val > 0:
                calc_usp = round(mrp_val / nq_val, 2)
                return {
                    "found": True,
                    "value": calc_usp,
                    "per_unit": unit,
                    "raw": f"₹ {calc_usp} / {unit} (derived from MRP ₹{mrp_val} / {nq_val}{unit})",
                    "derived": True,
                    "confidence": 0.75,
                }
        except Exception:
            pass

    return {"found": False, "confidence": 0.0}


# ── Batch Number Extractor ───────────────────────────────────────────────────

def extract_batch(full_text, lines):
    pat = re.compile(BATCH_PAT, re.IGNORECASE)
    for m in pat.finditer(full_text):
        # Guard against address terms leaking in (e.g. "Plot No. F13").
        # Look at whatever sits immediately before the match.
        prefix = full_text[max(0, m.start() - 12):m.start()].lower().rstrip()
        if prefix.endswith((
            "plot", "plot no", "plot no.", "plot.", "slot", "block",
            "survey", "khasra", "door", "flat", "house", "street", "ward",
        )):
            continue
        code = re.sub(r"[\s\^]+", "", m.group(1))
        if len(code) < 3:
            continue
        # Reject obvious non-batch numerics: PIN codes and mobile numbers
        if re.fullmatch(r"\d{6}", code):
            continue
        if re.fullmatch(r"[6-9]\d{9}", code):
            continue
        return {
            "found": True, "value": code, "raw": m.group(0),
            "confidence": _conf_for_span(full_text, lines, m),
        }
    return {"found": False, "confidence": 0.0}


# ── All Fields Orchestrator ──────────────────────────────────────────────────

def extract_all(lines):
    full_text = "\n".join(join_lines(lines))
    fields = {}
    fields["mrp"] = extract_mrp(full_text, lines)
    fields["net_quantity"] = extract_net_quantity(full_text, lines)
    fields.update(extract_dates(full_text, lines))
    fields["country_of_origin"] = extract_origin(full_text, lines)
    fields["manufacturer"] = extract_manufacturer(full_text, lines)
    fields["consumer_care"] = extract_consumer_care(full_text, lines)
    fields["unit_sale_price"] = extract_unit_price(full_text, lines)
    fields["batch_no"] = extract_batch(full_text, lines)
    return fields
