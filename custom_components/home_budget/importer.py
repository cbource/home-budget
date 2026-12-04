"""Read statement files into plain rows. Pure Python (pypdf only for PDFs).

A row is {"date", "text", "detail", "amount", "balance", "section"} with money
in integer cents, negative for money leaving the account. Nothing is stored
here; the owner checks a preview before anything is kept.
"""

from __future__ import annotations

import csv
import io
import re
import statistics
import zipfile
from datetime import date, timedelta
from xml.etree import ElementTree

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 20_000
MAX_UNZIPPED = 60 * 1024 * 1024
MAX_PDF_PAGES = 200

MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "jan january januar janvier ene enero", "feb february februar février fevrier febrero",
            "mar march märz maerz mars marzo", "apr april avril abril", "may mai mayo", "jun june juni juin junio",
            "jul july juli juillet julio", "aug august août aout agosto", "sep sept september septembre septiembre",
            "oct october oktober octobre octubre", "nov november novembre noviembre",
            "dec december dezember décembre decembre diciembre",
        ),
        start=1,
    )
    for name in names.split()
}
ERAS = {"R": 2018, "令和": 2018, "H": 1988, "平成": 1988}

HEADERS = {
    "date": ["completed date", "transaction date", "booking date", "posting date", "posted date", "value date", "date",
             "buchungstag", "buchungsdatum", "valutadatum", "datum", "date opération", "date operation", "data",
             "fecha", "交易时间", "交易日期", "记账日期", "日付", "取引日", "年月日", "お取引日", "started date"],
    "description": ["description", "details", "narrative", "transaction description", "payee", "merchant", "name",
                    "memo", "reference", "verwendungszweck", "buchungstext", "beschreibung", "libellé", "libelle",
                    "descrizione", "concepto", "omschrijving", "交易对方", "商品说明", "商品", "摘要", "お取引内容",
                    "取引内容", "内容", "摘要内容"],
    "amount": ["amount", "transaction amount", "betrag", "umsatz", "montant", "importo", "importe", "bedrag",
               "金额", "金额(元)", "金額", "取引金額"],
    "debit": ["debit", "debit amount", "paid out", "money out", "withdrawal", "withdrawals", "out", "soll", "débit",
              "支出", "支出金额", "出金", "出金金額", "お支払金額", "お引出し", "支払金額"],
    "credit": ["credit", "credit amount", "paid in", "money in", "deposit", "deposits", "in", "haben", "crédit",
               "收入", "收入金额", "入金", "入金金額", "お預り金額", "お預入れ", "預入金額"],
    "balance": ["balance", "running balance", "account balance", "saldo", "solde", "余额", "账户余额", "残高", "差引残高"],
    "direction": ["收/支", "dr/cr", "credit debit indicator", "soll/haben", "type of transaction"],
    "fee": ["fee"],
    "state": ["state", "status", "当前状态", "交易状态"],
    "currency": ["currency", "währung", "waehrung", "devise", "币种", "通貨"],
    "section": ["product", "account"],
}
OUT_WORDS = ("支出", "debit", "dr", "soll", "out")
IN_WORDS = ("收入", "credit", "cr", "haben", "in")
FAILED = ("declined", "failed", "reverted", "pending", "cancelled", "canceled", "交易关闭")

IBAN = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
CARD = re.compile(r"\b\d{4,6}[*xX•]{3,}\d{2,4}\b")
LONG_NUMBER = re.compile(r"\d{8,}")


def scrub(text: str) -> str:
    """Keep names, drop account, card and reference numbers."""
    text = CARD.sub("…", IBAN.sub("…", text or ""))
    return re.sub(r"\s+", " ", LONG_NUMBER.sub("…", text)).strip()[:160]


# --- numbers and dates -------------------------------------------------------


def guess_decimal(samples: list[str]) -> tuple[str, bool]:
    """Return (decimal separator, whether that was a guess)."""
    votes = {".": 0, ",": 0}
    for raw in samples:
        digits = re.sub(r"[^\d.,]", "", raw)
        if "." in digits and "," in digits:
            votes[digits[max(digits.rfind("."), digits.rfind(","))]] += 3
        elif match := re.search(r"[.,](\d+)$", digits):
            if len(match[1]) in (1, 2):
                votes[digits[match.start()]] += 1
    if votes["."] == votes[","]:
        return ".", bool(samples) and any("." in s or "," in s for s in samples)
    return max(votes, key=votes.get), False


def parse_amount(raw: str, decimal: str = ".") -> int | None:
    text = (raw or "").strip().replace("−", "-").replace(" ", " ")
    if not text or not re.search(r"\d", text):
        return None
    negative = bool(re.search(r"^\(.*\)$|[△▲]|-|\bDR\b|\bD$", text, re.I))
    body = re.sub(r"[^\d.,]", "", text)
    other = "," if decimal == "." else "."
    body = body.replace(other, "").replace(decimal, ".")
    if body.count(".") > 1 or not body.strip("."):
        return None
    value = round(float(body) * 100)
    return -value if negative else value


def date_parts(raw: str) -> tuple | None:
    """("ymd", y, m, d) when unambiguous, ("xx", a, b, y) when day/month order is open."""
    text = (raw or "").strip().strip('"')
    if m := re.match(r"(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})", text):
        return ("ymd", int(m[1]), int(m[2]), int(m[3]))
    if m := re.match(r"(\d{4})(\d{2})(\d{2})(?:\d{6})?(?!\d)", text):
        return ("ymd", int(m[1]), int(m[2]), int(m[3]))
    if m := re.match(r"(R|H|令和|平成)\s*(\d{1,2})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})", text):
        return ("ymd", ERAS[m[1]] + int(m[2]), int(m[3]), int(m[4]))
    if m := re.match(r"(\d{1,2})[\s-]([^\W\d_]{3,10})\.?[\s,-]+(\d{2,4})\b", text):
        month = MONTHS.get(m[2].lower())
        if month:
            return ("ymd", _year(m[3]), month, int(m[1]))
    if m := re.match(r"([^\W\d_]{3,10})\.?\s+(\d{1,2}),?\s+(\d{4})", text):
        month = MONTHS.get(m[1].lower())
        if month:
            return ("ymd", int(m[3]), month, int(m[2]))
    if m := re.match(r"(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{2,4})\b", text):
        return ("xx", int(m[1]), int(m[2]), _year(m[3]))
    return None


def _year(text: str) -> int:
    return int(text) + (2000 if len(text) == 2 else 0)


def guess_order(values: list[str], country: str) -> tuple[str, bool]:
    """Return ("dmy" or "mdy", whether that was a guess)."""
    parts = [p for p in map(date_parts, values) if p and p[0] == "xx"]
    if not parts:
        return "dmy", False
    if any(p[1] > 12 for p in parts):
        return "dmy", False
    if any(p[2] > 12 for p in parts):
        return "mdy", False
    return ("mdy" if country == "US" else "dmy"), True


def parse_date(raw: str, order: str = "dmy") -> str | None:
    parts = date_parts(raw)
    if not parts:
        return None
    if parts[0] == "ymd":
        _, year, month, day = parts
    else:
        _, first, second, year = parts
        day, month = (first, second) if order != "mdy" else (second, first)
    try:
        found = date(year, month, day)
    except ValueError:
        return None
    return found.isoformat() if 1990 <= found.year <= 2100 else None


# --- tables (CSV and Excel) ---------------------------------------------------


def decode(raw: bytes) -> str:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    # Several codecs "succeed" on each other's files, so pick the one that yields known headers.
    best, score = "", -1
    for codec in ("gb18030", "cp932", "cp1252"):
        try:
            text = raw.decode(codec)
        except UnicodeDecodeError:
            continue
        head = text[:6000].lower()
        found = sum(word in head for words in HEADERS.values() for word in words if len(word) > 1)
        if found > score:
            best, score = text, found
    return best or raw.decode("cp1252", "replace")


def _clean(cell: str) -> str:
    return (cell or "").strip().strip("\t").strip()


def match_columns(header: list[str]) -> dict:
    names = [_clean(c).lower().replace("（", "(").replace("）", ")") for c in header]
    found: dict[str, int] = {}
    for field, words in HEADERS.items():
        for word in words:
            hits = [i for i, n in enumerate(names) if n == word or (len(word) > 3 and n.startswith(word))]
            hits = [i for i in hits if i not in found.values()]
            if hits:
                found[field] = hits[0]
                break
    return found


def find_header(table: list[list[str]]) -> int | None:
    best, score = None, 1
    for index, row in enumerate(table[:60]):
        columns = match_columns(row)
        value = len(columns) + (2 if "date" in columns else 0)
        if "date" in columns and ({"amount", "debit", "credit"} & columns.keys()) and value > score:
            best, score = index, value
    return best


def read_table(table: list[list[str]], settings: dict, country: str, currency: str) -> dict:
    header_at = find_header(table)
    if header_at is None:
        header_at = next((i for i, row in enumerate(table) if len([c for c in row if _clean(c)]) >= 3), None)
        if header_at is None:
            raise ValueError("No table found. Use the template if the layout cannot be recognised.")
    header = [_clean(c) for c in table[header_at]]
    mapping = match_columns(header)
    mapping.update({k: v for k, v in (settings.get("mapping") or {}).items() if v is not None})
    for key in [k for k, v in mapping.items() if not 0 <= v < len(header)]:
        del mapping[key]
    body = [[_clean(c) for c in row] for row in table[header_at + 1 :] if any(_clean(c) for c in row)]
    if len(body) > MAX_ROWS:
        raise ValueError(f"More than {MAX_ROWS} rows; split the file")
    result = {"columns": header, "mapping": mapping, "rows": [], "warnings": []}
    if "date" not in mapping or not ({"amount", "debit", "credit"} & mapping.keys()):
        result["warnings"].append("Choose which columns hold the date and the amount.")
        result["sample"] = body[:5]
        return result

    def cell(row: list[str], field: str) -> str:
        index = mapping.get(field)
        return row[index] if index is not None and index < len(row) else ""

    order, order_guess = guess_order([cell(r, "date") for r in body], country)
    order = settings.get("date_order") or order
    money_cells = [cell(r, f) for r in body[:400] for f in ("amount", "debit", "credit", "balance") if cell(r, f)]
    decimal, decimal_guess = guess_decimal(money_cells)
    decimal = settings.get("decimal") or decimal
    skipped = {"unreadable": 0, "failed": 0, "currency": 0}
    for row in body:
        when = parse_date(cell(row, "date"), order)
        if "amount" in mapping:
            amount = parse_amount(cell(row, "amount"), decimal)
        else:
            out, into = parse_amount(cell(row, "debit"), decimal), parse_amount(cell(row, "credit"), decimal)
            amount = None if out is None and into is None else abs(into or 0) - abs(out or 0)
        if when is None or amount is None:
            skipped["unreadable"] += 1
            continue
        if cell(row, "state").lower() in FAILED:
            skipped["failed"] += 1
            continue
        code = cell(row, "currency").upper()
        if len(code) == 3 and code.isalpha() and code != currency:
            skipped["currency"] += 1
            continue
        direction = cell(row, "direction").lower()
        if direction in OUT_WORDS:
            amount = -abs(amount)
        elif direction in IN_WORDS:
            amount = abs(amount)
        if fee := parse_amount(cell(row, "fee"), decimal):
            amount -= abs(fee)
        # Chinese wallet exports put the counterparty and the goods in separate columns.
        extra = [row[i] for i, n in enumerate(header) if n in ("商品说明", "商品") and i != mapping.get("description") and i < len(row)]
        result["rows"].append({
            "date": when, "text": scrub(cell(row, "description")), "detail": scrub(" ".join(extra)),
            "amount": -amount if settings.get("flip") else amount,
            "balance": parse_amount(cell(row, "balance"), decimal), "section": cell(row, "section")[:40],
        })
    result.update(date_order=order, decimal=decimal)
    if order_guess and not settings.get("date_order"):
        result["warnings"].append("Day and month order could not be told apart. Check the dates.")
    if decimal_guess and not settings.get("decimal"):
        result["warnings"].append("The decimal separator is a guess. Check the amounts.")
    if skipped["unreadable"]:
        result["warnings"].append(f"{skipped['unreadable']} lines without a readable date and amount were left out.")
    if skipped["failed"]:
        result["warnings"].append(f"{skipped['failed']} declined, pending or cancelled lines were left out.")
    if skipped["currency"]:
        result["warnings"].append(f"{skipped['currency']} lines in another currency were left out.")
    if result["rows"] and all(r["amount"] >= 0 for r in result["rows"]):
        result["warnings"].append("Every amount reads as money in. If this file lists spending as positive, flip the signs.")
    return result


def csv_table(raw: bytes) -> list[list[str]]:
    text = decode(raw)
    lines = [line for line in text.splitlines() if line.strip()][:80]
    delimiter = max(",;\t|", key=lambda d: statistics.median_high([line.count(d) for line in lines] or [0]))
    return list(csv.reader(io.StringIO(text), delimiter=delimiter))


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _safe_xml(raw: bytes) -> ElementTree.Element:
    if b"<!DOCTYPE" in raw[:2000].upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("XML with document type definitions is not accepted")
    return ElementTree.fromstring(raw)


def xlsx_table(raw: bytes) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as book:
        if sum(info.file_size for info in book.infolist()) > MAX_UNZIPPED:
            raise ValueError("The workbook is too large")
        names = book.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(t.text or "" for t in item.iter(f"{NS}t")) for item in _safe_xml(book.read("xl/sharedStrings.xml"))]
        sheets = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if not sheets:
            raise ValueError("No worksheet found")
        table = []
        for row in _safe_xml(book.read(sheets[0])).iter(f"{NS}row"):
            cells: list[str] = []
            for cell in row.findall(f"{NS}c"):
                letters = re.match(r"[A-Z]+", cell.get("r", "A"))[0]
                column = 0
                for letter in letters:
                    column = column * 26 + ord(letter) - 64
                if column > 60:
                    continue
                cells += [""] * (column - len(cells))
                value = cell.findtext(f"{NS}v") or ""
                if cell.get("t") == "s" and value:
                    value = shared[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = "".join(t.text or "" for t in cell.iter(f"{NS}t"))
                cells[column - 1] = value
            table.append(cells)
            if len(table) > MAX_ROWS + 80:
                break
    # Dates are stored as day numbers in Excel.
    header = find_header(table)
    if header is not None and (column := match_columns(table[header]).get("date")) is not None:
        for row in table[header + 1 :]:
            if column < len(row) and re.fullmatch(r"\d{5}(\.\d+)?", row[column]):
                row[column] = (date(1899, 12, 30) + timedelta(days=int(float(row[column])))).isoformat()
    return table


# --- bank formats --------------------------------------------------------------


def read_ofx(raw: bytes) -> dict:
    text = decode(raw)
    rows = []
    for block in re.findall(r"<STMTTRN>(.*?)(?=<STMTTRN>|</BANKTRANLIST>|</STMTTRN>)", text, re.S | re.I):
        tags = {k.upper(): v.strip() for k, v in re.findall(r"<([A-Z0-9.]+)>([^<\r\n]*)", block, re.I)}
        when = parse_date(tags.get("DTPOSTED", ""))
        amount = parse_amount(tags.get("TRNAMT", ""), "," if "," in tags.get("TRNAMT", "") else ".")
        if when and amount is not None:
            rows.append({"date": when, "text": scrub(tags.get("NAME") or tags.get("MEMO", "")),
                         "detail": scrub(tags.get("MEMO", "") if tags.get("NAME") else ""),
                         "amount": amount, "balance": None, "section": ""})
    return {"rows": rows[:MAX_ROWS], "warnings": []}


def read_camt(raw: bytes) -> dict:
    root = _safe_xml(raw)
    strip = lambda tag: tag.rsplit("}", 1)[-1]  # noqa: E731

    def find(node, *path):
        for name in path:
            node = next((c for c in node if strip(c.tag) == name), None) if node is not None else None
        return node

    def text(node, *path) -> str:
        found = find(node, *path)
        return (found.text or "").strip() if found is not None else ""

    rows = []
    for entry in (n for n in root.iter() if strip(n.tag) == "Ntry"):
        amount = parse_amount(text(entry, "Amt"))
        when = parse_date(text(entry, "BookgDt", "Dt") or text(entry, "BookgDt", "DtTm") or text(entry, "ValDt", "Dt"))
        if amount is None or not when:
            continue
        outgoing = text(entry, "CdtDbtInd") == "DBIT"
        parts = {}
        for node in entry.iter():
            name = strip(node.tag)
            if name in ("Ustrd", "AddtlNtryInf", "AddtlTxInf") and node.text:
                parts.setdefault("info", node.text)
            if name == ("Cdtr" if outgoing else "Dbtr"):
                who = text(node, "Nm") or text(node, "Pty", "Nm")
                if who:
                    parts.setdefault("who", who)
        rows.append({"date": when, "text": scrub(parts.get("who") or parts.get("info", "")),
                     "detail": scrub(parts.get("info", "") if parts.get("who") else ""),
                     "amount": -abs(amount) if outgoing else abs(amount), "balance": None, "section": ""})
    return {"rows": rows[:MAX_ROWS], "warnings": []}


# --- PDF ------------------------------------------------------------------------

AMOUNT_TOKEN = re.compile(
    r"(?<![\w.,])[-−+(△▲]?\s?(?:[€£$¥￥]\s?)?[-−]?\d{1,3}(?:[.,\s]\d{3})*[.,]\d{2}\)?(?:\s?(?:CR|DR|€|£))?(?![\w.,])"
    r"|(?<![\w.,])[-−△▲]?[€£$¥￥]\s?\d{1,3}(?:,\d{3})*(?![\w.,])"
)
DATE_START = re.compile(
    r"^\s*(\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}日?|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}[\s-][^\W\d_]{3,10}\.?[\s-]\d{2,4}"
    r"|[^\W\d_]{3,10}\.? \d{1,2},? \d{4}|(?:R|H|令和|平成)\d{1,2}[./年]\d{1,2}[./月]\d{1,2}日?)\s+"
)
SECTION_TITLE = re.compile(r"transaction|pending|movement|umsätze|umsaetze|opérations|operations|movimientos|明細|交易明细", re.I)
PDF_COLUMNS = {
    "out": r"money out|paid out|withdrawals?|debit(?: amount)?|payments out|出金(?:金額)?|お支払(?:金額)?|支出|soll|débit",
    "in": r"money in|paid in|deposits?|credit(?: amount)?|payments in|入金(?:金額)?|お預り金額|收入|haben|crédit",
    "balance": r"balance|saldo|solde|残高|差引残高|余额",
    "amount": r"amount|betrag|montant|金额|金額",
}


def _header_columns(line: str) -> dict | None:
    if not re.search(r"date|datum|fecha|data|日付|交易|取引日|年月日", line, re.I):
        return None
    columns = {}
    for name, pattern in PDF_COLUMNS.items():
        if match := re.search(rf"(?<![^\W\d_])(?:{pattern})(?![^\W\d_])", line, re.I):
            columns[name] = (match.start(), match.end())
    return columns if {"out", "in", "amount", "balance"} & columns.keys() else None


def pdf_lines(raw: bytes) -> list[str]:
    from pypdf import PdfReader  # noqa: PLC0415

    reader = PdfReader(io.BytesIO(raw))
    if reader.is_encrypted:
        raise ValueError("The PDF is password protected. Save an unprotected copy first.")
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError("The PDF has too many pages; split it")
    lines: list[str] = []
    for page in reader.pages:
        lines += (page.extract_text(extraction_mode="layout") or "").splitlines()
        lines.append("\f")
    return lines


def read_pdf_lines(lines: list[str], settings: dict, country: str) -> dict:
    """Find dated lines with amounts under a column header. Signs are checked against the balance."""
    content = [line for line in lines if line.strip()]
    if not content:
        raise ValueError("No text in this PDF. Scanned statements are not supported.")
    dates = [m[1] for line in content if (m := DATE_START.match(line))]
    order, order_guess = guess_order(dates, country)
    order = settings.get("date_order") or order
    tokens = [t for line in content if DATE_START.match(line) for t in AMOUNT_TOKEN.findall(line)]
    decimal, _ = guess_decimal(tokens)
    decimal = settings.get("decimal") or decimal
    rows: list[dict] = []
    columns: dict | None = None
    section, previous, description_at, last = "", "", 0, None
    unsigned = 0
    for line in lines:
        if not line.strip():
            last = None
            continue
        if found := _header_columns(line):
            columns = found
            title = previous
            # Only a real section title changes the section; repeated page headers do not.
            if SECTION_TITLE.search(title) and not DATE_START.match(title) and len(title) < 90 and not AMOUNT_TOKEN.search(title):
                section = re.sub(r"\s*(from|von|du)\b.*\d{4}.*$", "", title, flags=re.I).strip()[:60]
            match = re.search(r"description|details|narrative|verwendungszweck|libell|摘要|内容", line, re.I)
            description_at, last = match.start() if match else 0, None
            continue
        previous = line.strip()
        start = DATE_START.match(line)
        amounts = list(AMOUNT_TOKEN.finditer(line, start.end() if start else 0))
        if start and amounts and (when := parse_date(start[1], order)):
            balance = None
            values = amounts
            if columns and "balance" in columns and len(amounts) >= 2:
                balance, values = parse_amount(amounts[-1][0], decimal), amounts[:-1]
            chosen = values[-1]
            amount = parse_amount(chosen[0], decimal)
            if amount is None:
                continue
            signed = amount < 0 or "+" in chosen[0] or re.search(r"CR|DR", chosen[0])
            if columns and {"out", "in"} <= columns.keys():
                centre = (chosen.start() + chosen.end()) / 2
                side = min(("out", "in"), key=lambda k: abs(centre - sum(columns[k]) / 2))
                amount = -abs(amount) if side == "out" else abs(amount)
            elif not signed:
                unsigned += 1
                amount = -abs(amount)
            elif re.search(r"CR|\+", chosen[0]):
                amount = abs(amount)
            description = line[start.end() : values[0].start()]
            last = {"date": when, "text": scrub(description), "detail": "", "amount": amount,
                    "balance": balance, "section": section, "_balance_after": balance}
            rows.append(last)
            if len(rows) > MAX_ROWS:
                raise ValueError(f"More than {MAX_ROWS} rows; split the file")
        elif last is not None and not start and not amounts:
            indent = len(line) - len(line.lstrip())
            if abs(indent - description_at) <= 4 and len(line.strip()) < 110:
                extra = line.strip()
                if not extra.lower().startswith("card:"):
                    last["detail"] = scrub(f"{last['detail']} {extra}")
            else:
                last = None
    # Where there is a running balance it decides the sign, section by section.
    agree = total = 0
    before: dict[str, int] = {}
    for row in rows:
        row.pop("_balance_after")
        balance = row["balance"]
        if balance is None:
            continue
        if row["section"] in before:
            change = balance - before[row["section"]]
            total += 1
            if abs(abs(change) - abs(row["amount"])) <= 1:
                row["amount"] = change
                agree += 1
        before[row["section"]] = balance
    rows = [r for r in rows if "pending" not in r["section"].lower()]
    if settings.get("flip"):
        for row in rows:
            row["amount"] = -row["amount"]
    warnings = []
    if order_guess and not settings.get("date_order"):
        warnings.append("Day and month order could not be told apart. Check the dates.")
    if unsigned:
        warnings.append(f"{unsigned} amounts had no sign or column and were read as money out. Check them.")
    if total and agree < total:
        warnings.append(f"{total - agree} lines do not add up against the running balance. Check the preview.")
    if not rows:
        private = sum(1 for line in content for ch in line if "" <= ch <= "")
        raise ValueError(
            "This looks like a printed web page rather than a statement. Download a statement (PDF or CSV) from the bank."
            if private or any("http" in line for line in content)
            else "No transactions were recognised in this PDF. Try a CSV export, or the template."
        )
    return {"rows": rows, "warnings": warnings, "date_order": order, "decimal": decimal,
            "checked": {"agree": agree, "of": total} if total else None}


# --- entry point ------------------------------------------------------------------


def parse(filename: str, raw: bytes, settings: dict | None = None, country: str = "IE", currency: str = "EUR") -> dict:
    """Read a file into rows. Raises ValueError with a message for the owner."""
    settings = settings or {}
    if not raw:
        raise ValueError("The file is empty")
    if len(raw) > MAX_BYTES:
        raise ValueError("The file is larger than 8 MB")
    head = raw[:600].lstrip()
    try:
        if head.startswith(b"%PDF"):
            kind, result = "PDF", read_pdf_lines(pdf_lines(raw), settings, country)
        elif head.startswith(b"PK"):
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                if "xl/workbook.xml" not in archive.namelist():
                    raise ValueError("This is a zip archive. Unzip it first and choose the file inside.")
            kind, result = "Excel", read_table(xlsx_table(raw), settings, country, currency)
        elif b"<OFX" in raw[:3000].upper() or head.upper().startswith(b"OFXHEADER"):
            kind, result = "OFX", read_ofx(raw)
        elif head.startswith(b"<") and b"camt.05" in raw[:3000]:
            kind, result = "CAMT", read_camt(raw)
        else:
            kind, result = "CSV", read_table(csv_table(raw), settings, country, currency)
    except ValueError:
        raise
    except Exception as err:  # a damaged or unexpected file must not break the budget
        raise ValueError(f"The file could not be read ({type(err).__name__})") from err
    if settings.get("flip") and kind in ("OFX", "CAMT"):
        for row in result["rows"]:
            row["amount"] = -row["amount"]
    if kind in ("OFX", "CAMT") and not result["rows"]:
        raise ValueError("No transactions found in the file")
    counts: dict[str, int] = {}
    for row in result["rows"]:
        counts[row["section"]] = counts.get(row["section"], 0) + 1
    wanted = settings.get("sections")
    if wanted is not None:
        result["rows"] = [r for r in result["rows"] if r["section"] in wanted]
    return {"format": kind, "sections": counts, **result}
