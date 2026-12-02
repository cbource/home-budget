# Home Budget for Home Assistant

A small, manual-entry budget that lives on a Home Assistant dashboard. No bank connection and no entities: your figures stay in Home Assistant's own storage.

Built for Ireland and the euro. Screenshot uses made-up data.

<img src="docs/review.png" alt="Review tab with made-up figures" width="360">

## What it does
- **Bills:** paid or not paid from today's date, reset monthly; every 1, 2, 3, 6 or 12 months; per-month overrides.
- **Working days:** payments move to the next Irish banking day, income to the previous one.
- **Loans:** balance rolls forward with monthly interest; edit any time to correct it.
- **Car PCP and instalment plans:** payments left, balloon or instalments, and a savings pot for each.
- **Savings:** general pots and goals, interest (optionally less 33% DIRT), optional automatic monthly transfer.
- **ETFs and shares:** by ticker or ISIN, or just shares held and today's price; monthly investing; rough Irish tax estimate including the ETF 8-year date.
- **Review:** where the month's money goes, calculated by the card, with optional short comments from a **local Ollama** AI task.
- **Electricity (optional):** estimate a bill from the Energy dashboard's cost for the previous month.
- **History:** earlier months are kept, read only.

## Requirements
Home Assistant 2026.11 or newer (the version it was built on).

## Install
Copy `custom_components/home_budget` into your `/config/custom_components/`, or add this repository as a custom repository in the Marketplace if your account can access it. Then:

1. Restart Home Assistant.
2. Settings → Devices & services → Add integration → **Home Budget**, and pick the user who owns the budget.
3. Create a dashboard with one **panel** view containing:

```yaml
type: custom:home-budget-card
```

Name the dashboard URL `dashboard-budget` if you want the monthly notification to open it.

Optional, under the integration's **Configure**: a local Ollama AI task for comments, and a mobile app to notify when the monthly review is ready (09:00 on the 1st).

## Privacy
- Only the chosen user can read or change the budget through Home Assistant. Anyone with access to your files or backups can read `/config/.storage/home_budget`.
- Price lookups send **only the ticker or ISIN** to Yahoo Finance.
- AI comments are limited to Ollama; other providers are refused.

## Limits
- **Not financial or tax advice.** Tax rates are hard-coded in `investments.py` (exit tax 38% in 2026, 35% from 2027 as announced; CGT 31% from 7 October 2026) and DIRT (33%) in `budget.py`. Check them against Revenue.
- Bank holidays are in `workdays.py`, including one-off bank closing days you may need to add each year.
- Interest is monthly approximations; lenders and banks may differ.
- Yahoo Finance is an unofficial source and can stop working; you can type prices instead.
- Currency in the review text is euro.

## Tests
```
pip install -r requirements-test.txt
pytest
```
