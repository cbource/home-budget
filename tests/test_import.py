"""Statement readers. Every file here is made up."""

import io
import zipfile

import importer
import pytest


def rows(text, name="x.csv", encoding="utf-8", **kw):
    return importer.parse(name, text.encode(encoding), **kw)


def amounts(result):
    return [(r["date"], r["amount"]) for r in result["rows"]]


def test_european_csv_with_semicolons_and_decimal_commas():
    result = rows("Buchungstag;Verwendungszweck;Betrag;Saldo\n01.10.2026;Miete;-1.200,50;2.300,00\n15.10.2026;Gehalt;2.500,00;4.800,00\n", country="DE")
    assert amounts(result) == [("2026-10-01", -120050), ("2026-10-15", 250000)]
    assert result["decimal"] == "," and result["rows"][0]["balance"] == 230000


def test_us_month_first_dates_and_separate_debit_credit():
    result = rows('Date,Description,Debit,Credit\n10/25/2026,Rent,"1,200.00",\n10/03/2026,Payroll,,2500.00\n', country="US", currency="USD")
    assert amounts(result) == [("2026-10-25", -120000), ("2026-10-03", 250000)]


def test_ambiguous_dates_are_flagged_and_can_be_overridden():
    text = "Date,Description,Amount\n03/04/2026,Shop,-10.00\n"
    result = rows(text)
    assert result["rows"][0]["date"] == "2026-04-03" and any("Day and month" in w for w in result["warnings"])
    assert rows(text, settings={"date_order": "mdy"})["rows"][0]["date"] == "2026-03-04"


def test_uk_paid_out_and_paid_in():
    result = rows("Transaction Date,Transaction Description,Paid Out,Paid In,Balance\n25 Oct 2026,COUNCIL TAX,150.00,,900.00\n", country="GB", currency="GBP")
    assert amounts(result) == [("2026-10-25", -15000)]


def test_chinese_wallet_export_with_preamble_and_gbk():
    text = ("支付宝交易明细\n账户:test\n\n交易时间,交易分类,交易对方,商品说明,收/支,金额,交易状态\n"
            "2026-10-03 12:00:01,餐饮,示例餐厅,午餐,支出,35.50,交易成功\n2026-10-04 09:00:00,工资,示例公司,工资,收入,8000.00,交易成功\n"
            "2026-10-05 09:00:00,购物,示例店,x,支出,10.00,交易关闭\n")
    result = rows(text, encoding="gb18030", country="CN", currency="CNY")
    assert amounts(result) == [("2026-10-03", -3550), ("2026-10-04", 800000)]
    assert result["rows"][0]["text"] == "示例餐厅" and "午餐" in result["rows"][0]["detail"]


def test_japanese_bank_csv_with_shift_jis_and_era_years():
    text = "日付,摘要,お支払金額,お預り金額,差引残高\nR8.10.27,電気料金,\"8,500\",,\"120,000\"\n2026年10月25日,給与,,\"300,000\",\"428,500\"\n"
    result = rows(text, encoding="cp932", country="JP", currency="JPY")
    assert amounts(result) == [("2026-10-27", -850000), ("2026-10-25", 30000000)]


def test_revolut_style_csv_uses_fee_state_and_currency():
    text = ("Type,Product,Started Date,Completed Date,Description,Amount,Fee,Currency,State,Balance\n"
            "CARD,Current,2026-10-01 10:00:00,2026-10-02 10:00:00,Shop,-10.00,0.50,EUR,COMPLETED,89.50\n"
            "CARD,Current,2026-10-03 10:00:00,2026-10-03 10:00:00,No,-5.00,0.00,EUR,DECLINED,\n"
            "CARD,Current,2026-10-03 10:00:00,2026-10-03 10:00:00,Abroad,-5.00,0.00,USD,COMPLETED,\n")
    result = rows(text)
    assert amounts(result) == [("2026-10-02", -1050)] and result["sections"] == {"Current": 1}
    assert len(result["warnings"]) == 2


def test_account_and_card_numbers_are_not_kept():
    result = rows("Date,Description,Amount\n2026-10-01,To IE29AIBK93115212345678 card 411111******1111 ref 123456789,-1.00\n")
    assert result["rows"][0]["text"] == "To … card … ref …"


def test_unknown_columns_can_be_chosen():
    text = "When,What,How much\n2026-10-01,Thing,-3.00\n"
    first = rows(text)
    assert first["rows"] == [] and first["columns"] == ["When", "What", "How much"]
    result = rows(text, settings={"mapping": {"date": 0, "description": 1, "amount": 2}})
    assert amounts(result) == [("2026-10-01", -300)]


def test_excel_with_date_numbers():
    sheet = '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
    cells = lambda r, values: f'<row r="{r}">' + "".join(f'<c r="{c}{r}" t="inlineStr"><is><t>{v}</t></is></c>' if isinstance(v, str) else f'<c r="{c}{r}"><v>{v}</v></c>' for c, v in zip("ABC", values)) + "</row>"
    sheet += cells(1, ["Date", "Description", "Amount"]) + cells(2, [46296, "Rent", -12.5]) + "</sheetData></worksheet>"
    book = io.BytesIO()
    with zipfile.ZipFile(book, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook/>")
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    assert amounts(importer.parse("a.xlsx", book.getvalue())) == [("2026-10-01", -1250)]


def test_ofx():
    text = "OFXHEADER:100\n<OFX><BANKTRANLIST><STMTTRN><TRNTYPE>DEBIT\n<DTPOSTED>20261003120000\n<TRNAMT>-45.10\n<NAME>WATER CO\n</STMTTRN></BANKTRANLIST></OFX>"
    assert amounts(importer.parse("a.ofx", text.encode(), country="US")) == [("2026-10-03", -4510)]


def test_camt_and_entity_attacks_refused():
    text = ('<?xml version="1.0"?><Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08"><BkToCstmrStmt><Stmt><Ntry>'
            '<Amt Ccy="EUR">12.30</Amt><CdtDbtInd>DBIT</CdtDbtInd><BookgDt><Dt>2026-10-03</Dt></BookgDt>'
            '<NtryDtls><TxDtls><RltdPties><Cdtr><Nm>Water Co</Nm></Cdtr></RltdPties><RmtInf><Ustrd>October</Ustrd></RmtInf></TxDtls></NtryDtls>'
            '</Ntry></Stmt></BkToCstmrStmt></Document>')
    result = importer.parse("a.xml", text.encode())
    assert amounts(result) == [("2026-10-03", -1230)] and result["rows"][0]["text"] == "Water Co"
    with pytest.raises(ValueError):
        importer.parse("a.xml", text.replace("?>", '?><!DOCTYPE x [<!ENTITY a "b">]>', 1).encode())


PDF = [
    "Account transactions from 1 October 2026 to 31 October 2026",
    "Date                 Description                          Money out          Money in            Balance",
    "1 Oct 2026           Water Company                        €30.00                                 €970.00",
    "                     Reference: 12345",
    "                     Card: 411111******1111",
    "2 Oct 2026           Salary                                                  €2,000.00           €2,970.00",
    "                 Report lost or stolen card and other footer text",
    "\f",
    "Some Bank Page Header",
    "Date                 Description                          Money out          Money in            Balance",
    "3 Oct 2026           Shop                                 €70.00                                 €2,900.00",
    "Pending from 1 October 2026",
    "Start date           Description                          Money out          Money in",
    "4 Oct 2026           Not yet                              €1.00",
]


def test_pdf_table_with_columns_sections_and_balance_check():
    result = importer.read_pdf_lines(PDF, {}, "IE")
    assert [(r["date"], r["amount"], r["section"]) for r in result["rows"]] == [
        ("2026-10-01", -3000, "Account transactions"), ("2026-10-02", 200000, "Account transactions"), ("2026-10-03", -7000, "Account transactions")]
    assert result["rows"][0]["detail"] == "Reference: 12345"
    assert result["checked"] == {"agree": 2, "of": 2}


@pytest.mark.parametrize(("raw", "message"), [(b"", "empty"), (b"just words\nnothing here", "No table"), (b"PK\x03\x04broken", "could not be read")])
def test_bad_files_give_a_message(raw, message):
    with pytest.raises(ValueError, match=message):
        importer.parse("a", raw)


def test_printed_web_page_is_explained():
    with pytest.raises(ValueError, match="printed web page"):
        importer.read_pdf_lines(["Title | Bank", "https://app.bank.example/transactions"], {}, "IE")


def test_template_file_reads():
    from pathlib import Path

    raw = (Path(importer.__file__).parent / "frontend" / "import-template.csv").read_bytes()
    assert len(importer.parse("t.csv", raw)["rows"]) == 3
