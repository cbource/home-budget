# Home Budget for Home Assistant

[![Validate](https://github.com/cbource/home-budget/actions/workflows/validate.yml/badge.svg)](https://github.com/cbource/home-budget/actions/workflows/validate.yml)

A small, manual-entry budget that lives on a Home Assistant dashboard. No bank connection and no entities: your figures stay in Home Assistant's own storage.

**Built for Ireland and the euro.** Screenshots use made-up data.

<img src="docs/review.png" alt="Review tab with made-up figures" width="320"> <img src="docs/whatif.png" alt="Loan what-if simulator with made-up figures" width="320">

## What it does
- **Bills:** paid or not paid from today's date, reset monthly; every 1, 2, 3, 6 or 12 months; per-month overrides.
- **Working days:** payments move to the next Irish banking day, income to the previous one.
- **Loans:** balance rolls forward with monthly interest; edit any time to correct it; one-off extra payments.
- **What if:** see how a different monthly payment or a one-off changes a loan's end date and interest.
- **Car PCP and instalment plans:** payments left, balloon or instalments, and a savings pot for each.
- **Savings:** general pots and goals, interest (optionally less 33% DIRT), automatic monthly transfer, one-off money in or out.
- **ETFs and shares:** by ticker or ISIN, or just shares held and today's price; monthly investing; rough Irish tax estimate including the ETF 8-year date.
- **Review:** where the month's money goes, calculated by the card, with optional short comments from a **local Ollama** AI task.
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

Optional, under the integration's **Configure**: a local Ollama AI task for comments, and a mobile app to notify when the monthly review is ready (09:00 on the 1st).

If the card does not appear after installing or updating, refresh the browser, or in the companion app use **Reset frontend cache**.

## Privacy
- Only the chosen user can read or change the budget through Home Assistant. Anyone with access to your files or backups can read `/config/.storage/home_budget`.
- Price lookups send **only the ticker or ISIN** to Yahoo Finance.
- AI comments are limited to Ollama; other providers are refused.

## Removing
Delete the integration under Devices & services, delete your dashboard, then remove the download in the Marketplace (or delete the folder) and restart. Your data file `/config/.storage/home_budget` stays until you delete it.

## Limits
- **Not financial or tax advice.** Tax rates are hard-coded in `investments.py` (exit tax 38% in 2026, 35% from 2027 as announced; CGT 31% from 7 October 2026) and DIRT (33%) in `budget.py`. Check them against Revenue.
- Bank holidays are in `workdays.py`, including one-off bank closing days that need adding by hand.
- Interest is a monthly approximation; lenders and banks may differ. The simulator assumes extra payments shorten the term.
- Yahoo Finance is an unofficial source and can stop working; you can type prices instead.
- English only.

## Tests
```
pip install -r requirements-test.txt
pytest
```

## Licence
[MIT](LICENSE)
