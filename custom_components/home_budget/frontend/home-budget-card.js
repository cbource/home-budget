const TABS = [["overview", "Overview"], ["bills", "Bills"], ["loans", "Loans"], ["savings", "Savings"], ["invest", "Invest"], ["income", "Income"], ["review", "Review"], ["import", "Import"]];
const KIND = { etf: "ETF", share: "Shares", other: "Other" };
const FREQ = { 1: "Monthly", 2: "Every 2 months", 3: "Every 3 months", 6: "Every 6 months", 12: "Yearly" };

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const toCents = (v) => Math.round(Number(String(v).replace(",", ".")) * 100);
const fromCents = (c) => (c / 100).toFixed(2);

const STYLE = `
:host{display:block}
ha-card,.card{display:block;padding:16px;background:var(--ha-card-background,var(--card-background-color,#fff));color:var(--primary-text-color,#111)}
.wrap{max-width:760px;margin:0 auto}
h2{margin:0 0 12px;font-size:20px;font-weight:500}
.month{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.month h2{margin:0;flex:1;text-align:center}
button:disabled{opacity:.3;cursor:default}
h3{margin:20px 0 4px;font-size:14px;color:var(--secondary-text-color,#666);font-weight:500}
nav{display:flex;gap:4px;overflow-x:auto;margin-bottom:16px}
button{font:inherit;cursor:pointer;border:1px solid var(--divider-color,#ddd);background:transparent;color:inherit;border-radius:18px;padding:7px 14px;white-space:nowrap}
button.on,button.primary{background:var(--primary-color,#03a9f4);border-color:var(--primary-color,#03a9f4);color:var(--text-primary-color,#fff)}
button.danger{color:var(--error-color,#db4437)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}
.tile{border:1px solid var(--divider-color,#ddd);border-radius:12px;padding:12px}
.tile span,.sub{display:block;color:var(--secondary-text-color,#666);font-size:13px}
.tile b{display:block;font-size:22px;font-weight:600;margin:2px 0}
.neg{color:var(--error-color,#db4437)}
.bar{height:8px;border-radius:4px;background:var(--divider-color,#ddd);overflow:hidden;margin:8px 0}
.bar i{display:block;height:100%;background:var(--success-color,#43a047)}
.row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--divider-color,#ddd)}
.row .main{flex:1;min-width:0;cursor:pointer}
.row .main div{overflow:hidden;text-overflow:ellipsis}
.amt{font-weight:600;text-align:right;white-space:nowrap}
.chip{min-width:84px;padding:5px 10px;font-size:13px}
.chip.paid{background:var(--success-color,#43a047);border-color:var(--success-color,#43a047);color:#fff}
.chip.due{border-color:var(--warning-color,#ffa600)}
.add{margin-top:14px}
.warn{color:var(--warning-color,#ffa600)}
.good{color:var(--success-color,#43a047)}
.row.head{font-weight:600;margin-top:6px}
.items{padding-left:16px}
.items .amt{font-weight:400}
.review{white-space:pre-wrap;line-height:1.5;border:1px solid var(--divider-color,#ddd);border-radius:12px;padding:12px}
.error{color:var(--error-color,#db4437);margin:0 0 8px}
dialog{border:1px solid var(--divider-color,#ddd);border-radius:16px;padding:20px;width:min(360px,calc(100vw - 64px));background:var(--card-background-color,#fff);color:var(--primary-text-color,#111)}
fieldset{border:1px solid var(--divider-color,#ddd);border-radius:12px;margin:10px 0;padding:0 12px 10px}
.amt .sub{font-weight:400}
dialog{max-height:85vh;overflow-y:auto}
label.toggle{display:flex;align-items:center;justify-content:space-between;gap:12px;color:var(--primary-text-color,#111);font-size:14px}
input[type=checkbox][role=switch]{appearance:none;flex:none;width:44px;height:24px;margin:0;padding:0;border:0;border-radius:12px;background:var(--divider-color,#bbb);position:relative;cursor:pointer}
input[type=checkbox][role=switch]::after{content:"";position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.4);transition:left .15s}
input[type=checkbox][role=switch]:checked{background:var(--primary-color,#03a9f4)}
input[type=checkbox][role=switch]:checked::after{left:23px}
[hidden]{display:none}
table{width:100%;border-collapse:collapse;font-size:14px}
td{padding:8px 4px;border-bottom:1px solid var(--divider-color,#ddd);vertical-align:top;overflow-wrap:anywhere}
td.mark{width:16px;padding-left:0}
td.amt{width:1%;padding-right:0;overflow-wrap:normal;font-weight:500}
table.summary td{padding:6px 4px 6px 0}
table.summary tr.total td{font-weight:700;font-size:16px;border-bottom-width:2px}
.alert{border:1px solid var(--warning-color,#ffa600);border-radius:10px;padding:10px 12px;margin:8px 0;font-size:14px}
.fold{border:1px solid var(--divider-color,#ddd);border-radius:12px;padding:0 12px;margin:8px 0}
.fold summary{display:flex;align-items:center;gap:8px;padding:12px 0;list-style:none}
.fold summary::-webkit-details-marker{display:none}
.fold summary::before{content:"▸";color:var(--secondary-text-color,#666)}
.fold[open] summary::before{content:"▾"}
.fold .title{flex:1;font-weight:500}
.fold .right{display:flex;align-items:center;gap:10px;white-space:nowrap}
.fold table{margin-bottom:8px}
.fold ul{margin:0 0 12px;padding-left:18px;line-height:1.5;font-size:14px}
.fold .review{border:0;padding:0}
.fold .add{margin:12px 0 0}
.under{display:flex;flex-wrap:wrap;gap:6px;padding:6px 0 10px;border-bottom:1px solid var(--divider-color,#ddd)}
.under .extra{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%}
button.link{border:0;padding:2px 8px;font-size:13px;color:var(--secondary-text-color,#666)}
table.compare th{font-size:12px;font-weight:500;color:var(--secondary-text-color,#666);text-align:right;padding:4px 0 4px 8px}
table.compare td.amt{padding-left:8px;width:auto;text-align:right;white-space:nowrap}
.wrap-text{overflow-wrap:anywhere}
.row .under{border:0;padding-bottom:0}
input[type=file]{padding:8px 0;border:0}
details{margin:10px 0}
summary{cursor:pointer;padding:6px 0}
dialog::backdrop{background:rgba(0,0,0,.5)}
label{display:block;margin:10px 0;font-size:13px;color:var(--secondary-text-color,#666)}
input,select{box-sizing:border-box;width:100%;margin-top:4px;padding:9px;font:inherit;font-size:16px;border-radius:8px;border:1px solid var(--divider-color,#ddd);background:transparent;color:var(--primary-text-color,#111)}
select option{background:var(--card-background-color,#fff)}
input[type=checkbox]{width:auto;margin:0 8px 0 0;vertical-align:middle}
.actions{display:flex;gap:8px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap}
.actions .danger{margin-right:auto}
`;

class HomeBudgetCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._data = null;
    this._error = "";
    this._open = {};
    this._onVisible = () => { if (!document.hidden) this._load(); };
  }

  setConfig(config) { this._config = config || {}; }
  getCardSize() { return 12; }
  getGridOptions() { return { columns: "full" }; }
  static getStubConfig() { return {}; }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._load();
  }

  connectedCallback() {
    document.addEventListener("visibilitychange", this._onVisible);
    this._timer = setInterval(() => this._load(), 600000);
    if (this._hass) this._load();
  }

  disconnectedCallback() {
    document.removeEventListener("visibilitychange", this._onVisible);
    clearInterval(this._timer);
  }

  async _load() {
    if (this.shadowRoot.querySelector("dialog") || (this._tab === "import" && this._preview)) return;
    try {
      this._data = await this._hass.callWS({ type: "home_budget/get" });
      this._error = "";
    } catch (err) {
      if (err.code === "unauthorized") this._data = null;
      this._error = err.message || "Could not load the budget";
    }
    if (!this.shadowRoot.querySelector("dialog")) this._render();
  }

  async _change(action, args) {
    this._data = await this._hass.callWS({ type: "home_budget/change", action, args });
    this._error = "";
  }

  async _quick(action, args) {
    try { await this._change(action, args); } catch (err) { this._error = err.message; }
    this._render();
  }

  _money(cents) {
    return new Intl.NumberFormat(this._hass.locale?.language || navigator.language, { style: "currency", currency: this._data?.region?.currency || this._hass.config?.currency || "EUR" }).format(cents / 100);
  }

  _date(iso, opts = { day: "numeric", month: "short" }) {
    return new Date(`${iso.length === 7 ? `${iso}-01` : iso}T12:00:00`).toLocaleDateString(this._hass.locale?.language || navigator.language, opts);
  }

  _render() {
    const d = this._data;
    let body;
    if (!d) body = `<p class="sub">${esc(this._error || "Loading…")}</p>`;
    else {
      const months = [...Object.keys(d.past).sort(), d.month];
      if (!months.includes(this._month)) this._month = d.month;
      const at = months.indexOf(this._month);
      const old = this._month !== d.month;
      const title = `<div class="month"><button data-month="${months[at - 1] || ""}" ${at ? "" : "disabled"} aria-label="Previous month">‹</button>
        <h2>${esc(this._date(this._month, { month: "long", year: "numeric" }))}</h2>
        <button data-month="${months[at + 1] || ""}" ${old ? "" : "disabled"} aria-label="Next month">›</button></div>`;
      body = old ? `${title}${this._past(d.past[this._month])}` : `${title}
        <nav>${TABS.map(([id, label]) => `<button data-tab="${id}" class="${this._tab === id ? "on" : ""}">${label}</button>`).join("")}</nav>
        ${this._error ? `<p class="error">${esc(this._error)}</p>` : ""}
        ${this[`_${this._tab}`](d)}`;
    }
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card class="card"><div class="wrap">${body}</div></ha-card>`;
    if (this._tab === "import" && d) this._wireImport();
    this.shadowRoot.querySelectorAll("[data-fold]").forEach((el) => el.addEventListener("toggle", () => { this._open[el.dataset.fold] = el.open; }));
    this.shadowRoot.querySelectorAll("[data-month]").forEach((el) => el.addEventListener("click", () => { if (el.dataset.month) { this._month = el.dataset.month; this._error = ""; this._render(); } }));
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((el) => el.addEventListener("click", () => { this._tab = el.dataset.tab; this._error = ""; this._render(); }));
    this.shadowRoot.querySelectorAll("[data-do]").forEach((el) => el.addEventListener("click", () => this._action(el.dataset)));
  }

  _tile(label, value, note = "") {
    return `<div class="tile"><span>${label}</span><b class="${value < 0 ? "neg" : ""}">${this._money(value)}</b><span>${note}</span></div>`;
  }

  _overview(d) {
    const t = d.totals, a = d.account;
    const total = t.paid + t.to_pay;
    let free;
    const until = a && !a.stale ? (a.until ? `Free until ${this._date(a.until)}` : "Free this month") : "Free to spend";
    if (!a) free = `<div class="tile"><span>${until}</span><b>–</b><span>Enter your bank balance</span></div>`;
    else if (a.stale) free = `<div class="tile"><span>${until}</span><b>–</b><span class="warn">Balance is from ${esc(this._date(a.date))}. Update it.</span></div>`;
    else {
      const later = a.still_to_leave - a.before_income;
      free = this._tile(until, a.free, `${this._money(a.balance)} on ${esc(this._date(a.date))}, less ${this._money(a.before_income)} that leaves before ${a.until ? esc(this._date(a.until)) : "the month ends"}${later > 0 ? ` · ${this._money(later)} more leaves after` : ""}`);
    }
    const upcoming = [
      ...[...d.bills.map((r) => ({ ...r, kind: "bill" })), ...this._loanRows(d)]
        .filter((r) => r.due_this_month && !r.paid).map((r) => [r.due, this._payRow(r, r.kind)]),
      ...[...this._planRows(d), ...this._extraRows(d)].filter((r) => !r.paid).map((r) => [r.due, r.html]),
    ].sort((x, y) => x[0].localeCompare(y[0]));
    const asides = d.plans.filter((p) => p.planned && !p.done);
    return `<div class="tiles">
        ${this._tile("Paid this month", t.paid, `of ${this._money(total)}`)}
        ${this._tile("Still to pay", t.to_pay, "bills and loans")}
        ${d.holdings.length ? this._tile("Investments", d.portfolio.value, `${d.portfolio.gain >= 0 ? "+" : ""}${this._money(d.portfolio.gain)} on ${this._money(d.portfolio.cost)}`) : ""}
        ${this._tile("Monthly leftover", t.leftover, d.income_plan.everyday ? `${this._money(d.income_plan.spare)} spare after everyday spending` : "still has to cover food, clothes etc.")}
        ${free}
      </div>
      <div class="bar"><i style="width:${total ? (t.paid / total) * 100 : 0}%"></i></div>
      <button data-do="account">Update bank balance</button>
      <h3>Still to pay this month</h3>
      ${upcoming.map((r) => r[1]).join("") || `<p class="sub">Nothing left to pay.</p>`}
      ${this._investRows(d, false)}
      ${asides.length ? `<h3>Still to put aside</h3>${asides.map((p) => `<div class="row">${this._asideChip(p)}<div class="main" data-do="edit" data-kind="plan" data-id="${p.id}"><div>${esc(p.name)}</div>${this._transferLine(p)}</div><div class="amt">${this._money(p.planned)}</div></div>`).join("")}` : ""}
      <h3>This month</h3>
      ${[["Income", t.income], ["Bills", t.bills], ["Loan and plan payments", t.loan_payments], ["Planned savings", t.savings_planned], ["Regular investing", t.investing], ["Total debt", t.debt], ["Total saved", t.saved], ["Investments value", d.portfolio.value]]
        .map(([l, v]) => `<div class="row"><div class="main">${l}</div><div class="amt">${this._money(v)}</div></div>`).join("")}`;
  }

  _past(m) {
    const t = m.totals;
    const line = (title, sub, amount, chip = "") => `<div class="row">${chip}<div class="main"><div>${esc(title)}</div><span class="sub">${esc(sub)}</span></div><div class="amt">${this._money(amount)}</div></div>`;
    const paid = (r, yes, no) => `<span class="chip ${r.paid ? "paid" : "due"}">${r.paid ? yes : no}</span>`;
    return `<p class="sub">How the month ended. Read only.</p>
      <div class="tiles">
        ${this._tile("Income", t.income)}
        ${this._tile("Paid", t.paid, t.to_pay ? `${this._money(t.to_pay)} not paid` : "everything paid")}
        ${this._tile("Planned leftover", t.leftover)}
        ${this._tile("Total owed", t.debt)}
        ${this._tile("Total saved", t.saved)}
        ${this._tile("Investments", m.invested)}
      </div>
      <h3>Payments</h3>${m.payments.map((r) => line(r.name, `${this._date(r.due)} · ${r.kind}`, r.amount, paid(r, "Paid", "Not paid"))).join("") || `<p class="sub">None.</p>`}
      <h3>Income</h3>${m.income.map((r) => line(r.name, this._date(r.due), r.amount, paid(r, "Received", "Expected"))).join("") || `<p class="sub">None.</p>`}
      <h3>Balances at month end</h3>${m.balances.map((r) => line(r.name, r.kind, r.amount)).join("") || `<p class="sub">None.</p>`}
      ${m.review ? this._fold("past-review", "Saved review", "", `<div class="review">${esc(m.review.text)}</div>`) : ""}`;
  }

  _extraLines(kind, item) {
    const upcoming = item.extras.filter((e) => !e.done), past = item.extras.filter((e) => e.done).slice(-4);
    return [...past, ...upcoming].map((e) => `<div class="extra"><span class="sub">${e.amount < 0 ? "Withdrawal" : "One-off"} ${this._money(Math.abs(e.amount))} · ${esc(this._date(e.due, { day: "numeric", month: "short", year: "numeric" }))}${e.done ? "" : " · planned"}</span>
      <button class="link" data-do="unspot" data-kind="${kind}" data-id="${item.id}" data-extra="${e.id}" aria-label="Delete this one-off">✕</button></div>`).join("");
  }

  _extraRows(d) {
    return d.loans.flatMap((l) => l.extras.filter((e) => e.budget && e.due.slice(0, 7) === d.month).map((e) => ({ paid: e.done, due: e.due, html:
      `<div class="row"><span class="chip ${e.done ? "paid" : "due"}">${e.done ? "Paid" : "Not paid"}</span><div class="main" data-do="tab" data-id="loans"><div>${esc(l.name)}</div><span class="sub">${esc(this._date(e.due))} · one-off payment</span></div><div class="amt">${this._money(e.amount)}</div></div>` })));
  }

  _loanRows(d) {
    return d.loans.flatMap((l) => l.rows.map((row) => ({ ...l, ...row, kind: "loan", due_this_month: true })));
  }

  _payRow(r, kind) {
    const income = kind === "income";
    const label = r.paid ? (income ? "Received" : "Paid") : (income ? "Expected" : "Not paid");
    const chip = r.due_this_month
      ? `<button class="chip ${r.paid ? "paid" : "due"}" data-do="toggle" data-kind="${kind}" data-id="${r.id}" data-period="${r.period}">${label}${r.manual ? " ✎" : ""}</button>`
      : `<span class="chip sub">Not this month</span>`;
    const detail = [this._date(r.due, { weekday: "short", day: "numeric", month: "short" }), r.moved ? "moved to a working day" : "", r.pocket_name ? `from ${r.pocket_name}` : "", kind === "loan" ? "Loan" : r.every > 1 ? FREQ[r.every] : "", r.amount_changed ? "amount changed this month" : "", r.estimate || ""].filter(Boolean).join(" · ");
    return `<div class="row">${chip}<div class="main" data-do="edit" data-kind="${kind}" data-id="${r.id}" data-period="${r.period}"><div>${esc(r.name)}</div><span class="sub">${esc(detail)}</span></div><div class="amt">${this._money(r.due_this_month ? r.month_amount : r.amount)}</div></div>`;
  }

  _planRows(d) {
    const rows = [];
    const row = (plan, paid, manual, due, title, detail, amount, attrs) => rows.push({ paid, due, html:
      `<div class="row"><button class="chip ${paid ? "paid" : "due"}" ${attrs}>${paid ? "Paid" : "Not paid"}${manual ? " ✎" : ""}</button>
        <div class="main" data-do="edit" data-kind="plan" data-id="${plan.id}"><div>${esc(title)}</div><span class="sub">${esc(detail)}</span></div>
        <div class="amt">${this._money(amount)}</div></div>` });
    d.plans.forEach((p) => {
      p.monthly_rows.forEach((m) => row(p, m.paid, m.manual, m.due, p.name, `${this._date(m.due)} · PCP monthly${m.moved ? " · moved to a working day" : ""}${p.pocket_name ? ` · from ${p.pocket_name}` : ""}`, m.amount, `data-do="toggle" data-kind="plan" data-id="${p.id}" data-period="${m.period}"`));
      p.payments.filter((x) => x.due_this_month).forEach((x) => row(p, x.paid, x.manual, x.due,
        `${p.name}${p.type === "pcp" ? " balloon" : ""}`,
        [this._date(x.due), x.overdue ? "overdue" : "", x.from_savings ? `${this._money(x.from_savings)} from savings` : ""].filter(Boolean).join(" · "),
        x.amount, `data-do="payment" data-id="${p.id}" data-payment="${x.id}"`));
    });
    return rows.sort((a, b) => a.due.localeCompare(b.due));
  }

  _asideChip(p) {
    if (!p.planned && !p.done) return "";
    return `<button class="chip ${p.done ? "paid" : "due"}" data-do="aside" data-id="${p.id}">${p.done ? `Put aside ${this._money(p.planned)}` : "Put aside"}</button>`;
  }

  _planCard(p) {
    const left = p.type === "pcp" ? `${p.months_left} monthly payments left of ${this._money(p.monthly)}` : `${p.payments.filter((x) => !x.paid).length} of ${p.payments.length} payments left`;
    const next = p.payments.filter((x) => !x.paid);
    const advice = !p.to_save_for ? "Nothing left to save for" : p.saved >= p.to_save_for ? "Fully saved" : p.needed_next ? `Set aside ${this._money(p.needed_next)} a month${p.done ? " from next month" : ""}` : "Due now";
    return `<div class="row">${this._asideChip(p)}<div class="main" data-do="edit" data-kind="plan" data-id="${p.id}"><div>${esc(p.name)}</div>
        <span class="sub">${esc(left)}</span>
        ${next.map((x) => `<span class="sub ${x.overdue ? "warn" : ""}">${p.type === "pcp" ? "Balloon " : ""}${this._money(x.amount)} on ${esc(this._date(x.due, { day: "numeric", month: "short", year: "numeric" }))}</span>`).join("")}
        ${p.to_save_for ? `<div class="bar"><i style="width:${p.progress * 100}%"></i></div>` : ""}
        <span class="sub">${this._money(p.saved)} saved of ${this._money(p.to_save_for)} · ${esc(advice)}</span></div>
      <div class="amt">${this._money(p.owed)}<span class="sub">owed</span></div></div>`;
  }

  _bills(d) {
    const due = d.bills.filter((r) => r.due_this_month), other = d.bills.filter((r) => !r.due_this_month);
    const loans = this._loanRows(d);
    return `${this._pockets(d)}${due.map((r) => this._payRow(r, "bill")).join("") || `<p class="sub">No bills due this month.</p>`}
      ${loans.length || this._planRows(d).length || this._extraRows(d).length ? `<h3>Loan and plan payments</h3>${loans.map((r) => this._payRow(r, "loan")).join("")}${[...this._planRows(d), ...this._extraRows(d)].map((r) => r.html).join("")}` : ""}
      ${other.length ? `<h3>Later</h3>${other.map((r) => this._payRow(r, "bill")).join("")}` : ""}
      ${this._investRows(d, true)}
      <button class="primary add" data-do="new" data-kind="bill">Add bill</button>
      <button class="add" data-do="new" data-kind="pocket">${d.pockets.length ? "Add another pocket" : "Add a pocket for bills"}</button>`;
  }

  _pockets(d) {
    if (!d.pockets.length) return "";
    const money = (c) => this._money(c);
    const day = (iso) => this._date(iso, { weekday: "short", day: "numeric", month: "short" });
    const cards = d.pockets.map((p) => {
      const advice = p.topup
        ? (p.gap < 0 ? `<span class="warn">Top-up is ${money(-p.gap)} a month short of what its payments need</span>`
          : p.gap > 0 ? `<span class="good">${money(p.gap)} a month more than its payments need</span>` : `<span class="good">Top-up matches its payments</span>`)
        : (p.need ? `<span class="warn">No top-up entered; its payments need ${money(p.suggested)} a month</span>` : "");
      let projection;
      if (p.balance === null) projection = `<p class="sub">Enter a balance to see how this month will go.</p>`;
      else if (p.stale) projection = `<p class="warn">The balance is from ${esc(this._date(p.balance_date))}. Update it to project this month.</p>`;
      else if (p.lowest.short) projection = `<p class="warn">Runs short by ${money(p.lowest.short)} around ${esc(day(p.lowest.date))}.</p>`;
      else projection = `<p class="good">Lowest this month: ${money(p.lowest.balance)} on ${esc(day(p.lowest.date))}; ${money(p.end)} at month end.</p>`;
      const events = p.events.length ? `<table>${p.events.map((e) => `<tr><td>${esc(day(e.date))}</td><td>${esc(e.label)}</td><td class="amt ${e.amount < 0 ? "" : "good"}">${money(e.amount)}</td><td class="amt ${e.balance < 0 ? "neg" : ""}">${money(e.balance)}</td></tr>`).join("")}</table>` : "";
      const bills = p.bills.length ? this._table(p.bills.map((b) => ({ label: b.name, amount: b.share, note: b.every > 1 ? `${money(b.amount)} every ${b.every} months, shown per month` : "" })))
        : `<p class="sub">Nothing is paid from it yet. Choose it under "Paid from" when editing a bill, loan or PCP.</p>`;
      const right = `${p.lowest && p.lowest.short ? `<span class="neg">short</span>` : ""}<b>${p.balance === null ? "–" : money(p.balance)}</b>`;
      return this._fold(`pocket-${p.id}`, p.name, right, `
        <p>Its payments need <b>${money(p.need)}</b> a month${p.topup ? `; top-up ${money(p.topup)} around day ${p.topup_day}` : ""}. ${advice}</p>
        ${p.topup && !p.gap && !p.need ? "" : p.need && (p.gap === null || p.gap < 0) ? `<p class="sub">Suggested top-up: ${money(p.suggested)} a month.</p>` : ""}
        ${projection}${events}
        <h3>Payments from this pocket (monthly share)</h3>${bills}
        <div class="under"><button class="chip due" data-do="pbalance" data-id="${p.id}">Update balance</button><button class="chip" data-do="edit" data-kind="pocket" data-id="${p.id}">Edit pocket</button></div>`, true);
    }).join("");
    return `<h3>Pockets</h3>${cards}<h3>Bills</h3>`;
  }

  _income(d) {
    return `${d.incomes.map((r) => this._payRow(r, "income")).join("") || `<p class="sub">Add your pay and any other regular income.</p>`}
      <button class="primary add" data-do="new" data-kind="income">Add income</button>
      <h3>Everyday spending (monthly estimates)</h3>
      ${d.allowances.map((a) => `<div class="row"><div class="main" data-do="edit" data-kind="allowance" data-id="${a.id}"><div>${esc(a.name)}</div></div><div class="amt">${this._money(a.amount)}</div></div>`).join("") || `<p class="sub">Food, fuel, clothes, going out. Rough figures are fine; nothing here is tracked or marked paid.</p>`}
      <button class="add" data-do="new" data-kind="allowance">Add estimate</button>`;
  }

  _loans(d) {
    return `${d.loans.length || d.plans.length ? `<div class="tiles">${this._tile("Total owed", d.totals.debt)}</div>` : `<p class="sub">No loans yet.</p>`}
      ${d.loans.map((l) => `<div class="row"><div class="main" data-do="edit" data-kind="loan" data-id="${l.id}"><div>${esc(l.name)}</div>
        <span class="sub">${l.rate}% · ${this._money(l.payment)} on day ${l.day}</span>
        <span class="sub ${l.never_repaid ? "warn" : ""}">${l.balance === 0 ? "Paid off" : l.never_repaid ? "Payment does not cover the interest" : `${l.months_left} payments left, ends ${esc(this._date(l.payoff_month, { month: "short", year: "numeric" }))} · ${this._money(l.interest_left)} interest to come`}</span></div>
        <div class="amt">${this._money(l.balance)}</div></div>
        <div class="under">${this._extraLines("loan", l)}<button class="chip" data-do="spot" data-kind="loan" data-id="${l.id}">+ One-off payment</button><button class="chip" data-do="whatif" data-id="${l.id}">What if…</button></div>`).join("")}
      ${d.plans.length ? `<h3>PCP and payment plans</h3>${d.plans.map((p) => this._planCard(p)).join("")}` : ""}
      <button class="primary add" data-do="new" data-kind="loan">Add loan</button>
      <button class="add" data-do="new" data-kind="pcp">Add car PCP</button>
      <button class="add" data-do="new" data-kind="instalments">Add payment plan</button>`;
  }

  _investRows(d, all) {
    const rows = d.holdings.flatMap((h) => (h.recurring ? h.recurring.rows : []).map((r) => ({ ...r, h }))).filter((r) => all || !r.done);
    if (!rows.length) return "";
    return `<h3>Regular investing</h3>${rows.map((r) => `<div class="row"><span class="chip ${r.done ? "paid" : "due"}">${r.done ? "Invested" : "Not yet"}</span>
      <div class="main" data-do="edit" data-kind="holding" data-id="${r.h.id}"><div>${esc(r.h.name)}</div><span class="sub">${esc(this._date(r.due, { weekday: "short", day: "numeric", month: "short" }))}${r.earlier ? " · not added to your shares automatically" : r.done && !r.recorded ? " · waiting for a price" : ""}</span></div>
      <div class="amt">${this._money(r.amount)}</div></div>`).join("")}`;
  }

  _transferLine(p) {
    if (!p.save_date) return "";
    const when = this._date(p.save_date, { weekday: "short", day: "numeric", month: "short" });
    return `<span class="sub">${p.done ? `Added this month · day ${when}` : p.save_date > this._data.today ? `Adds automatically ${when}` : `Not added this month (${when})`}</span>`;
  }

  _interestLine(p) {
    if (!p.rate) return "";
    return `<span class="sub">${p.rate}% · about ${this._money(p.monthly_interest)} a month${p.dirt && this._data.region.savings_tax ? ` after ${this._data.region.savings_tax_name}` : ""}${p.earned ? ` · ${this._money(p.earned)} earned so far` : ""}</span>`;
  }

  _code() { return this._data?.region?.currency || "EUR"; }

  _taxName() {
    const r = this._data.region;
    return r.savings_tax ? `${+(r.savings_tax * 100).toFixed(2)}% ${r.savings_tax_name}` : "";
  }

  _interestFields(i) {
    return this._field("Day of month you add to it (optional; added automatically)", "save_day", i.save_day || "", `type="number" min="1" max="31"`)
      + this._field("Interest rate (% a year, 0 if none)", "rate", i.rate ?? 0, `type="number" step="0.001" min="0" max="100" inputmode="decimal"`)
      + `<label ${this._taxName() ? "" : "hidden"}><input type="checkbox" name="dirt" ${i.dirt === false ? "" : "checked"}>Take ${esc(this._taxName())} off the interest</label>`;
  }

  _savings(d) {
    return `${d.savings.length || d.plans.length ? `<div class="tiles">${this._tile("Total saved", d.totals.saved, d.plans.length ? "includes PCP and plan money" : "")}${d.totals.interest ? this._tile("Interest a month", d.totals.interest, "estimate, after any tax") : ""}</div>` : `<p class="sub">Add a general pot or a goal.</p>`}
      ${d.savings.map((p) => `<div class="row">
        ${p.planned || p.done ? `<button class="chip ${p.done ? "paid" : "due"}" data-do="saved" data-id="${p.id}">${p.done ? "Added" : "Add"} ${this._money(p.planned)}</button>` : ""}
        <div class="main" data-do="edit" data-kind="savings" data-id="${p.id}"><div>${esc(p.name)}</div>
        ${p.target ? `<div class="bar"><i style="width:${p.progress * 100}%"></i></div><span class="sub">${Math.round(p.progress * 100)}% of ${this._money(p.target)}${p.target_date ? ` by ${esc(this._date(p.target_date, { month: "short", year: "numeric" }))}` : ""}${p.needed_monthly ? ` · needs ${this._money(p.needed_monthly)} a month` : ""}</span>` : `<span class="sub">General savings</span>`}${this._transferLine(p)}${this._interestLine(p)}</div>
        <div class="amt">${this._money(p.balance)}</div><button data-do="spot" data-kind="savings" data-id="${p.id}" aria-label="One-off payment in or out">±</button></div>${p.extras.length ? `<div class="under">${this._extraLines("savings", p)}</div>` : ""}`).join("")}
      ${d.plans.length ? `<h3>Saved for PCP and payment plans</h3>${d.plans.map((p) => `<div class="row">${this._asideChip(p)}<div class="main" data-do="edit" data-kind="plan" data-id="${p.id}"><div>${esc(p.name)}</div>
        ${p.to_save_for ? `<div class="bar"><i style="width:${p.progress * 100}%"></i></div>` : ""}
        <span class="sub">${p.to_save_for ? `of ${this._money(p.to_save_for)} still to be paid` : "nothing left to save for"}</span>${this._transferLine(p)}${this._interestLine(p)}</div>
        <div class="amt">${this._money(p.saved)}</div><button data-do="spot" data-kind="plan" data-id="${p.id}" aria-label="One-off payment in or out">±</button></div>${p.extras.length ? `<div class="under">${this._extraLines("plan", p)}</div>` : ""}`).join("")}` : ""}
      <button class="primary add" data-do="new" data-kind="savings">Add savings</button>`;
  }

  _list(kind) { return this._data[{ bill: "bills", income: "incomes", loan: "loans", savings: "savings", plan: "plans", holding: "holdings", allowance: "allowances", pocket: "pockets" }[kind]]; }

  _action({ do: what, kind, id, payment, period, extra, sure }) {
    if (what === "read") return this._upload(false);
    if (what === "keep") return this._upload(true);
    if (what === "discard") { this._file = null; this._preview = null; return this._render(); }
    if (what === "dismiss") return this._history({ dismiss: id });
    if (what === "restore") return this._history({ restore: true });
    if (what === "fix") {
      const found = this._past_imports.findings.find((f) => f.id === id);
      const item = found.item;
      if (found.form === "loan") return this._form("loan", item.id ? { ...this._list("loan").find((r) => r.id === item.id), balance: item.balance ?? undefined, payment: item.payment, rows: this._list("loan").find((r) => r.id === item.id).rows } : { ...item, rows: [] });
      return this._form(found.form, found.form === "bill" || found.form === "income" ? { overrides: {}, ...item } : item);
    }
    if (what === "forget") {
      if (this._confirm !== id) { this._confirm = id; this.shadowRoot.querySelector(`[data-do="forget"][data-id="${id}"]`).textContent = "Tap again"; return; }
      this._confirm = null;
      return this._history({ delete: id });
    }
    if (what === "tab") { this._tab = id; return this._render(); }
    if (what === "spot") return this._spotForm(kind, this._list(kind).find((r) => r.id === id));
    if (what === "whatif") return this._whatIf(this._list("loan").find((r) => r.id === id));
    if (what === "unspot") {
      const key = `${id}:${extra}`;
      if (this._confirm !== key) { this._confirm = key; const el = this.shadowRoot.querySelector(`[data-extra="${extra}"]`); el.textContent = "Tap again to delete"; return; }
      this._confirm = null;
      return this._quick("delete_extra", { kind, id, extra });
    }
    if (what === "new") return kind === "pcp" || kind === "instalments" ? this._planForm(kind) : kind === "holding" ? this._holdingForm() : kind === "pocket" ? this._pocketForm() : this._form(kind);
    if (what === "pbalance") return this._pocketBalanceForm(this._list("pocket").find((r) => r.id === id));
    if (what === "refresh") return this._slow("refresh", "_refreshing");
    if (what === "review") return this._slow("review", "_writing");
    if (what === "payment") {
      const x = this._list("plan").find((p) => p.id === id).payments.find((r) => r.id === payment);
      return this._quick("set_payment", { id, payment, paid: x.manual ? null : !x.paid });
    }
    if (what === "aside") {
      const p = this._list("plan").find((r) => r.id === id);
      return p.done ? this._quick("plan_aside", { id, amount: null }) : this._asideForm(p);
    }
    if (what === "account") return this._accountForm();
    if (what === "saved") return this._quick("savings_done", { id, done: !this._list("savings").find((p) => p.id === id).done });
    const list = this._list(kind);
    const item = list.find((r) => r.id === id && r.period === period) || list.find((r) => r.id === id);
    if (what === "edit") {
      if (kind === "plan") return this._planForm(item.type, item);
      if (kind === "pocket") return this._pocketForm(item);
      return kind === "holding" ? this._holdingForm(item) : this._form(kind, item);
    }
    if (what === "toggle") {
      const row = kind === "plan" ? item.monthly_rows.find((r) => r.period === period) : kind === "loan" ? item.rows.find((r) => r.period === period) : item;
      if (row.locked) { this._error = "This payment is already in the balance you entered. Edit the loan to change it."; return this._render(); }
      // A manual setting is cleared by tapping again, so it follows the date once more.
      return this._quick("set_paid", { kind, id, period, paid: row.manual ? null : !row.paid });
    }
  }

  async _slow(type, flag) {
    if (this[flag]) return;
    this[flag] = true;
    this._error = "";
    this._render();
    try { this._data = await this._hass.callWS({ type: `home_budget/${type}` }); }
    catch (err) { this._error = err.message; }
    this[flag] = false;
    if (!this.shadowRoot.querySelector("dialog")) this._render();
  }

  _invest(d) {
    const t = d.portfolio;
    const head = d.holdings.length ? `<div class="tiles">
        ${this._tile("Value", t.value, t.unpriced ? `${t.unpriced} without a price` : "")}
        ${this._tile("Invested", t.cost)}
        ${this._tile("Gain or loss", t.gain, t.cost ? `${((t.gain / t.cost) * 100).toFixed(1)}%` : "")}
        ${d.region.preset === "IE" ? this._tile("Tax if sold today", t.tax, `ETF ${this._money(t.exit_tax)} · shares ${this._money(t.cgt)}`) : d.region.gains_tax ? this._tile("Tax if sold today", t.tax, `${+(d.region.gains_tax * 100).toFixed(2)}% of net gain`) : ""}
      </div>` : `<p class="sub">Add your ETFs and shares.</p>`;
    const rows = d.holdings.map((h) => {
      const price = h.price === null ? (h.price_error || "waiting for a price") : `${this._money(Math.round(h.price * 100))} each${h.manual_price !== null ? " (entered by you)" : h.price_at ? `, ${this._date(h.price_at.slice(0, 10))} ${h.price_at.slice(11, 16)}` : ""}`;
      return `<div class="row"><div class="main" data-do="edit" data-kind="holding" data-id="${h.id}"><div>${esc(h.name)}</div>
        <span class="sub">${esc([KIND[h.kind], h.listing ? `${h.symbol} (${h.listing})` : h.symbol, `${+h.units.toFixed(6)} units`].filter(Boolean).join(" · "))}</span>
        <span class="sub ${h.price_error ? "warn" : ""}">${esc(price)}${h.price_error && h.price !== null ? " · latest lookup failed" : ""}</span>
        ${h.recurring ? `<span class="sub">${this._money(h.recurring.amount)} on day ${h.recurring.day} each month${h.recurring.next ? ` · next ${esc(this._date(h.recurring.next))}` : ""}</span>` : ""}
        ${h.lots.some((x) => x.assumed) ? `<span class="sub warn">Cost or date assumed: gain and tax count from when you entered it</span>` : ""}
        ${h.lots.some((x) => x.estimated) ? `<span class="sub warn">${h.lots.filter((x) => x.estimated).length} automatic purchase(s) with estimated units</span>` : ""}
        ${h.deemed ? `<span class="sub">8-year date ${esc(this._date(h.deemed, { day: "numeric", month: "short", year: "numeric" }))}${h.deemed_tax !== null ? ` · about ${this._money(h.deemed_tax)} at today's price` : ""}</span>` : ""}</div>
        <div class="amt">${h.value === null ? "–" : this._money(h.value)}${h.gain === null ? "" : `<span class="sub ${h.gain < 0 ? "neg" : "good"}">${h.gain > 0 ? "+" : ""}${this._money(h.gain)}</span>`}</div></div>`;
    }).join("");
    return `${head}${rows}
      <button class="primary add" data-do="new" data-kind="holding">Add investment</button>
      ${d.holdings.length ? `<button class="add" data-do="refresh">${this._refreshing ? "Refreshing…" : "Refresh prices"}</button>` : ""}
      <p class="sub">${d.region.preset === "IE" ? `Tax is a rough estimate, not advice: exit tax ${Math.round(t.exit_rate * 100)}% on ETF gains, CGT ${Math.round(t.cgt_rate * 100)}% on share gains above €1,270, ignoring other sales, past losses and tax already paid.` : d.region.gains_tax ? "Tax is a flat estimate from your own rate, without allowances or special rules. Not advice." : "No tax estimate. Rates can be set under the integration's Configure options."} Prices come from Yahoo Finance (unofficial).</p>`;
  }

  _table(rows) {
    return `<table>${rows.map((r) => `<tr><td class="mark ${r.done === true ? "good" : r.done === false ? "warn" : ""}">${r.done === true ? "✓" : r.done === false ? "○" : ""}</td>
      <td>${esc(r.label)}${r.note ? `<span class="sub">${esc(r.note)}</span>` : ""}</td>
      <td class="amt ${r.amount < 0 ? "neg" : ""}">${this._money(r.amount)}</td></tr>`).join("")}</table>`;
  }

  _fold(key, title, right, body, openByDefault = false) {
    const open = this._open[key] ?? openByDefault;
    return `<details class="fold" data-fold="${key}" ${open ? "open" : ""}><summary><span class="title">${esc(title)}</span><span class="right">${right}</span></summary>${body}</details>`;
  }

  _review(d) {
    const p = d.income_plan;
    const money = (c) => this._money(c);
    const summary = [["Income", p.income, ""]];
    d.allocation.forEach((s) => summary.push([s.title, -s.total, ""]));
    summary.push(["Left for everyday life", p.left, "total"]);
    if (p.everyday) summary.push(["Everyday estimates", -p.everyday, ""], [p.spare < 0 ? "Short" : "Truly spare", p.spare, "total"]);
    const top = `<table class="summary">${summary.map(([label, value, cls]) => `<tr class="${cls}"><td>${esc(label)}</td><td class="amt ${value < 0 && cls ? "neg" : ""}">${value < 0 && !cls ? "− " : ""}${money(cls ? value : Math.abs(value))}</td></tr>`).join("")}</table>
      <p class="sub">${p.left > 0 ? `About ${money(p.per_week)} a week for everyday life.` : ""}${p.payday ? ` Your bank balance allows about ${money(p.payday.per_day)} a day until ${esc(this._date(p.payday.date))}.` : ""}</p>`;

    const warnings = d.checks.filter((c) => c.level === "warn");
    const alerts = warnings.map((c) => `<div class="alert">⚠ ${esc(c.text)}</div>`).join("");

    const sections = d.allocation.map((s) => {
      const waiting = s.rows.filter((r) => !r.done).length;
      return this._fold(s.title, s.title, `${waiting ? `<span class="sub">${waiting} to do</span>` : `<span class="good">done</span>`}<b>${money(s.total)}</b>`, this._table(s.rows));
    }).join("");

    const book = d.portfolio;
    const holdings = d.holdings.length ? this._fold("holdings", "Your ETFs and shares", `<span class="sub ${book.gain < 0 ? "neg" : "good"}">${book.gain >= 0 ? "+" : ""}${money(book.gain)}</span><b>${money(book.value)}</b>`,
      `<table>${d.holdings.map((h) => `<tr><td>${esc(h.name)}<span class="sub">${esc([KIND[h.kind], `${+h.units.toFixed(4)} units`].join(" · "))}</span>
        ${h.recurring ? `<span class="sub">${money(h.recurring.amount)} a month${h.recurring.next ? `, next ${esc(this._date(h.recurring.next))}` : ""}</span>` : ""}</td>
        <td class="amt">${h.value === null ? "–" : money(h.value)}${h.gain === null ? "" : `<span class="sub ${h.gain < 0 ? "neg" : "good"}">${h.gain >= 0 ? "+" : ""}${money(h.gain)}</span>`}</td></tr>`).join("")}</table>
       <p class="sub">Paid in ${money(book.cost)}${book.tax ? ` · estimated tax if sold today ${money(book.tax)}` : ""}.</p>`, true) : "";
    const standing = `<h3>Where you stand</h3><table class="summary"><tr><td>Saved</td><td class="amt">${money(d.totals.saved)}</td></tr>${d.holdings.length ? `<tr><td>ETFs and shares</td><td class="amt">${money(book.value)}</td></tr>` : ""}<tr><td>Owed</td><td class="amt">${money(d.totals.debt)}</td></tr></table>`;

    let everyday;
    if (p.everyday) {
      everyday = this._fold("everyday", "Everyday estimates", `<b>${money(p.everyday)}</b>`, this._table(d.allowances.map((a) => ({ label: a.name, amount: a.amount }))));
      if (p.split.length) everyday += this._fold("spare", "How to use the spare money", `<b>${money(p.spare)}</b>`, `${this._table(p.split)}<p class="sub">A rule of thumb: bills that are not monthly, goals behind schedule, an emergency fund of three months' costs, then expensive debt.</p>`, true);
    } else everyday = `<p class="sub">Add everyday estimates on the Income tab to see what is truly spare.</p>`;
    const ahead = p.reserves.length ? this._fold("reserves", "Bills that are not monthly", `<b>${money(p.reserves.reduce((n, r) => n + r.amount, 0))}</b>`, `<p class="sub">Share to keep back each month.</p>${this._table(p.reserves)}`) : "";

    const other = d.checks.filter((c) => c.level !== "warn");
    const checks = other.length ? this._fold("checks", "Other checks", `<span class="sub">${other.length}</span>`, `<ul>${other.map((c) => `<li class="${c.level}">${esc(c.text)}</li>`).join("")}</ul>`) : "";

    const info = d.ai || { configured: false };
    let ai;
    if (!info.configured) {
      ai = this._fold("ai", "AI comments", `<span class="sub">off</span>`, `<p class="sub">No AI is chosen, so nothing is sent anywhere. Everything on this page is calculated. To add short comments, choose one under the integration's Configure options.</p>`);
    } else {
      const written = d.review && d.review.by !== null;
      const remarks = written ? d.review.text.split("\n\nAI comments\n")[1] || "The model added no usable comments." : "No comments yet.";
      ai = this._fold("ai", "AI comments", written ? `<span class="sub">${esc(this._date(d.review.created.slice(0, 10)))}</span>` : "",
        `${info.external ? `<p class="sub warn">${esc(info.name)} is not local: writing a review sends your budget figures to it.</p>` : ""}
         <div class="review">${esc(remarks)}</div>
         ${written && d.review.by ? `<p class="sub">Written by ${esc(d.review.by)}.</p>` : ""}
         ${info.allowed ? `<button class="primary add" data-do="review">${this._writing ? "Writing… this can take a minute" : "Write a new review"}</button>` : `<p class="warn">This AI is missing or not confirmed. Open the integration's Configure options.</p>`}
         <p class="sub">Figures on this page are calculated by the card. Only these comments come from the model, and they can be wrong. Not financial advice.</p>`);
    }

    return `${top}${alerts}${sections}${holdings}${everyday}${ahead}${checks}${ai}${standing}`;
  }

  _pocketSelect(current) {
    if (!this._data.pockets.length) return "";
    return `<label>Paid from<select name="pocket"><option value="">Main account, not a pocket</option>${this._data.pockets.map((p) => `<option value="${p.id}" ${p.id === current ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select></label>`;
  }

  _pocketForm(item) {
    const i = item || {};
    const fields = this._field("Name", "name", i.name, `maxlength="80" required`)
      + this._moneyField(`Balance now${i.balance_date ? ` (entered ${this._date(i.balance_date)})` : ""}, optional`, "balance", i.balance, `min="0"`)
      + this._moneyField("Monthly top-up into the pocket (optional)", "topup", i.topup || null, `min="0"`)
      + this._field("Day of the month the top-up arrives", "topup_day", i.topup_day || "", `type="number" min="1" max="31"`)
      + `<p class="sub">Choose this pocket under "Paid from" on each bill it pays. The top-up leaves your main account, and the bills leave the pocket. Entering the balance lets the card project the month.</p>`;
    this._dialog(`${item ? "Edit" : "Add"} pocket`, fields, async (f) => {
      const v = (n) => f.namedItem(n).value;
      await this._change("save", { kind: "pocket", item: { ...(item ? { id: item.id } : {}), name: v("name"),
        balance: v("balance") === "" ? null : toCents(v("balance")), topup: v("topup") === "" ? 0 : toCents(v("topup")), topup_day: v("topup_day") === "" ? 0 : Number(v("topup_day")) } });
    }, item ? () => this._change("delete", { kind: "pocket", id: item.id }) : null);
  }

  _pocketBalanceForm(p) {
    this._dialog(`Balance of ${p.name}`, this._moneyField("What the pocket holds right now", "balance", p.balance, `min="0" required`)
      + `<p class="sub">Enter it as the bank shows it. Anything marked paid at this moment counts as already out.</p>`,
      (f) => this._change("pocket_balance", { id: p.id, balance: toCents(f.namedItem("balance").value) }));
  }

  async _history(change) {
    try { this._past_imports = await this._hass.callWS({ type: "home_budget/history", ...change }); }
    catch (err) { this._error = err.message; }
    if (!this.shadowRoot.querySelector("dialog")) this._render();
  }

  _import(d) {
    if (!this._past_imports) { if (!this._loadingImports) { this._loadingImports = true; this._history({}).finally(() => { this._loadingImports = false; }); } return `<p class="sub">Loading…</p>`; }
    const h = this._past_imports, p = this._preview, s = this._settings || {};
    const pick = (name, label, options, value) => `<label>${label}<select name="${name}">${options.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(value ?? "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
    const form = `<p class="sub">Import past statements to find bills, savings and loan details you may have missed. Nothing in your budget changes until you save it yourself. Files are read inside Home Assistant.</p>
      <label>Statement file (PDF, CSV, Excel, OFX/QFX or CAMT)<input type="file" name="file" accept=".pdf,.csv,.txt,.xlsx,.ofx,.qfx,.xml"></label>
      ${this._file ? `<p class="sub">Chosen: ${esc(this._file.name)}</p>` : ""}
      ${pick("account", "What is it?", [["current", "Current account (bills, spending, income)"], ["savings", "Savings account or pot"], ["loan", "Loan account"]], this._account)}
      ${this._field("Name for this account (use the same name next time)", "name", this._accountName || "", `maxlength="60"`)}
      <button class="primary add" data-do="read">${this._reading ? "Reading…" : "Read file"}</button>
      <p class="sub"><a href="/home_budget_static/import-template.csv" download="home-budget-template.csv" target="_blank">Download the template</a> if your file is not recognised.</p>`;
    let preview = "";
    if (p) {
      const cols = p.columns ? p.columns.map((c, i) => [i, c || `Column ${i + 1}`]) : null;
      const mapping = (field, label) => pick(`map:${field}`, label, [["", "—"], ...cols], p.mapping?.[field]);
      const sections = Object.keys(p.sections || {}).filter((k) => k);
      preview = `<h3>Check before keeping</h3>
        <p>${esc(p.format)} · ${p.count} lines${p.first ? ` · ${esc(p.first)} to ${esc(p.last)}` : ""}<span class="sub">In ${this._money(p.money_in)} · out ${this._money(p.money_out)}${p.checked ? ` · ${p.checked.agree} of ${p.checked.of} agree with the running balance` : ""}</span></p>
        ${(p.warnings || []).map((w) => `<div class="alert">⚠ ${esc(w)}</div>`).join("")}
        <table>${(p.preview || []).map((r) => `<tr><td>${esc(r.date)}<span class="sub">${esc(r.section || "")}</span></td><td>${esc(r.text)}<span class="sub">${esc(r.detail)}</span></td><td class="amt ${r.amount < 0 ? "" : "good"}">${this._money(r.amount)}</td></tr>`).join("")}</table>
        ${this._fold("import-settings", "Something wrong? Adjust how it is read", "", `
          ${p.date_order ? pick("date_order", "Date order", [["dmy", "Day, month, year"], ["mdy", "Month, day, year"]], s.date_order || p.date_order) : ""}
          ${p.decimal ? pick("decimal", "Decimal separator", [[".", "Point: 1,234.56"], [",", "Comma: 1.234,56"]], s.decimal || p.decimal) : ""}
          <label><input type="checkbox" name="flip" ${s.flip ? "checked" : ""}>Money in and out are the wrong way round</label>
          ${cols ? mapping("date", "Date column") + mapping("description", "Description column") + mapping("amount", "Amount column") + mapping("debit", "Money out column") + mapping("credit", "Money in column") + mapping("balance", "Balance column") : ""}
          ${sections.length > 1 ? `<p class="sub">Parts of the file to keep:</p>${sections.map((k) => `<label><input type="checkbox" data-section="${esc(k)}" ${!s.sections || s.sections.includes(k) ? "checked" : ""}>${esc(k)} (${p.sections[k]})</label>`).join("")}` : ""}
          <button class="add" data-do="read">Read again with these settings</button>`, !p.count || !!(p.warnings || []).length)}
        <div class="actions"><button data-do="discard">Discard</button><button class="primary" data-do="keep" ${p.count ? "" : "disabled"}>Keep ${p.count} lines</button></div>`;
    }
    const groups = [["missing", "Not in your budget"], ["differs", "Different from your budget"], ["loans", "Loans"], ["savings", "Savings"], ["income", "Regular income"], ["everyday", "Everyday spending"], ["unseen", "In your budget but not seen"]];
    const findings = groups.map(([key, title]) => {
      const rows = h.findings.filter((f) => f.group === key);
      if (!rows.length) return "";
      return this._fold(`found-${key}`, title, `<span class="sub">${rows.length}</span>`, rows.map((f) => `<div class="row"><div class="main"><div class="wrap-text">${esc(f.title)}</div><span class="sub">${esc(f.detail)}</span>
        <div class="under">${f.form ? `<button class="chip due" data-do="fix" data-id="${f.id}">${f.item?.id ? "Review change" : "Review and add"}</button>` : ""}<button class="chip" data-do="dismiss" data-id="${f.id}">Dismiss</button></div></div></div>`).join(""), key === "missing" || key === "differs");
    }).join("");
    const kinds = { current: "Current", savings: "Savings", loan: "Loan" };
    return `${this._notice ? `<p class="good">${esc(this._notice)}</p>` : ""}${p ? preview : form}
      ${h.imports.length ? `<h3>What you may have missed</h3>${h.span_months === 1 ? `<p class="sub">Only about one month of current account data. Import 3 to 12 months to find repeating payments reliably.</p>` : ""}
        ${findings || `<p class="sub">Nothing new found.</p>`}
        ${h.dismissed ? `<button class="link" data-do="restore">Show ${h.dismissed} dismissed again</button>` : ""}
        <h3>Imported</h3>${h.imports.map((i) => `<div class="row"><div class="main"><div>${esc(i.name)}</div><span class="sub">${kinds[i.account]} · ${i.count} lines · ${esc(i.first)} to ${esc(i.last)}</span></div><button data-do="forget" data-id="${i.id}">Delete</button></div>`).join("")}` : ""}`;
  }

  _wireImport() {
    const root = this.shadowRoot;
    const file = root.querySelector("input[name=file]");
    if (file) file.addEventListener("change", () => { this._file = file.files[0] || null; this._settings = {}; this._notice = ""; });
    const keep = (name, prop) => { const el = root.querySelector(`[name=${name}]`); if (el) el.addEventListener("input", () => { this[prop] = el.value; }); };
    keep("account", "_account"); keep("name", "_accountName");
  }

  _readSettings() {
    const root = this.shadowRoot;
    if (!this._preview) return this._settings || {};
    const s = { mapping: {} };
    for (const name of ["date_order", "decimal"]) { const el = root.querySelector(`[name=${name}]`); if (el) s[name] = el.value; }
    s.flip = !!root.querySelector("[name=flip]")?.checked;
    root.querySelectorAll("select[name^='map:']").forEach((el) => { if (el.value !== "") s.mapping[el.name.slice(4)] = Number(el.value); });
    const boxes = [...root.querySelectorAll("[data-section]")];
    if (boxes.length) { s.sections = boxes.filter((b) => b.checked).map((b) => b.dataset.section); if ("" in (this._preview.sections || {})) s.sections.push(""); }
    return s;
  }

  async _upload(commit) {
    if (this._reading) return;
    if (!this._file) { this._error = "Choose a file first."; return this._render(); }
    if (commit && !(this._accountName || "").trim()) { this._error = "Give the account a name, then keep the lines."; this._preview = null; return this._render(); }
    this._settings = this._readSettings();
    const body = new FormData();
    body.append("file", this._file);
    body.append("settings", JSON.stringify(this._settings));
    body.append("account", this._account || "current");
    body.append("name", this._accountName || "");
    if (commit) body.append("commit", "1");
    this._reading = true; this._error = ""; this._notice = ""; this._render();
    try {
      const reply = await this._hass.fetchWithAuth("/api/home_budget/import", { method: "POST", body });
      const result = await reply.json();
      if (!reply.ok) throw new Error(result.message || "The file could not be read");
      if (commit) {
        this._notice = `Kept ${result.imported} lines${result.skipped ? `; ${result.skipped} were already imported` : ""}.`;
        this._file = null; this._preview = null; this._settings = {};
        await this._history({});
      } else this._preview = result;
    } catch (err) { this._error = err.message; }
    this._reading = false;
    this._render();
  }

  _holdingForm(item) {
    const i = item || {};
    const held = item ? String(+(item.units || 0).toFixed(6)) : "";
    const shown = i.price != null ? String(+i.price.toFixed(4)) : "";
    const line = (x = {}) => `<fieldset data-was="${esc([x.date, x.units, x.cost === undefined ? "" : fromCents(x.cost)].join("|"))}" data-estimated="${x.estimated ? 1 : ""}" data-assumed="${x.assumed ? 1 : ""}">
        ${x.estimated ? `<p class="sub warn">Recorded automatically. Correct the units from your broker.</p>` : ""}
        ${x.assumed ? `<p class="sub warn">Cost or date was assumed. Correct them if you know them.</p>` : ""}
        ${this._field("Date bought", "date", x.date, `type="date" required`)}
        ${this._field("Units", "units", x.units, `type="number" step="any" min="0" inputmode="decimal" required`)}
        ${this._moneyField(`Total paid in ${this._code()}, with fees`, "cost", x.cost, `min="0" required`)}
        <button type="button" class="remove">Remove this purchase</button></fieldset>`;
    const fields = this._field("Name", "name", i.name, `maxlength="80" required`)
      + this._field("Ticker or ISIN (e.g. AAPL, VOD.L, VWCE.DE, or an ISIN)", "symbol", i.symbol, `maxlength="20" autocapitalize="characters"`)
      + `<label>Type<select name="kind">${(this._data.region.preset === "IE" ? [["etf", "ETF (exit tax, 8-year rule)"], ["share", "Shares (capital gains tax)"], ["other", "Other (no tax estimate)"]] : [["etf", "ETF"], ["share", "Shares"], ["other", "Other (never taxed in estimate)"]]).map(([v, l]) => `<option value="${v}" ${v === (i.kind || "etf") ? "selected" : ""}>${l}</option>`).join("")}</select></label>`
      + this._field("Shares I hold now", "shares", held, `type="number" step="any" min="0" inputmode="decimal"`)
      + this._field(`Current price per share in ${this._code()} (optional with a ticker)`, "price", shown, `type="number" step="any" min="0" inputmode="decimal"`)
      + `<label><input type="checkbox" name="pin" ${i.manual_price != null ? "checked" : ""}>Always use my price (no automatic updates)</label>`
      + this._moneyField("If shares were added: total paid (optional)", "paid", null, `min="0"`)
      + this._field("If shares were added: date bought (optional)", "bought", "", `type="date"`)
      + this._moneyField("Invest this much every month (optional)", "monthly", i.recurring?.amount, `min="0"`)
      + this._field("Day of month it is invested", "monthly_day", i.recurring?.day, `type="number" min="1" max="31"`)
      + `<details><summary>Purchase history (${(i.lots || []).length})</summary><div class="lines">${(i.lots || []).map(line).join("")}</div>
         <button type="button" class="more">Add a purchase</button></details>`;
    this._dialog(`${item ? "Edit" : "Add"} investment`, fields, async (f) => {
      const value = (name) => f.namedItem(name).value;
      const next = { name: value("name"), symbol: value("symbol"), kind: value("kind") };
      if (item) next.id = item.id;
      const pin = f.namedItem("pin").checked;
      const price = value("price") === "" ? null : Number(value("price"));
      // Only send what was typed, so an unchanged price does not replace a newer one.
      if (price !== null && (value("price") !== shown || pin || !next.symbol.trim())) Object.assign(next, { price, pin });
      if (value("shares") !== "" && value("shares") !== held) {
        Object.assign(next, { shares: Number(value("shares")), paid: value("paid") === "" ? null : toCents(value("paid")), bought: value("bought") || null });
      }
      const monthly = toCents(value("monthly") || 0);
      next.recurring = monthly ? { amount: monthly, day: Number(value("monthly_day")) } : null;
      next.lots = [...this.shadowRoot.querySelectorAll("dialog fieldset")].map((set) => {
        const now = ["date", "units", "cost"].map((n) => set.querySelector(`[name=${n}]`).value);
        const same = now.join("|") === set.dataset.was;
        return { date: now[0], units: Number(now[1]), cost: toCents(now[2]), estimated: same && set.dataset.estimated === "1", assumed: same && set.dataset.assumed === "1" };
      });
      await this._change("save", { kind: "holding", item: next });
    }, item ? () => this._change("delete", { kind: "holding", id: item.id }) : null);
    this._lines(line);
  }

  _lines(line) {
    const dlg = this.shadowRoot.querySelector("dialog");
    const lines = dlg.querySelector(".lines");
    dlg.addEventListener("click", (ev) => {
      if (ev.target.classList.contains("more")) lines.insertAdjacentHTML("beforeend", line());
      if (ev.target.classList.contains("remove") && (lines.children.length > 1 || dlg.querySelector("[name=shares]"))) ev.target.closest("fieldset").remove();
    });
  }

  _dialog(title, fields, onSave, onDelete) {
    const dlg = document.createElement("dialog");
    dlg.innerHTML = `<form><h2>${esc(title)}</h2><p class="error" hidden></p>${fields}
      <div class="actions">${onDelete ? `<button type="button" class="danger">Delete</button>` : ""}<button type="button" class="cancel">Cancel</button><button type="submit" class="primary">Save</button></div></form>`;
    this.shadowRoot.querySelector(".wrap").append(dlg);
    const close = () => { dlg.remove(); this._render(); };
    const run = async (fn) => {
      try { await fn(); close(); }
      catch (err) { const p = dlg.querySelector(".error"); p.textContent = err.message; p.hidden = false; }
    };
    dlg.querySelector("form").addEventListener("submit", (ev) => { ev.preventDefault(); run(() => onSave(ev.target.elements)); });
    dlg.querySelector(".cancel").addEventListener("click", close);
    dlg.addEventListener("cancel", (ev) => { ev.preventDefault(); close(); });
    const del = dlg.querySelector(".actions .danger");
    if (del) del.addEventListener("click", () => {
      if (!del.dataset.sure) { del.dataset.sure = "1"; del.textContent = "Tap again to delete"; return; }
      run(onDelete);
    });
    const linked = dlg.querySelector("[name=linked]");
    if (linked) linked.addEventListener("change", () => { dlg.querySelector(".linked").hidden = !linked.checked; });
    dlg.showModal();
  }

  _field(label, name, value, attrs = "") {
    return `<label>${label}<input name="${name}" value="${esc(value)}" ${attrs}></label>`;
  }

  _moneyField(label, name, cents, attrs = "required") {
    return this._field(label, name, cents === undefined || cents === null ? "" : fromCents(cents), `type="number" step="0.01" inputmode="decimal" ${attrs}`);
  }

  _form(kind, item) {
    const i = item || {};
    const day = (label) => this._field(label, "day", i.day, `type="number" min="1" max="31" required`);
    let fields = this._field("Name", "name", i.name, `maxlength="80" required`);
    if (kind === "allowance") {
      const known = item && item.id;
      return this._dialog(`${known ? "Edit" : "Add"} everyday estimate`, fields + this._moneyField("Rough amount a month", "amount", i.amount, `min="0" required`),
        async (f) => {
          await this._change("save", { kind, item: { ...(known ? { id: item.id } : {}), name: f.namedItem("name").value, amount: toCents(f.namedItem("amount").value) } });
          if (this._tab === "import") await this._history({});
        },
        known ? () => this._change("delete", { kind, id: item.id }) : null);
    }
    if (kind === "bill" || kind === "income") {
      const month = this._data.month;
      fields += this._moneyField("Usual amount", "amount", i.amount, `min="0" required`)
        + day(kind === "bill" ? "Day of month it is paid" : "Day of month it arrives")
        + `<label>How often<select name="every">${Object.entries(FREQ).map(([v, l]) => `<option value="${v}" ${Number(v) === (i.every || 1) ? "selected" : ""}>${l}</option>`).join("")}</select></label>`
        + this._field("A month it falls due (only matters if not monthly)", "anchor", i.anchor || month, `type="month" required`)
        + (kind === "bill" ? this._pocketSelect(i.pocket) : "")
        + (kind === "bill" ? `<label class="toggle"><span>Retrieve from Energy dashboard (electricity)</span><input type="checkbox" role="switch" name="linked" ${i.source === "energy" ? "checked" : ""}></label>
          <div class="linked" ${i.source === "energy" ? "" : "hidden"}>${i.estimate ? `<p class="sub good">${esc(i.estimate)}: ${this._money(i.month_amount)}</p>` : ""}`
          + this._moneyField("If estimated: standing charges and levies per bill", "extra", i.extra || null, `min="0"`)
          + `<label><input type="checkbox" name="export" ${i.export === false ? "" : "checked"}>If estimated: take off export credit</label>
             <p class="sub">The usual amount above is only used when no estimate is available.</p></div>` : "")
        + (item && item.due_this_month ? this._moneyField("Different amount this month only (optional)", "month_amount", item.amount_changed ? item.month_amount : null, `min="0"`) : "");
    } else if (kind === "loan") {
      const row = item && (item.rows.find((r) => r.period === this._data.month) || item.rows[0]);
      const taken = row ? row.paid : null;
      fields += this._moneyField("Amount still owed today", "balance", i.balance, `min="0" required`)
        + this._moneyField("Monthly payment", "payment", i.payment, `min="0" required`)
        + this._field("Interest rate (% per year)", "rate", i.rate, `type="number" step="0.001" min="0" max="100" inputmode="decimal" required`)
        + day("Day of month it is paid")
        + this._pocketSelect(i.pocket)
        + `<label>This month's payment<select name="taken">
            ${[["", "Follow the date"], ["yes", "Already included in the amount above"], ["no", "Not yet taken"]].map(([v, l]) => `<option value="${v}" ${v === (taken === null ? "" : taken ? "yes" : "no") ? "selected" : ""}>${l}</option>`).join("")}
          </select></label>`;
    } else {
      fields += this._moneyField("Saved so far", "balance", i.balance, `min="0" required`)
        + this._moneyField("Goal amount (leave empty for general savings)", "target", i.target || null, `min="0"`)
        + this._field("Goal date (optional)", "target_date", i.target_date, `type="date"`)
        + this._moneyField("Planned amount each month (optional)", "monthly", i.monthly || null, `min="0"`)
        + this._interestFields(i);
    }
    const saved = item && item.id;
    const noun = { bill: "bill", income: "income", loan: "loan", savings: "savings" }[kind];
    this._dialog(`${saved ? "Edit" : "Add"} ${noun}`, fields, async (f) => {
      const next = { name: f.name.value };
      if (saved) next.id = item.id;
      if (kind === "bill" || kind === "income") {
        Object.assign(next, { amount: toCents(f.amount.value), day: Number(f.day.value), every: Number(f.every.value), anchor: f.anchor.value });
        if (kind === "bill") next.pocket = f.pocket ? f.pocket.value || null : (item && item.pocket) || null;
        if (kind === "bill" && f.linked.checked) Object.assign(next, { source: "energy", extra: toCents(f.extra.value || 0), export: f.export.checked });
      } else if (kind === "loan") {
        Object.assign(next, { balance: toCents(f.balance.value), payment: toCents(f.payment.value), rate: Number(f.rate.value), day: Number(f.day.value), taken: f.taken.value ? f.taken.value === "yes" : null });
        next.pocket = f.pocket ? f.pocket.value || null : (item && item.pocket) || null;
      } else {
        Object.assign(next, { save_day: Number(f.save_day.value || 0), rate: Number(f.rate.value || 0), dirt: f.dirt.checked, balance: toCents(f.balance.value), target: toCents(f.target.value || 0), target_date: f.target_date.value, monthly: toCents(f.monthly.value || 0) });
      }
      await this._change("save", { kind, item: next });
      if (f.month_amount) await this._change("set_month_amount", { kind, id: item.id, period: item.period, amount: f.month_amount.value === "" ? null : toCents(f.month_amount.value) });
      if (this._tab === "import") await this._history({});
    }, saved ? () => this._change("delete", { kind, id: item.id }) : null);
  }

  _paidSelect(name, value) {
    return `<select name="${name}">${[["", "Follow the date"], ["yes", "Paid"], ["no", "Not paid"]].map(([v, l]) => `<option value="${v}" ${v === value ? "selected" : ""}>${l}</option>`).join("")}</select>`;
  }

  _planForm(type, item) {
    const i = item || {};
    const pcp = type === "pcp";
    const choice = (r) => (r && r.manual ? (r.paid ? "yes" : "no") : "");
    const parse = (v) => (v ? v === "yes" : null);
    const line = (x = {}) => `<fieldset data-id="${x.id || ""}">
        ${this._field(pcp ? "Balloon due date" : "Date", "date", x.date, `type="date" required`)}
        ${this._moneyField(pcp ? "Balloon amount" : "Amount", "amount", x.amount, `min="0" required`)}
        <label>Status${this._paidSelect("paid", choice(x.id ? x : null))}</label>
        ${pcp ? "" : `<button type="button" class="remove">Remove this payment</button>`}</fieldset>`;
    let fields = this._field("Name", "name", i.name, `maxlength="80" required`);
    if (pcp) {
      fields += this._moneyField("Monthly payment", "monthly", i.monthly, `min="0" required`)
        + this._field("Day of month it is paid", "day", i.day, `type="number" min="1" max="31" required`)
        + this._field("Month of the last monthly payment", "last_month", i.last_month, `type="month" required`)
        + `<label>This month's payment${this._paidSelect("taken", choice((i.monthly_rows || []).find((r) => r.period === this._data.month) || (i.monthly_rows || [])[0]))}</label>`
        + this._pocketSelect(i.pocket);
    }
    fields += `<div class="lines">${(i.payments || [{}]).map(line).join("")}</div>`
      + (pcp ? "" : `<button type="button" class="more">Add another payment</button>`)
      + this._moneyField(pcp ? "Saved towards the balloon so far" : "Saved towards these payments so far", "saved", i.saved || 0, `min="0" required`)
      + this._interestFields(i);
    const noun = pcp ? "car PCP" : "payment plan";
    this._dialog(`${item ? "Edit" : "Add"} ${noun}`, fields, async (f) => {
      const next = { type, name: f.namedItem("name").value, saved: toCents(f.namedItem("saved").value), rate: Number(f.namedItem("rate").value || 0), dirt: f.namedItem("dirt").checked, save_day: Number(f.namedItem("save_day").value || 0) };
      if (item) next.id = item.id;
      if (pcp) next.pocket = f.namedItem("pocket") ? f.namedItem("pocket").value || null : (item && item.pocket) || null;
      if (pcp) Object.assign(next, { monthly: toCents(f.namedItem("monthly").value), day: Number(f.namedItem("day").value), last_month: f.namedItem("last_month").value, taken: parse(f.namedItem("taken").value) });
      next.payments = [...this.shadowRoot.querySelectorAll("dialog fieldset")].map((set) => ({
        id: set.dataset.id || null, date: set.querySelector("[name=date]").value,
        amount: toCents(set.querySelector("[name=amount]").value), paid: parse(set.querySelector("[name=paid]").value),
      }));
      await this._change("save", { kind: "plan", item: next });
    }, item ? () => this._change("delete", { kind: "plan", id: item.id }) : null);
    this._lines(line);
  }

  _asideForm(p) {
    this._dialog(`Put aside for ${p.name}`, this._moneyField("Amount you moved to savings this month", "amount", p.planned, `min="0.01" required`),
      (f) => this._change("plan_aside", { id: p.id, amount: toCents(f.namedItem("amount").value) }));
  }

  _accountForm() {
    this._dialog("Bank balance", this._moneyField("Balance in your account right now", "balance", this._data.account?.balance)
      + `<p class="sub">Enter it as your bank shows it. Anything marked paid at this moment counts as already gone.</p>`,
      (f) => this._change("set_account", { balance: toCents(f.balance.value) }));
  }

  _spotForm(kind, item) {
    const loan = kind === "loan";
    const fields = (loan ? "" : `<label>Type<select name="sign"><option value="1">Add money</option><option value="-1">Withdraw money</option></select></label>`)
      + this._moneyField("Amount", "amount", null, `min="0.01" required`)
      + this._field("Date (can be in the future)", "date", this._data.today, `type="date" required`)
      + `<label><input type="checkbox" name="budget" checked>Counts against this month's money</label>
         <p class="sub">${loan ? "Untick if it does not come from this month's income. Do not add a payment your entered balance already includes." : "Untick if it is moved from other savings or a windfall."}</p>`;
    this._dialog(`${loan ? "Extra payment" : "One-off"}: ${item.name}`, fields, (f) => this._change("add_extra", {
      kind, id: item.id, amount: (loan ? 1 : Number(f.sign.value)) * toCents(f.amount.value), date: f.date.value, budget: f.budget.checked,
    }));
  }

  _whatIf(loan) {
    const dlg = document.createElement("dialog");
    dlg.innerHTML = `<form><h2>What if: ${esc(loan.name)}</h2><p class="sub">${this._money(loan.balance)} owed at ${loan.rate}%. Nothing here is saved.</p>
      ${this._moneyField("Monthly payment", "payment", loan.payment, `min="0"`)}
      ${this._moneyField("One-off payment (optional)", "lump", null, `min="0"`)}
      ${this._field("Date of the one-off", "date", this._data.today, `type="date"`)}
      <div class="result"></div>
      <p class="sub">Assumes interest monthly and that extra payments shorten the term. Ask your lender about early repayment charges, especially on a fixed rate.</p>
      <div class="actions"><button type="button" class="cancel">Close</button></div></form>`;
    this.shadowRoot.querySelector(".wrap").append(dlg);
    const close = () => { dlg.remove(); this._render(); };
    dlg.querySelector(".cancel").addEventListener("click", close);
    dlg.addEventListener("cancel", (ev) => { ev.preventDefault(); close(); });
    const form = dlg.querySelector("form"), out = dlg.querySelector(".result");
    let timer, latest = 0;
    const run = async () => {
      const mine = ++latest, f = form.elements;
      try {
        const r = await this._hass.callWS({ type: "home_budget/simulate", args: {
          id: loan.id, payment: f.payment.value === "" ? null : toCents(f.payment.value), lump: toCents(f.lump.value || 0), date: f.date.value || null } });
        if (mine === latest) out.innerHTML = this._whatIfResult(r);
      } catch (err) { if (mine === latest) out.innerHTML = `<p class="error">${esc(err.message)}</p>`; }
    };
    form.addEventListener("submit", (ev) => { ev.preventDefault(); run(); });
    form.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 350); });
    dlg.showModal();
    run();
  }

  _whatIfResult(r) {
    const month = (m) => (m ? this._date(m, { month: "short", year: "numeric" }) : "–");
    const money = (c) => (c === null ? "–" : this._money(c));
    const row = (label, a, b) => `<tr><td>${label}</td><td class="amt">${a}</td><td class="amt">${b}</td></tr>`;
    const never = (x) => (x.months === null ? "never" : `${x.months}`);
    let headline = "";
    if (r.new.months === null) headline = `<p class="warn">That payment does not cover the interest.</p>`;
    else if (r.base.months === null) headline = `<p class="good">This would pay the loan off by ${esc(month(r.new.payoff_month))}.</p>`;
    else if (r.months_saved || r.interest_saved) headline = `<p class="${r.interest_saved >= 0 ? "good" : "warn"}"><b>${r.months_saved >= 0 ? `${r.months_saved} months sooner` : `${-r.months_saved} months longer`}</b> · ${r.interest_saved >= 0 ? `${money(r.interest_saved)} less interest` : `${money(-r.interest_saved)} more interest`}</p>`;
    else headline = `<p class="sub">Change the payment or add a one-off to compare.</p>`;
    return `${headline}<table class="compare"><tr><th></th><th>Now</th><th>What if</th></tr>
      ${row("Paid off", esc(month(r.base.payoff_month)), esc(month(r.new.payoff_month)))}
      ${row("Payments left", never(r.base), never(r.new))}
      ${row("Interest to come", money(r.base.interest), money(r.new.interest))}
      ${row("Owed today", money(r.balance), money(r.balance_after_one_off))}
      ${r.years.map((y) => row(`Owed in ${y.years} year${y.years > 1 ? "s" : ""}`, money(y.base), money(y.new))).join("")}</table>`;
  }
}

if (!customElements.get("home-budget-card")) {
  customElements.define("home-budget-card", HomeBudgetCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "home-budget-card", name: "Home Budget", description: "Bills, loans and savings" });
}
