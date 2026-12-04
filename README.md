# Home Budget for Home Assistant

[![Validate](https://github.com/cbource/home-budget/actions/workflows/validate.yml/badge.svg)](https://github.com/cbource/home-budget/actions/workflows/validate.yml)

A small, manual-entry budget that lives on a Home Assistant dashboard. No bank connection and no entities: your figures stay in Home Assistant's own storage.

Works with your Home Assistant country and currency; detailed tax estimates are for Ireland. The interface is English. Screenshots use made-up data.

<img src="docs/review.png" alt="Review tab with made-up figures" width="320"> <img src="docs/whatif.png" alt="Loan what-if simulator with made-up figures" width="320">

## What it does
- **Bills:** paid or not paid from today's date, reset monthly; every 1, 2, 3, 6 or 12 months; per-month overrides.
- **Working days:** payments move to your country's next banking day, income to the previous one.
- **Loans:** balance rolls forward with monthly interest; edit any time to correct it; one-off extra payments.
- **What if:** see how a different monthly payment or a one-off changes a loan's end date and interest.
- **Car PCP and instalment plans:** payments left, balloon or instalments, and a savings pot for each.
- **Savings:** general pots and goals, interest (optionally less tax), automatic monthly transfer, one-off money in or out.
- **ETFs and shares:** by ticker or ISIN, or just shares held and today's price; monthly investing; rough tax estimate.
- **Review:** where the month's money goes, calculated by the card, with optional short comments from an AI task of your choice, or none.
- **Statement import:** upload PDF, CSV, Excel, OFX/QFX or CAMT statements to find bills, income, loan details and savings you may have missed.
- **Electricity (optional):** estimate a bill from the Energy dashboard's cost for the previous month.
- **History:** earlier months are kept, read only.

## Requirements
Home Assistant 2026.11 or newer.

## Install

### Marketplace
1. **Settings → Marketplace → Add from link**, and enter `https://github.com/cbource/home-budget` (needs a connected GitHub account).
2. Download **Home Budget** and restart if asked.

### Manual
Copy `custom_components/home_budget` into `/config/custom_components/` and restart.

## Set up
1. [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=home_budget) or Settings → Devices & services → Add integration → **Home Budget**. Pick the user who owns the budget.
2. Create a dashboard with one **panel** view containing:

```yaml
type: custom:home-budget-card
```

Give the dashboard the URL `dashboard-budget` if you want the monthly notification to open it.

Optional, under the integration's **Configure**:
- **Country** (and state or region), if different from Home Assistant's. Currency follows Home Assistant; changing it does not convert amounts already entered.
- **Tax rates** for savings interest and investment gains outside Ireland.
- **AI task** for review comments. Ollama is treated as local; any other asks you to confirm that your budget figures will be sent to it.
- **Phone** to notify when the monthly review is ready (09:00 on the 1st).

If the card does not appear after installing or updating, refresh the browser, or in the companion app use **Reset frontend cache**.

## Country and tax
| | Ireland | Elsewhere |
| --- | --- | --- |
| Weekends and bank holidays | Yes, including Good Friday and announced bank closing days | From the `holidays` library; unknown country skips weekends only |
| Savings interest | 33% DIRT | Your own flat rate, or none |
| Investment gains | Exit tax, CGT, ETF 8-year dates | Your own flat rate on net gain, or no estimate |

## Statement import
It is for finding things you missed, not for tracking accounts. Every file is previewed before anything is kept, and nothing in your budget changes until you save it.
- PDFs need selectable text and column headings; scanned, password-protected and printed web pages are not supported. Unzip zipped exports first. There is a CSV template.
- Import 3 to 12 months; repeating payments cannot be recognised from one month.
- PDF reading has been tried on one bank's statements; regional CSV styles are tested only with made-up files. Reports of files that read wrongly are welcome (remove personal details first).

## Privacy
- Only the chosen user can read or change the budget through Home Assistant. Anyone with access to your files or backups can read `/config/.storage/home_budget` and `home_budget_history`.
- Statements are read inside Home Assistant. Only transactions are kept, with IBANs, card and long reference numbers removed; delete any import at any time.
- Price lookups send **only the ticker or ISIN** to Yahoo Finance.
- A non-local AI receives your figures only if you confirm it.

## Removing
Delete the integration under Devices & services, delete your dashboard, then remove the download in the Marketplace (or delete the folder) and restart. Your data files `/config/.storage/home_budget` and `home_budget_history` stay until you delete them.

## Limits
- **Not financial or tax advice.** Irish rates are hard-coded in `investments.py` (exit tax 38% in 2026, 35% from 2027 as announced; CGT 31% from 7 October 2026) and `region.py` (DIRT 33%). Check them against Revenue.
- Banks may close on days the holiday library does not list; Irish extra days are added by hand in `workdays.py`.
- Interest is a monthly approximation; lenders and banks may differ. The simulator assumes extra payments shorten the term.
- Yahoo Finance is an unofficial source and can stop working; you can type prices instead.
- English only. Amounts assume at most two decimals.

## Tests
```
pip install -r requirements-test.txt
pytest
```

## Licence
[MIT](LICENSE)
