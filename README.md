<img src="docs/icon.svg" alt="" width="96" align="left">

# Home Budget for Home Assistant
<br clear="left">

[![Validate](https://github.com/cbource/home-budget/actions/workflows/validate.yml/badge.svg)](https://github.com/cbource/home-budget/actions/workflows/validate.yml)

A small, manual-entry budget that lives on a Home Assistant dashboard. No bank connection and no entities: your figures stay in Home Assistant's own storage.

Uses your Home Assistant country and currency. The interface is English.

<p>
<img src="docs/desktop-overview.png" alt="Overview on a wide screen, made-up figures" width="620">
<img src="docs/desktop-forecast.png" alt="A planned future month, made-up figures" width="620">
<img src="docs/desktop-accounts.png" alt="Account projection and transfers, made-up figures" width="410">
<img src="docs/desktop-plan.png" alt="Goal planner, made-up figures" width="410">
</p>
<p>
<img src="docs/phone-overview.png" alt="Overview on a phone, made-up figures" width="200">
<img src="docs/phone-dark.png" alt="Dark mode on a phone, made-up figures" width="200">
<img src="docs/phone-loans.png" alt="Loans and a credit card on a phone, made-up figures" width="200">
</p>

The card adapts to the screen: a side menu on desktop and tablets, a bottom tab bar on phones, and light or dark to match your Home Assistant theme. Screenshots use made-up data.

## What it does
- **Bills:** paid or not paid from today's date, reset monthly; every 1, 2, 3, 6 or 12 months; per-month overrides.
- **Account balance:** type it in, or link a Home Assistant sensor as the source (sensors are visible to every user).
- **Free until your next income:** your balance minus what has to leave before the next pay arrives, including next month's bills that fall before it (pay on the 25th is not free for the rest of the month).
- **Pay period:** the Overview card from your latest pay to the next one: the pay, what it has to cover (paid and still to go, across the month end), what is left of it and the days left. The calendar-month figures are labelled as such.
- **Working days:** payments move to your country's next banking day, income to the previous one.
- **Several budgets:** keep for example a joint and a private personal budget side by side. The owner chooses, per budget, which other Home Assistant users can view or edit it; a budget nobody is listed on is visible only to the owner. A **Combined** view adds up what you can open.
- **Transfers between budgets:** plan money moving from one budget to another; the receiving side sees only the amount, the date and a name it chooses, never the other budget's names or balances.
- **Looking ahead:** go forward up to three years with the month arrows or the calendar-style month picker. A later month is planned from your bills, loans and income as they are today (loans and savings roll forward, nothing is marked paid) with the account balance carried forward month by month.
- **Start and end dates:** bills, income, transfers and loans take optional start and end dates (calendar pickers), to plan something that begins in a few months or to drop a loan you will have cleared. A later month can also have its own amount for one bill.
- **Goal planner:** how long a goal takes or how much to put away each month, whether the account can afford it, and saved scenarios that change nothing until you choose "Make it real".
- **Loans:** balance rolls forward with monthly interest; edit any time to correct it; one-off extra payments.
- **Credit cards:** a balance and optional limit, paid either as the statement in full each month or as a fixed amount with interest; shows what is still available. A card payment keeps its exact date, weekends included. New spending is not tracked.
- **What if:** see how a different monthly payment or a one-off changes a loan's end date and interest.
- **Car PCP and instalment plans:** payments left, balloon or instalments, and a savings pot for each. The savings can be paid from another budget (a PCP in Personal whose balloon savings come from Joint); the other budget sees only the amount and the date.
- **Pockets:** accounts or pots that pay things, for example a bills pocket you top up monthly. Each pocket belongs to one budget (Joint and Personal can each have their own); the Combined overview lists every budget's pockets. Choose "Paid from" on a bill, loan or PCP; the pocket shows what its payments need each month, a suggested top-up, and from the balance you enter, the lowest point it reaches this month and any shortfall.
- **Savings:** general pots and goals, interest (optionally less tax), automatic monthly transfer, one-off money in or out.
- **ETFs and shares:** by ticker or ISIN, or just shares held and today's price; monthly investing; rough tax estimate.
- **Review:** where the month's money goes, calculated by the card, with optional short comments from an AI task of your choice, or none.
- **Statement import:** upload PDF, CSV, Excel, OFX/QFX or CAMT statements to find bills, income, loan details and savings you may have missed.
- **Electricity (optional):** estimate a bill from the Energy dashboard's cost for the previous month.
- **History:** earlier months are kept, read only.

## Several budgets
- Open **More → Budgets** (owner only) to add a budget, rename it, delete it, and choose which Home Assistant users can **view** or **edit** it. Nobody listed means only the owner.
- On first start with this version your existing data becomes the budget named "Joint". Use **Belongs to** when editing a bill, loan, saving, plan, holding or income to move it to another budget.
- With more than one budget a switcher appears at the top of the card, with **Combined** to see totals across what you can open. Users with view-only access get a read-only card.
- A **transfer** planned in one budget shows in the other as an incoming amount; the receiving side can give it its own name.
- Reviews, monthly notifications, imports and history are per budget. Notifications use the one notify service chosen in Configure.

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
- **Tax estimates:** automatic, your own flat rates, or none.
- **AI task** for review comments. Ollama is treated as local; any other asks you to confirm that your budget figures will be sent to it.
- **Phone** to notify when the monthly review is ready (09:00 on the 1st).

If the card does not appear after installing or updating, refresh the browser, or in the companion app use **Reset frontend cache**.

## Country, currency and tax
- **Currency and country** come from Home Assistant; the country can be overridden, with a state or region where holidays differ. Weekends and bank holidays follow it.
- **Tax estimates** are a setting: **Automatic** uses built-in rules where your country has them and otherwise asks for your rates; **My own flat rates**; or **None**.
- **Built-in rules** so far: Ireland (deposit interest tax, ETF exit tax, capital gains tax and the ETF 8-year rule). Other countries are welcome as contributions: a preset in `region.py` and its rules in `investments.py`.

## Statement import
It is for finding things you missed, not for tracking accounts. Every file is previewed before anything is kept, and nothing in your budget changes until you save it.
- PDFs need selectable text and column headings; scanned, password-protected and printed web pages are not supported. Unzip zipped exports first. There is a CSV template.
- Import 3 to 12 months; repeating payments cannot be recognised from one month.
- PDF reading has been tried on one bank's statements; regional CSV styles are tested only with made-up files. Reports of files that read wrongly are welcome (remove personal details first).

## Privacy
- The user chosen at setup (the owner) can read and change every budget through Home Assistant; other users only get the budgets the owner grants. This is access control in the app: it does not hide the data from anyone who can read your files or backups. Anyone with access to your files or backups can read `/config/.storage/home_budget*` (one file per budget, plus `home_budget_budgets` and the history files).
- Statements are read inside Home Assistant. Only transactions are kept, with IBANs, card and long reference numbers removed; delete any import at any time.
- Price lookups send **only the ticker or ISIN** to Yahoo Finance.
- A non-local AI receives your figures only if you confirm it.

## Removing
Delete the integration under Devices & services, delete your dashboard, then remove the download in the Marketplace (or delete the folder) and restart. Your data files `/config/.storage/home_budget` and `home_budget_history` stay until you delete them.

## Limits
- **Not financial or tax advice.** Built-in rates are hard-coded and can go out of date. Ireland: exit tax 38% in 2026, 35% from 2027 as announced; CGT 31% from 7 October 2026 (`investments.py`); deposit interest tax 33% (`region.py`). Check them with your tax authority.
- Banks may close on days the holiday library does not list; extra days can be added in `workdays.py`.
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
