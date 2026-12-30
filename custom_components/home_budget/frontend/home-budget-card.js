const TABS = [["overview", "Overview"], ["bills", "Bills"], ["accounts", "Accounts"], ["loans", "Loans"], ["savings", "Savings"], ["invest", "Invest"], ["income", "Income"], ["plan", "Plan"], ["review", "Review"], ["import", "Import"], ["budgets", "Budgets"]];
const BOTTOM = [["overview", "Home", "M3 11l9-8 9 8M5 10v10h14V10"], ["bills", "Bills", "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"], ["accounts", "Accounts", "M3 7a2 2 0 0 1 2-2h14v4M3 7v11a2 2 0 0 0 2 2h16V9H5a2 2 0 0 1-2-2ZM16 14h2"], ["plan", "Plan", "M4 20V10M10 20V4M16 20v-7M22 20H2"], ["more", "More", "M5 12h.01M12 12h.01M19 12h.01"]];
const ICON = { overview: "M3 11l9-8 9 8M5 10v10h14V10", bills: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01", accounts: "M3 7a2 2 0 0 1 2-2h14v4M3 7v11a2 2 0 0 0 2 2h16V9H5a2 2 0 0 1-2-2ZM16 14h2", loans: "M12 2v20M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6", savings: "M19 5c-1.5 0-2.8 1.4-3 2-3.5-1.5-11-.3-11 5 0 1.8 0 3 2 4.5V20h4v-2h3v2h4v-5.5c1-.5 1.8-1.5 2-2.5h2v-4h-2.5c-.2-.7-.5-1.2-1.5-1.5ZM2 9v1c0 1.1.9 2 2 2h1", invest: "M23 6l-9.5 9.5-5-5L1 18M17 6h6v6", income: "M12 19V5M5 12l7-7 7 7", plan: "M4 20V10M10 20V4M16 20v-7M22 20H2", review: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z", import: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12", budgets: "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM23 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8", more: "M5 12h.01M12 12h.01M19 12h.01" };
const KIND = { etf: "ETF", share: "Shares", other: "Other" };
const FREQ = { 1: "Monthly", 2: "Every 2 months", 3: "Every 3 months", 6: "Every 6 months", 12: "Yearly" };
const SPLIT_COLORS = ["var(--hb-s0)", "var(--hb-s1)", "var(--hb-s2)", "var(--hb-s3)"];

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const toCents = (v) => Math.round(Number(String(v).replace(",", ".")) * 100);
const fromCents = (c) => (c / 100).toFixed(2);
const icon = (path, size = 20, width = 1.9) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;

const STYLE = `
:host{display:block}
.shell{container-type:inline-size}
.shell{--hb-accent:#0E7C66;--hb-on-accent:#fff;--hb-bg:var(--primary-background-color,#F2F4F7);--hb-card:var(--card-background-color,#fff);--hb-text:var(--primary-text-color,#0F1B2D);--hb-muted:var(--secondary-text-color,#566274);--hb-line:var(--divider-color,#E3E7ED);--hb-soft:rgba(127,127,127,.12);--hb-hero:#0F1B2D;--hb-good:#0B6B57;--hb-good-bg:#E2F4EE;--hb-warn:#8A4B0B;--hb-warn-bg:#FCEBD3;--hb-bad:#B3261E;--hb-s0:#1B2B4B;--hb-s1:#D9822B;--hb-s2:#3FB8A5;--hb-s3:#A9C7F0}
.shell.dark{--hb-accent:#3FB8A5;--hb-on-accent:#06251F;--hb-hero:#1B2A44;--hb-good:#7FE3C6;--hb-good-bg:#14463B;--hb-warn:#F2C078;--hb-warn-bg:#4A3213;--hb-bad:#F2A59E;--hb-s0:#7FA6E8}
ha-card{display:block;background:var(--hb-bg);color:var(--hb-text);overflow:hidden;box-shadow:none}
.app{display:flex;flex-direction:column;min-height:560px}
.side{display:none}
.col{flex:1;min-width:0;padding:16px 16px 24px;display:flex;flex-direction:column;gap:16px}
.wrap{display:flex;flex-direction:column;gap:14px;max-width:1180px;width:100%}
.tabbar{position:sticky;bottom:0;z-index:2;display:flex;justify-content:space-around;background:var(--hb-card);border-top:1px solid var(--hb-line);padding:6px 4px 10px}
.tabbar button{flex:1;min-height:52px;border:0;background:transparent;color:var(--hb-muted);display:flex;flex-direction:column;align-items:center;gap:3px;font-size:12px;font-weight:600;border-radius:12px;padding:4px 0}
.tabbar button.on{color:var(--hb-accent);background:transparent;border:0}
@container (min-width:900px){
  .app{flex-direction:row}
  .side{display:flex;flex-direction:column;gap:4px;flex:0 0 228px;box-sizing:border-box;background:var(--hb-card);border-right:1px solid var(--hb-line);padding:22px 12px}
  .tabbar{display:none}
  .col{padding:26px 34px 36px}
}
.brand{display:flex;align-items:center;gap:10px;padding:0 10px 16px;font-size:17px;font-weight:700}
.brand i{width:34px;height:34px;border-radius:10px;background:var(--hb-accent);color:var(--hb-on-accent);display:flex;align-items:center;justify-content:center}
.side button.nav{display:flex;align-items:center;gap:12px;width:100%;min-height:42px;border:0;border-radius:12px;background:transparent;color:var(--hb-muted);font-size:15px;font-weight:600;padding:0 12px;text-align:left}
.side button.nav.on{background:var(--hb-good-bg);color:var(--hb-good)}
.side .grow{flex:1}
.side .who{border-top:1px solid var(--hb-line);padding:12px 10px 0;font-size:12px;color:var(--hb-muted)}
.top{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;flex-wrap:wrap}
.top h1{margin:0;font-size:26px;font-weight:700;letter-spacing:-.4px}
.top .date{font-size:13px;color:var(--hb-muted)}
.seg{display:flex;background:var(--hb-soft);border-radius:14px;padding:4px;gap:2px;overflow-x:auto;max-width:100%}
.seg button{flex:none;border:0;border-radius:11px;background:transparent;color:var(--hb-muted);font-weight:600;font-size:14px;min-height:38px;padding:0 13px;display:flex;align-items:center;gap:6px}
.seg button.on{background:var(--hb-card);color:var(--hb-text);box-shadow:0 1px 3px rgba(15,27,45,.15)}
.month{display:flex;align-items:center;gap:8px}
.month h2{margin:0;font-size:15px;font-weight:600;min-width:130px;text-align:center}
.month button{width:40px;height:40px;padding:0}
.month .pick{width:auto;min-width:160px;display:flex;align-items:center;justify-content:center;gap:8px;padding:0 14px;border-radius:20px;color:var(--hb-text)}
.month .pick .mtitle{min-width:0}
p.note{margin:0 0 4px;padding:10px 14px;border-radius:14px;background:var(--hb-soft);color:var(--hb-muted);font-size:13px;line-height:1.45}
.yearbar{display:flex;align-items:center;justify-content:space-between;margin:4px 0 12px}
.yearbar button{width:40px;height:40px;padding:0}
.mgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:14px}
.mgrid button{min-height:46px;border-radius:12px}
.mgrid button.now{outline:2px solid var(--hb-accent);outline-offset:-2px}
.mgrid button.on{background:var(--hb-accent);color:var(--hb-on-accent)}
.mgrid button:disabled{opacity:.3}
.span{display:grid;gap:10px;padding:12px;border-radius:14px;background:var(--hb-soft)}
h2{margin:0;font-size:17px;font-weight:700}
h3{margin:18px 4px 6px;font-size:13px;color:var(--hb-muted);font-weight:700;text-transform:uppercase;letter-spacing:.5px}
button{font:inherit;cursor:pointer;border:1px solid var(--hb-line);background:var(--hb-card);color:inherit;border-radius:22px;padding:0 16px;min-height:44px;white-space:nowrap}
button:disabled{opacity:.35;cursor:default}
button.on,button.primary{background:var(--hb-accent);border-color:var(--hb-accent);color:var(--hb-on-accent);font-weight:600}
button.danger{color:var(--hb-bad)}
button:focus-visible,summary:focus-visible,.main:focus-visible{outline:2px solid var(--hb-accent);outline-offset:2px}
.hero{background:var(--hb-hero);color:#fff;border-radius:24px;padding:22px 24px;display:flex;flex-direction:column;gap:14px}
.hero .label{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px;color:#B4BFD0}
.hero .big{font-size:44px;font-weight:700;letter-spacing:-1.2px;line-height:1;font-variant-numeric:tabular-nums}
.hero .big.neg{color:#F2A59E}
.hero .pill{font-size:12px;font-weight:600;padding:5px 10px;border-radius:20px;background:#14463B;color:#7FE3C6}
.hero .pill.warn{background:#4A3213;color:#F2C078}
.hero .split{display:flex;height:10px;border-radius:5px;overflow:hidden;background:#24324A;gap:2px}
.hero .split i{display:block}
.hero .legend{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:13px;color:#B4BFD0;font-variant-numeric:tabular-nums}
.hero button{background:rgba(255,255,255,.12);border-color:transparent;color:#fff;align-self:flex-start;min-height:40px}
.quick{display:flex;justify-content:flex-start;gap:24px;padding:2px 4px}
@container (max-width:899px){.quick{justify-content:space-between;gap:8px}}
.quick button{display:flex;flex-direction:column;align-items:center;gap:8px;border:0;background:transparent;min-height:0;padding:0;width:68px;font-size:12px;font-weight:600;color:var(--hb-text);white-space:normal}
.quick button i{width:52px;height:52px;border-radius:26px;background:var(--hb-card);color:var(--hb-accent);display:flex;align-items:center;justify-content:center;box-shadow:0 1px 2px rgba(15,27,45,.1)}
.grid2{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;align-items:start}
@container (min-width:760px){.grid2{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}}
.card{background:var(--hb-card);border-radius:22px;padding:18px 20px;display:flex;flex-direction:column;gap:10px}
.head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.head a,.head button.link{color:var(--hb-accent);font-size:13px;font-weight:600;text-decoration:none}
.group{background:var(--hb-card);border-radius:22px;padding:2px 16px;display:flex;flex-direction:column}
.group .row:last-child{border-bottom:0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.tile{background:var(--hb-card);border-radius:20px;padding:14px 16px}
.tile span,.sub{display:block;color:var(--hb-muted);font-size:13px}
.tile b{display:block;font-size:22px;font-weight:700;margin:2px 0;letter-spacing:-.3px;font-variant-numeric:tabular-nums}
.neg{color:var(--hb-bad)}
.warn{color:var(--hb-warn)}
.good{color:var(--hb-good)}
.bar{height:8px;border-radius:4px;background:var(--hb-soft);overflow:hidden;margin:8px 0}
.bar i{display:block;height:100%;background:var(--hb-accent);border-radius:4px}
.row{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid var(--hb-line)}
.row .main{flex:1;min-width:0;cursor:pointer;border-radius:8px}
.row .main div{overflow:hidden;text-overflow:ellipsis;font-weight:600;font-size:15px}
.row .main .sub{font-weight:400}
.dt{width:44px;height:48px;border-radius:12px;background:var(--hb-soft);display:flex;flex-direction:column;align-items:center;justify-content:center;flex:none}
.dt b{font-size:16px;line-height:1.1}.dt span{font-size:11px;font-weight:700;color:var(--hb-muted);text-transform:uppercase}
.amt{font-weight:600;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.amt .sub{font-weight:400}
.chip{min-width:84px;min-height:34px;padding:0 12px;font-size:13px;font-weight:600;border-radius:17px}
.chip.paid{background:var(--hb-good-bg);border-color:transparent;color:var(--hb-good)}
.chip.due{background:var(--hb-warn-bg);border-color:transparent;color:var(--hb-warn)}
.add{margin-top:12px}
.row.head{font-weight:600;margin-top:6px}
.review{white-space:pre-wrap;line-height:1.5;background:var(--hb-card);border-radius:18px;padding:14px}
.fold .review{background:transparent;padding:0}
.error{color:var(--hb-bad);margin:0 0 8px}
.ro{background:var(--hb-warn-bg);color:var(--hb-warn);border-radius:14px;padding:10px 14px;font-size:14px}
dialog{border:0;border-radius:24px;padding:22px;width:min(400px,calc(100vw - 48px));background:var(--hb-card);color:var(--hb-text);max-height:88vh;overflow-y:auto;box-shadow:0 18px 60px rgba(0,0,0,.35)}
dialog::backdrop{background:rgba(0,0,0,.5)}
fieldset{border:1px solid var(--hb-line);border-radius:14px;margin:10px 0;padding:0 12px 10px}
label.toggle{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:14px}
input[type=checkbox][role=switch]{appearance:none;flex:none;width:46px;height:28px;margin:0;padding:0;border:0;border-radius:14px;background:var(--hb-line);position:relative;cursor:pointer}
input[type=checkbox][role=switch]::after{content:"";position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.4);transition:left .15s}
input[type=checkbox][role=switch]:checked{background:var(--hb-accent)}
input[type=checkbox][role=switch]:checked::after{left:21px}
@media (prefers-reduced-motion:reduce){input[type=checkbox][role=switch]::after{transition:none}}
[hidden]{display:none}
table{width:100%;border-collapse:collapse;font-size:14px}
td{padding:8px 4px;border-bottom:1px solid var(--hb-line);vertical-align:top;overflow-wrap:anywhere}
td.mark{width:16px;padding-left:0}
td.amt{width:1%;padding-right:0;padding-left:14px;overflow-wrap:normal;font-weight:500;white-space:nowrap}
table.summary td{padding:6px 4px 6px 0}
table.summary tr.total td{font-weight:700;font-size:16px;border-bottom-width:2px}
.alert{background:var(--hb-warn-bg);color:var(--hb-warn);border-radius:14px;padding:10px 14px;margin:8px 0;font-size:14px}
.fold{background:var(--hb-card);border-radius:20px;padding:0 16px;margin:8px 0}
.fold summary{display:flex;align-items:center;gap:8px;padding:14px 0;list-style:none;cursor:pointer}
.fold summary::-webkit-details-marker{display:none}
.fold summary::before{content:"▸";color:var(--hb-muted)}
.fold[open] summary::before{content:"▾"}
.fold .title{flex:1;font-weight:600}
.fold .right{display:flex;align-items:center;gap:10px;white-space:nowrap}
.fold table{margin-bottom:8px}
.fold ul{margin:0 0 12px;padding-left:18px;line-height:1.5;font-size:14px}
.fold .review{border:0;padding:0}
.fold .add{margin:12px 0 12px}
.under{display:flex;flex-wrap:wrap;gap:6px;padding:6px 0 12px;border-bottom:1px solid var(--hb-line)}
.under .extra{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%}
button.link{border:0;background:transparent;padding:2px 8px;min-height:32px;font-size:13px;color:var(--hb-muted)}
table.compare th{font-size:12px;font-weight:500;color:var(--hb-muted);text-align:right;padding:4px 0 4px 8px}
table.compare td.amt{padding-left:8px;width:auto;text-align:right;white-space:nowrap}
.wrap-text{overflow-wrap:anywhere}
.row .under{border:0;padding-bottom:0}
input[type=file]{padding:8px 0;border:0}
details{margin:10px 0}
summary{cursor:pointer;padding:6px 0}
label{display:block;margin:10px 0;font-size:13px;color:var(--hb-muted)}
input,select{box-sizing:border-box;width:100%;margin-top:4px;padding:10px 12px;font:inherit;font-size:16px;border-radius:12px;border:1px solid var(--hb-line);background:transparent;color:var(--hb-text);min-height:44px}
select option{background:var(--hb-card)}
input[type=checkbox]{width:auto;min-height:0;margin:0 8px 0 0;vertical-align:middle}
.actions{display:flex;gap:8px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap}
.actions .danger{margin-right:auto}
.carousel{display:flex;gap:12px;overflow-x:auto;padding-bottom:4px}
.carousel .card{flex:0 0 240px}
.acct b{font-size:24px;font-weight:700;letter-spacing:-.5px;font-variant-numeric:tabular-nums}
.badge{align-self:flex-start;font-size:12px;font-weight:600;border-radius:12px;padding:4px 9px;background:var(--hb-good-bg);color:var(--hb-good)}
.badge.warn{background:var(--hb-warn-bg);color:var(--hb-warn)}
.donut{display:flex;align-items:center;gap:20px;flex-wrap:wrap}
.donut .ring{position:relative;width:132px;height:132px;flex:none}
.donut .ring div{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.donut .ring b{font-size:18px}
.donut ul{list-style:none;margin:0;padding:0;flex:1;min-width:140px;display:flex;flex-direction:column;gap:10px;font-size:13px}
.donut li{display:flex;align-items:center;gap:8px}
.donut li i{width:10px;height:10px;border-radius:3px;flex:none}
.donut li span{flex:1}
.wrap>.head,.stack>.head{padding:0 4px}
.stack{display:flex;flex-direction:column;gap:14px;min-width:0}
.chart{width:100%;height:auto;display:block}
.chart text{font-size:11px;fill:var(--hb-muted)}
.more-list{display:grid;gap:8px}
.more-list button{display:flex;align-items:center;gap:12px;min-height:52px;border-radius:16px;text-align:left}
input[type=range]{padding:0;min-height:44px;accent-color:var(--hb-accent)}
.big-num{font-size:34px;font-weight:700;letter-spacing:-.8px;font-variant-numeric:tabular-nums}
`;

class HomeBudgetCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._data = null;
    this._payload = null;
    this._error = "";
    this._open = {};
    this._budget = null;
    try { this._budget = localStorage.getItem("home_budget_current"); } catch (err) { /* private mode */ }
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

  _combined() { return this._budget === "__combined"; }

  // Months after this one are planned from today's bills, loans and income.
  _future() { return !!(this._data && this._month && this._month > this._data.month); }

  _shift(month, by) {
    const [y, m] = month.split("-").map(Number), i = y * 12 + m - 1 + by;
    return `${String(Math.floor(i / 12)).padStart(4, "0")}-${String((i % 12) + 1).padStart(2, "0")}`;
  }

  _fcKey() { return `${this._current()}:${this._month}`; }

  // What the page is showing: the planned month when one is chosen, otherwise today's figures.
  _shown() {
    const f = this._future() && this._fc?.[this._fcKey()];
    return f && !f.error ? f : this._data;
  }

  async _loadForecast() {
    const key = this._fcKey();
    this._fc = this._fc || {};
    this._fcBusy = this._fcBusy || {};
    if (this._fc[key] || this._fcBusy[key]) return;
    this._fcBusy[key] = true;
    try { this._fc[key] = (await this._call("forecast", { month: this._month })).view; }
    catch (err) { this._fc[key] = { error: err.message }; }
    delete this._fcBusy[key];
    if (!this.shadowRoot.querySelector("dialog")) this._render();
  }

  // The budget a request is about. In the combined view nothing is changed, so any budget will do.
  _current() { return this._combined() ? this._payload?.budget?.id : this._budget; }

  _call(type, extra = {}) {
    const budget = this._current();
    return this._hass.callWS({ type: `home_budget/${type}`, ...(budget ? { budget } : {}), ...extra });
  }

  _readonly() { return this._payload?.budget?.level === "view"; }

  _apply(payload) {
    this._payload = payload;
    this._data = payload.view;
    if (!this._combined()) {
      this._budget = payload.budget.id;
      try { localStorage.setItem("home_budget_current", this._budget); } catch (err) { /* private mode */ }
    }
  }

  async _load() {
    if (this.shadowRoot.querySelector("dialog") || (this._tab === "import" && this._preview)) return;
    try {
      try { this._apply(await this._call("get")); }
      catch (err) {
        if (err.code !== "unauthorized" || !this._budget) throw err;
        this._budget = null;  // that budget is gone or no longer shared: fall back to the first one
        this._apply(await this._call("get"));
      }
      if (this._combined()) this._combinedData = await this._hass.callWS({ type: "home_budget/combined" });
      this._error = "";
    } catch (err) {
      if (err.code === "unauthorized") this._data = null;
      this._error = err.message || "Could not load the budget";
    }
    if (!this.shadowRoot.querySelector("dialog")) this._render();
  }

  async _change(action, args) {
    this._fc = {};
    this._apply(await this._call("change", { action, args }));
    this._error = "";
  }

  async _manage(action, args) {
    this._fc = {};
    this._apply(await this._call("manage", { action, args }));
    this._error = "";
  }

  async _quick(action, args) {
    try { await this._change(action, args); } catch (err) { this._error = err.message; }
    this._render();
  }

  async _quick2(fn) {
    try { await fn(); } catch (err) { this._error = err.message; }
    this._render();
  }

  _money(cents) {
    return new Intl.NumberFormat(this._hass.locale?.language || navigator.language, { style: "currency", currency: this._data?.region?.currency || this._hass.config?.currency || "EUR" }).format(cents / 100);
  }

  _date(iso, opts = { day: "numeric", month: "short" }) {
    return new Date(`${iso.length === 7 ? `${iso}-01` : iso}T12:00:00`).toLocaleDateString(this._hass.locale?.language || navigator.language, opts);
  }

  _dark() {
    const color = getComputedStyle(this).getPropertyValue("--card-background-color").trim();
    const m = color.match(/^#([0-9a-f]{6})$/i) || color.match(/^#([0-9a-f]{3})$/i);
    if (m) {
      const h = m[1].length === 3 ? [...m[1]].map((c) => c + c).join("") : m[1];
      const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
      return 0.299 * r + 0.587 * g + 0.114 * b < 110;
    }
    const rgb = color.match(/\d+/g);
    return rgb ? 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] < 110 : !!this._hass?.themes?.darkMode;
  }

  _title() {
    if (this._combined()) return "All budgets";
    return (TABS.find(([id]) => id === this._tab) || [0, "Overview"])[1];
  }

  _render() {
    const d = this._data, p = this._payload;
    let body, head = "", nav = "", bar = "";
    if (!d) body = `<p class="sub">${esc(this._error || "Loading…")}</p>`;
    else {
      const months = [...Object.keys(d.past).sort(), d.month];
      const farthest = this._shift(d.month, 36);
      if (!this._month || !(months.includes(this._month) || (this._month > d.month && this._month <= farthest))) this._month = d.month;
      const future = this._future();
      const at = months.indexOf(this._month);
      const old = !future && this._month !== d.month;
      const before = future ? this._shift(this._month, -1) : months[at - 1] || "";
      const after = future || this._month === d.month ? (this._shift(this._month, 1) <= farthest ? this._shift(this._month, 1) : "") : months[at + 1] || "";
      const combined = this._combined();
      const pick = (id, label, on, lock = "") => `<button data-budget="${id}" class="${on ? "on" : ""}">${lock}${esc(label)}</button>`;
      const lock = icon("M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4", 14, 2);
      const budgets = p.budgets.length > 1
        ? `<div class="seg" role="group" aria-label="Budget">${p.budgets.map((b) => pick(b.id, b.name, !combined && b.id === p.budget.id, p.access && !p.access[b.id]?.view.length && !p.access[b.id]?.edit.length ? lock : "")).join("")}${pick("__combined", "Combined", combined)}</div>` : "";
      const months_ = combined || this._tab === "budgets" || this._tab === "more" ? "" : `<div class="month"><button data-month="${before}" ${before ? "" : "disabled"} aria-label="Previous month">‹</button>
        <button class="pick" data-do="monthpicker" aria-label="Choose a month">${icon("M3 8h18M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM8 3v4M16 3v4", 16, 2)}<h2 class="mtitle">${esc(this._date(this._month, { month: "long", year: "numeric" }))}</h2></button>
        <button data-month="${after}" ${after ? "" : "disabled"} aria-label="Next month">›</button></div>`;
      head = `<div class="top"><div><span class="date">${esc(this._date(d.today, { weekday: "long", day: "numeric", month: "long" }))}</span><h1>${esc(this._title())}</h1></div>${budgets}${months_}</div>`;
      const ro = this._readonly() && !combined ? `<p class="ro">You can look at this budget but not change it.</p>` : "";
      const content = combined ? this._combinedView() : future && this._tab !== "budgets" && this._tab !== "more" ? this._futurePage() : old && this._tab !== "budgets" ? this._past(d.past[this._month]) : this[`_${this._tab}`](d);
      body = `${ro}${this._error ? `<p class="error">${esc(this._error)}</p>` : ""}${content}`;
      const shown = TABS.filter(([id]) => id !== "budgets" || p.is_owner);
      nav = `<aside class="side"><div class="brand"><i>${icon(ICON.overview, 20, 2)}</i>Home Budget</div>
        ${shown.map(([id, label]) => `<button class="nav ${!combined && this._tab === id ? "on" : ""}" data-tab="${id}">${icon(ICON[id])}${label}</button>`).join("")}
        <div class="grow"></div><div class="who">${esc(p.budget.name)}${p.budget.level === "view" ? " · view only" : ""}</div></aside>`;
      const inMain = BOTTOM.some(([id]) => id === this._tab);
      bar = `<nav class="tabbar" aria-label="Main">${BOTTOM.map(([id, label, path]) => `<button data-tab="${id}" class="${!combined && (this._tab === id || (id === "more" && !inMain)) ? "on" : ""}">${icon(path, 24)}${label}</button>`).join("")}</nav>`;
    }
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><div class="shell ${this._dark() ? "dark" : ""}"><ha-card><div class="app">${nav}<div class="col">${head}<div class="wrap">${body}</div>${bar}</div></div></ha-card></div>`;
    this._group();
    if (this._tab === "import" && d) this._wireImport();
    if (this._tab === "plan" && d && !this._combined()) this._wirePlan();
    const root = this.shadowRoot;
    root.querySelectorAll("[data-fold]").forEach((el) => el.addEventListener("toggle", () => { this._open[el.dataset.fold] = el.open; }));
    root.querySelectorAll("[data-month]").forEach((el) => el.addEventListener("click", () => { if (el.dataset.month) { this._month = el.dataset.month; this._error = ""; this._render(); } }));
    root.querySelectorAll("[data-tab]").forEach((el) => el.addEventListener("click", () => { this._tab = el.dataset.tab; this._budget = this._combined() ? this._payload.budget.id : this._budget; this._error = ""; this._render(); window.scrollTo?.({ top: 0 }); }));
    root.querySelectorAll("[data-budget]").forEach((el) => el.addEventListener("click", () => this._pickBudget(el.dataset.budget)));
    root.querySelectorAll("[data-do]").forEach((el) => el.addEventListener("click", () => this._action(el.dataset)));
  }

  // Rows that follow each other sit together in one rounded card.
  _group() {
    const root = this.shadowRoot;
    root.querySelectorAll(".wrap .row").forEach((row) => {
      const before = row.previousElementSibling;
      if (row.parentElement.closest(".group,.fold,.card,dialog") || (before && before.matches(".row,.under"))) return;
      const group = document.createElement("div");
      group.className = "group";
      row.before(group);
      let node = row;
      while (node && node.matches(".row,.under")) { const next = node.nextElementSibling; group.append(node); node = next; }
    });
  }

  async _pickBudget(id) {
    this._budget = id;
    this._tab = id === "__combined" ? "overview" : this._tab === "budgets" ? "overview" : this._tab;
    this._past_imports = null;
    this._error = "";
    this._month = null;
    this._fc = {};
    try {
      if (id === "__combined") {
        this._apply(await this._hass.callWS({ type: "home_budget/get", budget: this._payload.budget.id }));
        this._combinedData = await this._hass.callWS({ type: "home_budget/combined" });
      } else this._apply(await this._call("get"));
    } catch (err) { this._error = err.message; }
    this._render();
  }

  _tile(label, value, note = "") {
    return `<div class="tile"><span>${label}</span><b class="${value < 0 ? "neg" : ""}">${this._money(value)}</b><span>${note}</span></div>`;
  }

  _monthOnly() {
    return this._future() ? `Different amount in ${this._date(this._month, { month: "long" })} only (optional)` : "Different amount this month only (optional)";
  }

  _spanFields(i) {
    return `<div class="span">${this._field("Starts on (optional)", "starts", i.starts, `type="date"`)}${this._field("Ends on (optional)", "ends", i.ends, `type="date"`)}
      <p class="sub" style="margin:0">Leave both empty if it already runs with no end. A start date plans something that begins later; an end date stops it, for example a loan you will have cleared.</p></div>`;
  }

  _dateTile(iso) {
    const d = new Date(`${iso}T12:00:00`);
    return `<div class="dt"><b>${d.getDate()}</b><span>${esc(d.toLocaleDateString(this._hass.locale?.language || navigator.language, { month: "short" }))}</span></div>`;
  }

  _overview(d) {
    const t = d.totals, a = d.account, money = (c) => this._money(c), p = this._payload;
    let hero;
    if (!a) hero = `<div class="hero"><div class="label"><span>Free to spend</span></div><div class="big">–</div><span class="legend">Enter your balance to see what is free until your next income.</span><button data-do="account">Enter balance</button></div>`;
    else if (a.stale) hero = `<div class="hero"><div class="label"><span>Free to spend</span><span class="pill warn">Out of date</span></div><div class="big">–</div><span class="legend">The balance is from ${esc(this._date(a.date))}. Update it to see what is free.</span><button data-do="account">Update balance</button></div>`;
    else {
      const low = a.lowest.balance < 0;
      const pct = a.balance > 0 ? Math.max(0, Math.min(100, (a.free / a.balance) * 100)) : 0;
      const later = a.still_to_leave - a.before_income;
      hero = `<div class="hero"><div class="label"><span>${a.until ? `Free until ${esc(this._date(a.until, { weekday: "short", day: "numeric", month: "short" }))}` : "Free this month"}</span>
        <span class="pill ${a.free < 0 || low ? "warn" : ""}">${a.free < 0 ? "Short" : low ? "Dips below zero" : "On track"}</span></div>
        <div class="big ${a.free < 0 ? "neg" : ""}">${money(a.free)}</div>
        <div class="split" aria-hidden="true"><i style="width:${pct}%;background:#3FB8A5"></i><i style="width:${100 - pct}%;background:#4B5B78"></i></div>
        <div class="legend"><span>In account ${money(a.balance)}</span><span>Leaves first ${money(a.before_income)}${later > 0 ? ` · ${money(later)} later` : ""}</span></div>
        <button data-do="account">Update balance</button></div>`;
    }
    const many = p.budgets.length > 1;
    const quick = [
      ["new", "bill", "Add bill", "M12 5v14M5 12h14"],
      many ? ["new", "transfer", "Transfer", ICON.income.replace("M12 19V5M5 12l7-7 7 7", "M17 3l4 4-4 4M3 11V9a2 2 0 0 1 2-2h16M7 21l-4-4 4-4M21 13v2a2 2 0 0 1-2 2H3")] : ["new", "income", "Add income", ICON.income],
      ["account", "", "Balance", "M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"],
      ["tab", "import", "Import", ICON.import],
      ["tab", "plan", "Plan", ICON.plan],
    ].map(([what, kind, label, path]) => `<button data-do="${what}" ${what === "tab" ? `data-id="${kind}"` : `data-kind="${kind}"`}><i>${icon(path, 22)}</i>${label}</button>`).join("");

    const total = t.paid + t.to_pay;
    const upcoming = [
      ...[...d.bills.map((r) => ({ ...r, kind: "bill" })), ...this._loanRows(d)]
        .filter((r) => r.due_this_month && !r.paid).map((r) => [r.due, this._payRow(r, r.kind)]),
      ...[...this._planRows(d), ...this._extraRows(d)].filter((r) => !r.paid).map((r) => [r.due, r.html]),
      ...d.transfers.filter((r) => r.due_this_month && !r.paid).map((r) => [r.due, this._payRow(r, "transfer")]),
      ...(d.funded || []).filter((r) => r.due_this_month && !r.paid).map((r) => [r.due, this._fundedRow(r)]),
    ].sort((x, y) => x[0].localeCompare(y[0]));
    const asides = d.plans.filter((x) => x.planned && !x.done);
    const nextMonth = (d.cycle?.upcoming || []).filter((u) => u.date.slice(0, 7) > d.month);
    const left = `<div class="head"><h2>Coming up</h2><button class="link" data-do="tab" data-id="bills">See all</button></div>
      ${upcoming.slice(0, 8).map((r) => r[1]).join("") || `<p class="sub">Nothing left to pay this month.</p>`}
      ${upcoming.length > 8 ? `<p class="sub">${upcoming.length - 8} more on the Bills page.</p>` : ""}
      ${nextMonth.length ? `<h3>Next month, before your pay${d.cycle?.end ? ` on ${esc(this._date(d.cycle.end, { day: "numeric", month: "short" }))}` : ""}</h3>${nextMonth.map((u) => `<div class="row">${this._dateTile(u.date)}<div class="main" style="cursor:default"><div>${esc(u.name)}</div></div><div class="amt">${money(u.amount)}</div></div>`).join("")}` : ""}
      ${this._investRows(d, false)}
      ${asides.length ? `<h3>Still to put aside</h3>${asides.map((x) => `<div class="row">${this._asideChip(x)}<div class="main" data-do="edit" data-kind="plan" data-id="${x.id}"><div>${esc(x.name)}</div>${this._transferLine(x)}</div><div class="amt">${money(x.planned)}</div></div>`).join("")}` : ""}`;

    const accts = [
      { name: d.account_meta.name || "Current account", bal: a ? money(a.balance) : "–",
        note: !a ? "No balance yet" : a.stale ? "Update the balance" : a.lowest.balance < 0 ? `Dips to ${money(a.lowest.balance)}` : `Lowest ${money(a.lowest.balance)}`, warn: !a || a.stale || a.lowest.balance < 0 },
      ...d.pockets.map((x) => ({ name: x.name, bal: x.balance === null ? "–" : money(x.balance),
        note: x.balance === null ? "No balance yet" : x.stale ? "Update the balance" : x.lowest.short ? `Short by ${money(x.lowest.short)}` : "Covers this month", warn: x.balance === null || x.stale || !!x.lowest.short })),
    ];
    const accounts = `<div class="card"><div class="head"><h2>Accounts</h2><button class="link" data-do="tab" data-id="accounts">Details</button></div>
      ${accts.map((x) => `<div class="row" style="border-color:var(--hb-line)"><div class="main"><div>${esc(x.name)}</div><span class="badge ${x.warn ? "warn" : ""}" style="display:inline-block;margin-top:4px">${esc(x.note)}</span></div><div class="amt">${x.bal}</div></div>`).join("")}</div>`;

    const donut = this._donut(d);

    const warn = d.checks.find((c) => c.level === "warn");
    const note = `<div class="card"><h2>${warn ? "Needs a look" : "Looking fine"}</h2><p style="margin:0;line-height:1.5">${esc(warn ? warn.text : "Nothing in this month's checks needs attention.")}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="primary" data-do="tab" data-id="review">Open review</button><button data-do="tab" data-id="plan">Try in Plan</button></div></div>`;

    const cy = d.cycle;
    const short = (iso) => this._date(iso, { day: "numeric", month: "short" });
    const period = cy ? `<div class="card"><div class="head"><h2>Pay period</h2><span class="sub">${esc(short(cy.start))} → ${cy.end ? esc(short(cy.end)) : "next pay"}</span></div>
      <div class="row" style="padding:8px 0"><div class="main" style="cursor:default"><div style="font-weight:500">Pay in</div></div><div class="amt">${money(cy.income)}</div></div>
      <div class="row" style="padding:8px 0"><div class="main" style="cursor:default"><div style="font-weight:500">Has to cover</div><span class="sub">${money(cy.paid)} paid · ${money(cy.to_go)} still to go</span></div><div class="amt">${money(cy.committed)}</div></div>
      <div class="bar"><i style="width:${cy.committed ? Math.min(100, (cy.paid / cy.committed) * 100) : 0}%"></i></div>
      <div class="row" style="padding:8px 0"><div class="main" style="cursor:default"><div style="font-weight:500">Left of this pay</div></div><div class="amt ${cy.left < 0 ? "neg" : ""}">${money(cy.left)}</div></div>
      <span class="sub">${cy.end ? `Your pay on ${esc(short(cy.start))} covers everything up to ${esc(short(cy.end))}${cy.days_left !== null ? ` (${cy.days_left} days left)` : ""}. Bills in the next month count too.` : "Add the next pay to see where this period ends."}</span></div>` : "";

    const summary = `<div class="card"><h2>Calendar month</h2><span class="sub">1st to last day, not from pay day to pay day</span>${[["Income", t.income], ["Bills", t.bills], ["Loan and plan payments", t.loan_payments], ["Planned savings", t.savings_planned], ["Regular investing", t.investing], ...(t.transfers_out ? [["Sent to other budgets", t.transfers_out]] : []), ["Leftover in this calendar month", t.leftover], ["Total debt", t.debt], ["Total saved", t.saved]]
      .map(([l, v]) => `<div class="row" style="padding:8px 0"><div class="main" style="cursor:default"><div style="font-weight:500">${l}</div></div><div class="amt ${v < 0 ? "neg" : ""}">${money(v)}</div></div>`).join("")}</div>`;
    return `${hero}<div class="quick">${quick}</div>
      <div class="grid2"><div class="stack">${left}</div><div class="stack">${accounts}${period}${donut}${note}${summary}</div></div>`;
  }

  _donut(d, planned = false) {
    const t = d.totals, money = (c) => this._money(c), total = t.paid + t.to_pay;
    const parts = [["Bills", t.bills], ["Loans and plans", t.loan_payments], ["Savings", t.savings_planned], ["Investing", t.investing], ["Transfers", t.transfers_out]].filter(([, v]) => v > 0);
    const sum = parts.reduce((n, [, v]) => n + v, 0);
    let offset = 0;
    const ring = parts.map(([, v], i) => { const len = (v / sum) * 326.7; const c = `<circle cx="66" cy="66" r="52" style="stroke:${SPLIT_COLORS[i % 4]}" stroke-dasharray="${Math.max(len - 1.6, 0.1).toFixed(1)} 326.7" stroke-dashoffset="${(-offset).toFixed(1)}"/>`; offset += len; return c; }).join("");
    return sum ? `<div class="card"><h2>Where ${esc(this._date(d.month, { month: "long" }))} goes</h2><div class="donut">
      <div class="ring"><svg width="132" height="132" viewBox="0 0 132 132" role="img" aria-label="Planned split of this month"><g transform="rotate(-90 66 66)" fill="none" stroke-width="16">${ring}</g></svg><div><b>${money(sum)}</b><span class="sub">planned</span></div></div>
      <ul>${parts.map(([l, v], i) => `<li><i style="background:${SPLIT_COLORS[i % 4]}"></i><span>${esc(l)}</span><b>${Math.round((v / sum) * 100)}%</b></li>`).join("")}</ul></div>
      ${planned ? "" : `<div class="bar"><i style="width:${total ? (t.paid / total) * 100 : 0}%"></i></div><span class="sub">${money(t.paid)} paid of ${money(total)}</span>`}</div>` : "";
  }

  _futurePage() {
    const f = this._fc?.[this._fcKey()];
    if (!f) { this._loadForecast(); return `<p class="sub">Working out ${esc(this._date(this._month, { month: "long", year: "numeric" }))}…</p>`; }
    if (f.error) return `<p class="error">${esc(f.error)}</p><button data-month="${this._data.month}">Back to this month</button>`;
    const pages = { bills: () => this._bills(f), loans: () => this._loans(f), income: () => this._income(f), savings: () => this._savings(f) };
    return `<p class="note">Planned from your bills, loans and income as they are today. Nothing here has happened yet. Add or end bills and loans with a start or end date to see the effect.</p>
      ${(pages[this._tab] || (() => this._forecastOverview(f)))()}`;
  }

  _forecastOverview(f) {
    const t = f.totals, fc = f.forecast, money = (c) => this._money(c), month = this._date(f.month, { month: "long", year: "numeric" });
    const out = t.bills + t.loan_payments + t.savings_planned + t.investing + t.transfers_out;
    const hero = `<div class="hero"><div class="label"><span>${fc.end_balance === null ? `Left over in ${esc(month)}` : `Balance at the end of ${esc(month)}`}</span><span class="pill ${t.leftover < 0 ? "warn" : ""}">${t.leftover < 0 ? "Spending more than coming in" : "Forecast"}</span></div>
      <div class="big ${(fc.end_balance ?? t.leftover) < 0 ? "neg" : ""}">${money(fc.end_balance ?? t.leftover)}</div>
      <div class="legend"><span>In ${money(t.income)}</span><span>Out ${money(out)}</span><span>${t.leftover < 0 ? "Net short" : "Net"} ${money(Math.abs(t.leftover))}</span></div>
      ${fc.end_balance === null ? `<span class="legend">Enter your account balance to see where it will stand.</span>` : `<span class="legend">Starts the month at ${money(fc.start_balance)}, assuming everything planned happens and nothing else is spent.</span>`}</div>`;
    const rows = [
      ...f.incomes.filter((r) => r.due_this_month).map((r) => [r.due, this._payRow(r, "income")]),
      ...f.bills.filter((r) => r.due_this_month).map((r) => [r.due, this._payRow(r, "bill")]),
      ...this._loanRows(f).map((r) => [r.due, this._payRow(r, "loan")]),
      ...f.transfers.filter((r) => r.due_this_month).map((r) => [r.due, this._payRow(r, "transfer")]),
      ...(f.funded || []).filter((r) => r.due_this_month).map((r) => [r.due, this._fundedRow(r)]),
      ...[...this._planRows(f), ...this._extraRows(f)].map((r) => [r.due, r.html]),
    ].sort((x, y) => x[0].localeCompare(y[0]));
    const changes = [...f.bills, ...f.incomes, ...f.transfers, ...f.loans].filter((r) => (r.starts && r.starts.slice(0, 7) === f.month) || (r.ends && r.ends.slice(0, 7) === f.month))
      .map((r) => `<span class="sub">${esc(r.name)} ${r.starts && r.starts.slice(0, 7) === f.month ? `starts ${esc(this._date(r.starts))}` : `ends ${esc(this._date(r.ends))}`}</span>`);
    const summary = `<div class="card"><h2>${esc(month)}</h2>${[["Income", t.income], ["Bills", t.bills], ["Loan and plan payments", t.loan_payments], ["Planned savings", t.savings_planned], ["Regular investing", t.investing], ...(t.transfers_out ? [["Sent to other budgets", t.transfers_out]] : []), ["Left over", t.leftover], ["Total owed", t.debt], ["Total saved", t.saved]]
      .map(([l, v]) => `<div class="row" style="padding:8px 0"><div class="main" style="cursor:default"><div style="font-weight:500">${l}</div></div><div class="amt ${v < 0 ? "neg" : ""}">${money(v)}</div></div>`).join("")}</div>`;
    return `${hero}<div class="grid2"><div class="stack"><div class="head"><h2>Planned for ${esc(this._date(f.month, { month: "long" }))}</h2></div>${changes.length ? `<div class="card">${changes.join("<br>")}</div>` : ""}
      ${rows.map((r) => r[1]).join("") || `<p class="sub">Nothing planned.</p>`}</div><div class="stack">${this._donut(f, true)}${summary}</div></div>`;
  }

  _monthPicker() {
    const d = this._data, first = Object.keys(d.past).sort()[0] || d.month, last = this._shift(d.month, 36);
    let year = Number(this._month.slice(0, 4));
    const dlg = document.createElement("dialog");
    dlg.className = "picker";
    const paint = () => {
      const names = Array.from({ length: 12 }, (_, i) => new Date(2000, i, 1).toLocaleDateString(this._hass.locale?.language || navigator.language, { month: "short" }));
      dlg.innerHTML = `<form method="dialog"><h2>Choose a month</h2>
        <div class="yearbar"><button type="button" data-y="-1" aria-label="Previous year" ${`${year - 1}-12` < first ? "disabled" : ""}>‹</button><b>${year}</b><button type="button" data-y="1" aria-label="Next year" ${`${year + 1}-01` > last ? "disabled" : ""}>›</button></div>
        <div class="mgrid">${names.map((n, i) => { const m = `${year}-${String(i + 1).padStart(2, "0")}`; const ok = m >= first && m <= last; return `<button type="button" data-m="${m}" class="${m === this._month ? "on" : ""} ${m === d.month ? "now" : ""}" ${ok ? "" : "disabled"}>${n}</button>`; }).join("")}</div>
        <div class="actions"><button type="button" class="cancel">Cancel</button><button type="button" class="primary" data-m="${d.month}">This month</button></div></form>`;
      dlg.querySelector(".cancel").addEventListener("click", () => dlg.remove());
      dlg.querySelectorAll("[data-y]").forEach((b) => b.addEventListener("click", () => { year += Number(b.dataset.y); paint(); }));
      dlg.querySelectorAll("[data-m]").forEach((b) => b.addEventListener("click", () => { this._month = b.dataset.m; this._error = ""; dlg.remove(); this._render(); }));
    };
    paint();
    dlg.addEventListener("cancel", (ev) => { ev.preventDefault(); dlg.remove(); });
    this.shadowRoot.querySelector(".wrap").append(dlg);
    dlg.showModal();
  }

  _combinedView() {
    const c = this._combinedData, money = (v) => this._money(v);
    if (!c) return `<p class="sub">Loading…</p>`;
    const hero = `<div class="hero"><div class="label"><span>Free across your budgets</span></div><div class="big ${c.free !== null && c.free < 0 ? "neg" : ""}">${c.free === null ? "–" : money(c.free)}</div>
      <div class="legend"><span>${c.balance === null ? "No balances entered" : `Total in accounts ${money(c.balance)}`}</span>${c.pockets ? `<span>In pockets ${money(c.pockets)}</span>` : ""}<span>Still to pay ${money(c.to_pay)}</span></div>
      <span class="legend">Money moving between your budgets is counted once.</span></div>`;
    const cards = c.budgets.map((b) => `<button class="card acct" data-budget="${b.id}" style="text-align:left;align-items:stretch;white-space:normal"><span class="sub">${esc(b.name)}</span><b>${b.balance === null ? "–" : money(b.balance)}</b>
      <span class="badge ${b.free !== null && b.free < 0 ? "warn" : ""}">${b.free === null ? "Enter a balance" : `Free ${money(b.free)}${b.until ? ` until ${esc(this._date(b.until))}` : ""}`}</span>
      ${(b.pockets || []).map((x) => `<span class="sub" style="display:flex;justify-content:space-between;gap:8px"><span>${esc(x.name)}${x.warn ? " ⚠" : ""}</span><span style="font-weight:600;color:var(--hb-text)">${x.balance === null ? "–" : money(x.balance)}</span></span>`).join("")}</button>`).join("");
    const rows = c.upcoming.map((r) => `<div class="row">${this._dateTile(r.due)}<div class="main" style="cursor:default"><div>${esc(r.name)}</div><span class="sub">${esc(r.budget_name)}</span></div><div class="amt">${money(r.amount)}</div></div>`).join("");
    return `${hero}<div class="carousel" style="flex-wrap:wrap">${cards}</div><h3>Coming up</h3>${rows || `<p class="sub">Nothing left to pay.</p>`}`;
  }

  _more(d) {
    const shown = TABS.filter(([id]) => !BOTTOM.some(([b]) => b === id) && (id !== "budgets" || this._payload.is_owner));
    return `<div class="more-list">${shown.map(([id, label]) => `<button data-tab="${id}">${icon(ICON[id])}${label}</button>`).join("")}</div>`;
  }

  _accounts(d) {
    const a = d.account, meta = d.account_meta, s = d.sensor, money = (c) => this._money(c), many = this._payload.budgets.length > 1;
    const day = (iso) => this._date(iso, { weekday: "short", day: "numeric", month: "short" });
    const badges = a && !a.stale ? `<span class="badge ${a.free < 0 ? "warn" : ""}">Free ${money(a.free)}${a.until ? ` until ${esc(this._date(a.until))}` : ""}</span>
      <span class="badge ${a.lowest.balance < 0 ? "warn" : ""}">Lowest ${money(a.lowest.balance)} on ${esc(day(a.lowest.date))}</span>` : "";
    const sensor = s ? `<span class="sub">${esc(s.entity)} reads ${esc(s.state ?? "unavailable")}${s.changed ? ` (${esc(this._date(s.changed.slice(0, 10)))})` : ""}</span>
      ${s.cents !== null && (!a || s.cents !== a.balance) ? `<button class="chip due" data-do="usesensor" data-cents="${s.cents}">Use ${money(s.cents)} as the balance</button>` : ""}` : "";
    const main = `<div class="card acct"><div class="head"><span class="sub">${esc(meta.name || "Current account")}</span><button class="link" data-do="accountmeta">Edit</button></div>
      <b>${a ? money(a.balance) : "–"}</b>
      <span class="sub">${a ? (a.stale ? `Entered ${esc(this._date(a.date))}: out of date` : `Entered ${esc(this._date(a.date))}`) : "No balance entered yet"}</span>
      ${badges}${sensor}
      <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="primary" data-do="account">Update balance</button></div></div>`;
    let chart = "", events = "";
    if (a && !a.stale) {
      const start = new Date(`${a.date}T12:00:00`).getTime(), end = new Date(`${d.month}-01T12:00:00`);
      const finish = new Date(end.getFullYear(), end.getMonth() + 1, 0, 12).getTime(), span = Math.max(finish - start, 1);
      const pts = [[a.date, a.balance], ...a.events.map((e) => [e.date, e.balance])];
      const lo = Math.min(0, ...pts.map((q) => q[1])), hi = Math.max(1, ...pts.map((q) => q[1]));
      const X = (iso) => 4 + ((Math.max(Math.min(new Date(`${iso}T12:00:00`).getTime(), finish), start) - start) / span) * 512;
      const Y = (v) => 14 + (1 - (v - lo) / (hi - lo)) * 112;
      let path = `M${X(pts[0][0]).toFixed(1)} ${Y(pts[0][1]).toFixed(1)}`;
      pts.slice(1).forEach(([iso, v], i) => { path += `H${X(iso).toFixed(1)}V${Y(v).toFixed(1)}`; });
      path += `H516`;
      const lowX = X(a.lowest.date), lowY = Y(a.lowest.balance);
      chart = `<div class="card"><div class="head"><h2>This month's projection</h2><span class="sub">${esc(this._date(a.date))} to ${esc(this._date(new Date(finish).toISOString().slice(0, 10)))}</span></div>
        <svg class="chart" viewBox="0 0 520 164" role="img" aria-label="Projected balance for the rest of the month: lowest ${esc(money(a.lowest.balance))}, ${esc(money(a.end))} at the end">
          ${lo < 0 ? `<line x1="0" x2="520" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--hb-bad)" stroke-dasharray="3 4"/>` : `<line x1="0" x2="520" y1="130" y2="130" stroke="var(--hb-line)"/>`}
          <path d="${path}" fill="none" stroke="var(--hb-accent)" stroke-width="2.5" stroke-linejoin="round"/>
          <circle cx="${lowX.toFixed(1)}" cy="${lowY.toFixed(1)}" r="5" fill="var(--hb-card)" stroke="${a.lowest.balance < 0 ? "var(--hb-bad)" : "var(--hb-warn)"}" stroke-width="2.5"/>
          <text text-anchor="end" x="${Math.min(Math.max(lowX, 110), 516).toFixed(1)}" y="${Math.min(lowY + 20, 150).toFixed(1)}">Lowest ${esc(money(a.lowest.balance))}</text>
          <text x="4" y="158">${esc(this._date(a.date))}</text><text text-anchor="end" x="516" y="158">${esc(this._date(new Date(finish).toISOString().slice(0, 10)))}</text>
        </svg></div>`;
      events = a.events.length ? `<div class="card"><h2>What moves</h2><table>${a.events.map((e) => `<tr><td>${esc(day(e.date))}</td><td>${esc(e.label)}</td><td class="amt ${e.amount < 0 ? "" : "good"}">${money(e.amount)}</td><td class="amt ${e.balance < 0 ? "neg" : ""}">${money(e.balance)}</td></tr>`).join("")}</table></div>` : "";
    }
    const transfers = many ? `<h3>Transfers to other budgets</h3>${d.transfers.map((r) => this._payRow(r, "transfer")).join("") || `<p class="sub">Plan money you send to another budget, like a monthly top-up to the joint account.</p>`}
      <button class="add" data-do="new" data-kind="transfer">Add transfer</button>` : "";
    const arriving = d.incomes.filter((r) => r.transfer);
    return `<div class="grid2"><div class="stack">${main}${chart}${events}</div><div class="stack">
      ${this._pockets(d, false)}
      <button class="add" data-do="new" data-kind="pocket">${d.pockets.length ? "Add another pocket" : "Add a pocket for bills"}</button>
      ${arriving.length ? `<h3>Arriving from other budgets</h3>${arriving.map((r) => this._payRow(r, "income")).join("")}` : ""}
      ${transfers}</div></div>`;
  }

  _plan(d) {
    const g = this._goal = this._goal || { target: "", saved: "0", mode: "monthly", monthly: "", by: "" };
    const input = (label, name, value, attrs) => `<label>${label}<input name="${name}" data-g="${name}" value="${esc(value)}" ${attrs}></label>`;
    const scenarios = d.scenarios.map((s) => `<div class="row"><div class="main" data-do="scenarioopen" data-id="${s.id}"><div>${esc(s.name)}</div><span class="sub">${this._money(s.args.target)}${s.args.monthly ? ` at ${this._money(s.args.monthly)} a month` : ` by ${esc(this._date(s.args.by, { month: "short", year: "numeric" }))}`}</span></div>
      <button class="link" data-do="scenariodel" data-id="${s.id}" aria-label="Delete scenario">✕</button></div>`).join("");
    return `<div class="grid2"><div class="stack"><div class="card"><h2>Savings goal</h2>
        <p class="sub" style="margin:0">Nothing here changes your budget until you choose "Make it real".</p>
        ${input("Goal amount", "target", g.target, `type="number" step="0.01" min="0" inputmode="decimal"`)}
        ${input("Already saved", "saved", g.saved, `type="number" step="0.01" min="0" inputmode="decimal"`)}
        <label>I know<select name="mode" data-g="mode"><option value="monthly" ${g.mode === "monthly" ? "selected" : ""}>How much I can put away each month</option><option value="by" ${g.mode === "by" ? "selected" : ""}>When I want it by</option></select></label>
        ${g.mode === "monthly" ? input("Put away each month", "monthly", g.monthly, `type="number" step="0.01" min="0" inputmode="decimal"`) : input("Want it by (month)", "by", g.by, `type="month"`)}
        <div data-goal-result>${this._goalResultHtml()}</div>
        <div class="actions" style="justify-content:flex-start"><button class="primary" data-do="goalreal" ${this._goalResult ? "" : "disabled"}>Make it real</button><button data-do="goalsave" ${this._goalResult ? "" : "disabled"}>Save as scenario</button></div></div></div>
      <div class="stack"><h3 style="margin-top:0">Saved scenarios</h3>${scenarios || `<p class="sub">Save a goal to compare it later.</p>`}
        <h3>Loans</h3><p class="sub" style="margin:0 4px">To try extra payments on a loan, open Loans and choose "What if…".</p></div></div>`;
  }

  _goalArgs() {
    const g = this._goal;
    const args = { target: toCents(g.target), saved: toCents(g.saved || 0) };
    if (g.mode === "monthly") args.monthly = toCents(g.monthly);
    else args.by = g.by;
    return args;
  }

  _goalResultHtml() {
    const r = this._goalResult, money = (c) => this._money(c);
    if (this._goalError) return `<p class="warn">${esc(this._goalError)}</p>`;
    if (!r) return `<p class="sub">Enter an amount to see how it fits.</p>`;
    const reach = this._date(r.reach, { month: "long", year: "numeric" });
    return `<div class="big-num">${money(r.monthly)} <span class="sub" style="display:inline">&nbsp;a month</span></div>
      <span class="sub">${r.needed ? `${r.months} month${r.months === 1 ? "" : "s"} to put away ${money(r.needed)}, reaching it in ${esc(reach)}.` : "Already there."}</span>
      <span class="badge ${r.affordable ? "" : "warn"}">${r.affordable ? "Fits this month's plan" : "Does not fit this month's plan"}</span>
      <span class="sub">Leftover after: ${money(r.leftover_after)} (was ${money(r.leftover)})${r.free_after === null ? "" : ` · Free after: ${money(r.free_after)} (was ${money(r.free_now)})`}</span>`;
  }

  _wirePlan() {
    this.shadowRoot.querySelectorAll("[data-g]").forEach((el) => el.addEventListener(el.tagName === "SELECT" ? "change" : "input", () => {
      this._goal[el.dataset.g] = el.value;
      if (el.tagName === "SELECT") return this._render();
      clearTimeout(this._goalTimer);
      this._goalTimer = setTimeout(() => this._goalRun(), 300);
    }));
    if (this._goal.target && !this._goalResult && !this._goalError) this._goalRun();
  }

  async _goalRun() {
    const g = this._goal;
    try {
      if (!g.target || (g.mode === "monthly" ? !g.monthly : !g.by)) throw new Error("");
      this._goalResult = await this._call("goal", { args: this._goalArgs() });
      this._goalError = "";
    } catch (err) { this._goalResult = null; this._goalError = err.message || ""; }
    const slot = this.shadowRoot.querySelector("[data-goal-result]");
    if (slot) slot.innerHTML = this._goalResultHtml();
    this.shadowRoot.querySelectorAll("[data-do=goalreal],[data-do=goalsave]").forEach((b) => { b.disabled = !this._goalResult; });
  }

  _budgets(d) {
    const p = this._payload, many = p.budgets.length > 1;
    const people = (ids) => ids.map((id) => p.users.find((u) => u.id === id)?.name || "Someone").join(", ");
    const rows = p.budgets.map((b) => {
      const ac = p.access[b.id] || { view: [], edit: [] };
      const who = !ac.view.length && !ac.edit.length ? "Only you" : [ac.edit.length ? `Can change: ${people(ac.edit)}` : "", ac.view.length ? `Can look: ${people(ac.view)}` : ""].filter(Boolean).join(" · ");
      return `<div class="row"><div class="main" data-do="baccess" data-id="${b.id}"><div>${esc(b.name)}</div><span class="sub">${esc(who)}</span></div><button data-do="baccess" data-id="${b.id}">Edit</button></div>`;
    }).join("");
    return `<p class="sub" style="margin:0 4px">Each budget has its own bills, loans and balances. You choose who can open it. Only you can change this page.</p>
      ${rows}
      <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="primary" data-do="badd">Add a budget</button>${p.budgets.some((b) => b.name.toLowerCase() === "personal") ? "" : `<button data-do="bpersonal">Add my personal budget (only me)</button>`}</div>
      <h3>Good to know</h3>
      <p class="sub" style="margin:0 4px">Access is checked inside Home Assistant, so others get an error and never see the budget. The data is still stored in Home Assistant's files, so anyone who can read those files or its backups could read it. Use the Combined switch above to see your budgets together. To move an item to another budget, open it and change "Belongs to".</p>`;
  }

  _budgetForm(rec) {
    const p = this._payload, ac = rec ? p.access[rec.id] : { view: [], edit: [] };
    const others = p.users.filter((u) => !u.owner);
    const level = (u) => (ac.edit.includes(u.id) ? "edit" : ac.view.includes(u.id) ? "view" : "");
    const fields = this._field("Name", "name", rec ? rec.name : "", `maxlength="40" required`)
      + (others.length ? `<p class="sub">Who else can open it? You always can.</p>${others.map((u) => `<label>${esc(u.name)}<select name="u:${u.id}">${[["", "Cannot open it"], ["view", "Can look"], ["edit", "Can look and change"]].map(([v, l]) => `<option value="${v}" ${v === level(u) ? "selected" : ""}>${l}</option>`).join("")}</select></label>`).join("")}` : `<p class="sub">There are no other Home Assistant users yet. Add one in Settings, People, and they can be given access here. Non-admin users need the dashboard to be visible to them.</p>`);
    const pick = (f, want) => others.filter((u) => f.namedItem(`u:${u.id}`).value === want).map((u) => u.id);
    this._dialog(`${rec ? "Edit" : "Add"} budget`, fields, async (f) => {
      const name = f.namedItem("name").value, view = pick(f, "view"), edit = pick(f, "edit");
      if (!rec) return this._manage("add", { name, view, edit });
      if (name !== rec.name) await this._manage("rename", { id: rec.id, name });
      await this._manage("access", { id: rec.id, view, edit });
    }, rec && p.budgets.length > 1 ? () => this._manage("delete", { id: rec.id }) : null);
  }

  _inboundForm(r) {
    this._dialog("Money arriving from another budget",
      `<p class="sub">${this._money(r.month_amount)} on ${esc(this._date(r.due))}. You only see the amount and the date. Choose what to call it here.</p>` + this._field("Name", "label", r.name === "Transfer in" ? "" : r.name, `maxlength="40" placeholder="Transfer in"`),
      (f) => this._change("inbound_label", { key: r.id.slice(3), label: f.namedItem("label").value }));
  }

  _transferForm(item) {
    const i = item || {}, month = this._data.month, p = this._payload;
    const targets = p.budgets.filter((b) => b.id !== this._current());
    const fields = this._field("Name (only you see this)", "name", i.name, `maxlength="80" required`)
      + this._moneyField("Amount", "amount", i.amount, `min="0" required`)
      + this._field("Day of month it is sent", "day", i.day, `type="number" min="1" max="31" required`)
      + `<label>How often<select name="every">${Object.entries(FREQ).map(([v, l]) => `<option value="${v}" ${Number(v) === (i.every || 1) ? "selected" : ""}>${l}</option>`).join("")}</select></label>`
      + this._field("A month it falls due (only matters if not monthly)", "anchor", i.anchor || month, `type="month" required`)
      + this._spanFields(i)
      + `<label>Send to<select name="to_budget">${targets.map((b) => `<option value="${b.id}" ${b.id === i.to_budget ? "selected" : ""}>${esc(b.name)}</option>`).join("")}</select></label>`
      + `<p class="sub">The other budget sees only the amount and the date, under a name it chooses. It never sees this account's name or balance.</p>`
      + (item && item.due_this_month ? this._moneyField(this._monthOnly(), "month_amount", item.amount_changed ? item.month_amount : null, `min="0"`) : "");
    this._dialog(`${item ? "Edit" : "Add"} transfer`, fields, async (f) => {
      const v = (n) => f.namedItem(n).value;
      await this._change("save", { kind: "transfer", item: { ...(item ? { id: item.id } : {}), name: v("name"), amount: toCents(v("amount")), day: Number(v("day")), every: Number(v("every")), anchor: v("anchor"), starts: v("starts"), ends: v("ends"), to_budget: v("to_budget") } });
      if (item && f.namedItem("month_amount")) await this._change("set_month_amount", { kind: "transfer", id: item.id, period: item.period, amount: v("month_amount") === "" ? null : toCents(v("month_amount")) });
    }, item ? () => this._change("delete", { kind: "transfer", id: item.id }) : null);
  }

  _accountMetaForm() {
    const m = this._data.account_meta;
    this._dialog("Account", this._field("Name", "name", m.name || "Current account", `maxlength="80" required`)
      + this._field("Balance sensor (optional)", "sensor", m.sensor, `placeholder="sensor.my_bank_balance" pattern="[a-z_]+\\.[a-z0-9_]+"`)
      + `<p class="sub">A linked sensor is only shown next to the balance, with a button to use it. Home Assistant sensors can be seen by every user, so do not link a private account's sensor if that matters.</p>`,
      (f) => this._change("account_meta", { name: f.namedItem("name").value, sensor: f.namedItem("sensor").value }));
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
    const income = kind === "income", transfer = kind === "transfer", inbound = income && r.transfer;
    const label = r.paid ? (transfer ? "Sent" : income ? "Received" : "Paid") : (transfer ? "Not sent" : income ? "Expected" : "Not paid");
    const chip = inbound ? `<span class="chip ${r.paid ? "paid" : "due"}">${label}</span>`
      : r.state === "ended" ? `<span class="chip sub">Ended</span>`
      : this._future() && r.due_this_month ? `<span class="chip sub">Planned</span>`
      : r.state === "upcoming" && !r.due_this_month ? `<span class="chip sub">Starts ${esc(this._date(r.starts))}</span>`
      : r.due_this_month
        ? `<button class="chip ${r.paid ? "paid" : "due"}" data-do="toggle" data-kind="${kind}" data-id="${r.id}" data-period="${r.period}">${label}${r.manual ? " ✎" : ""}</button>`
        : `<span class="chip sub">Not this month</span>`;
    const detail = [this._date(r.due, { weekday: "short", day: "numeric", month: "short" }), r.moved ? "moved to a working day" : "", r.pocket_name ? `from ${r.pocket_name}` : "", r.state === "ended" ? `ended ${this._date(r.ends)}` : r.state === "upcoming" ? `starts ${this._date(r.starts)}` : r.ends ? `until ${this._date(r.ends)}` : "", kind === "loan" ? (r.card ? "Credit card" : "Loan") : inbound ? "from another budget" : r.every > 1 ? FREQ[r.every] : "", transfer ? `to ${this._payload.budgets.find((b) => b.id === r.to_budget)?.name || "another budget"}` : "", r.amount_changed ? "amount changed this month" : "", r.estimate || ""].filter(Boolean).join(" · ");
    const open = inbound ? `data-do="inboundlabel" data-id="${r.id}"` : `data-do="edit" data-kind="${kind}" data-id="${r.id}" data-period="${r.period}"`;
    return `<div class="row">${this._dateTile(r.due)}<div class="main" tabindex="0" ${open}><div>${esc(r.name)}</div><span class="sub">${esc(detail)}</span></div><div class="amt">${this._money(r.due_this_month ? r.month_amount : r.amount)}<div style="margin-top:4px">${chip}</div></div></div>`;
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

  _fundedRow(r) {
    return `<div class="row"><span class="badge ${r.paid ? "" : "warn"}">${r.paid ? "Put aside" : "Not yet"}</span><div class="main" data-do="fundedlabel" data-id="${r.id}"><div>${esc(r.name)}</div><span class="sub">${esc(this._date(r.due, { weekday: "short", day: "numeric", month: "short" }))} · put aside for a plan in another budget</span></div><div class="amt">${this._money(r.month_amount)}</div></div>`;
  }

  _fundedForm(r) {
    this._dialog("Savings for another budget's plan",
      `<p class="sub">${this._money(r.month_amount)} on ${esc(this._date(r.due))}. You only see the amount and the date. The other budget marks it as put aside. Choose what to call it here.</p>` + this._field("Name", "label", r.name === "Savings for another budget's plan" ? "" : r.name, `maxlength="40" placeholder="Savings for another budget's plan"`),
      (f) => this._change("inbound_label", { key: r.id.slice(5), label: f.namedItem("label").value }));
  }

  _payer(p) {
    return p.save_from ? this._payload.budgets.find((b) => b.id === p.save_from)?.name || "another budget" : "";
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
        <span class="sub">${this._money(p.saved)} saved of ${this._money(p.to_save_for)} · ${esc(advice)}</span>
        ${p.save_from ? `<span class="sub">Savings paid from ${esc(this._payer(p))}</span>` : ""}</div>
      <div class="amt">${this._money(p.owed)}<span class="sub">owed</span></div></div>`;
  }

  _bills(d) {
    const due = d.bills.filter((r) => r.due_this_month), other = d.bills.filter((r) => !r.due_this_month);
    const loans = this._loanRows(d);
    return `${this._pockets(d)}${due.map((r) => this._payRow(r, "bill")).join("") || `<p class="sub">No bills due this month.</p>`}
      ${loans.length || this._planRows(d).length || this._extraRows(d).length ? `<h3>Loan and plan payments</h3>${loans.map((r) => this._payRow(r, "loan")).join("")}${[...this._planRows(d), ...this._extraRows(d)].map((r) => r.html).join("")}` : ""}
      ${(d.funded || []).length ? `<h3>Savings paid for other budgets</h3>${d.funded.map((r) => this._fundedRow(r)).join("")}` : ""}
      ${other.length ? `<h3>Later</h3>${other.map((r) => this._payRow(r, "bill")).join("")}` : ""}
      ${this._investRows(d, true)}
      <button class="primary add" data-do="new" data-kind="bill">Add bill</button>
      <button class="add" data-do="new" data-kind="pocket">${d.pockets.length ? "Add another pocket" : "Add a pocket for bills"}</button>`;
  }

  _pockets(d, trailing = true) {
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
    return `<h3>Pockets</h3>${cards}${trailing ? "<h3>Bills</h3>" : ""}`;
  }

  _income(d) {
    return `${d.incomes.map((r) => this._payRow(r, "income")).join("") || `<p class="sub">Add your pay and any other regular income.</p>`}
      <button class="primary add" data-do="new" data-kind="income">Add income</button>
      <h3>Everyday spending (monthly estimates)</h3>
      ${d.allowances.map((a) => `<div class="row"><div class="main" data-do="edit" data-kind="allowance" data-id="${a.id}"><div>${esc(a.name)}</div></div><div class="amt">${this._money(a.amount)}</div></div>`).join("") || `<p class="sub">Food, fuel, clothes, going out. Rough figures are fine; nothing here is tracked or marked paid.</p>`}
      <button class="add" data-do="new" data-kind="allowance">Add estimate</button>`;
  }

  _loans(d) {
    return `${d.loans.length || d.plans.length ? `<div class="tiles">${this._tile("Total owed", d.totals.debt)}</div>` : `<p class="sub">No loans or cards yet.</p>`}
      ${d.loans.map((l) => `<div class="row"><div class="main" data-do="edit" data-kind="loan" data-id="${l.id}"><div>${esc(l.name)}</div>
        <span class="sub">${l.card ? `Credit card · ${l.mode === "full" ? `statement paid in full on day ${l.day}` : `${l.rate}% · ${this._money(l.payment)} on day ${l.day}`}` : `${l.rate}% · ${this._money(l.payment)} on day ${l.day}`}</span>
        ${l.state === "ended" ? `<span class="sub">Ended ${esc(this._date(l.ends))}</span>` : l.state === "upcoming" ? `<span class="sub">Starts ${esc(this._date(l.starts))}</span>` : l.ends ? `<span class="sub">Ends ${esc(this._date(l.ends))}</span>` : ""}
        ${l.card && l.limit ? `<span class="sub ${l.balance > l.limit ? "warn" : ""}">Limit ${this._money(l.limit)} · ${l.balance > l.limit ? "over the limit" : `${this._money(l.available)} available`}</span>` : ""}
        <span class="sub ${l.never_repaid && !(l.card && l.mode === "full") ? "warn" : ""}">${l.balance === 0 ? (l.card ? "Nothing owed" : "Paid off") : l.card && l.mode === "full" ? "Update the balance when the next statement arrives" : l.never_repaid ? "Payment does not cover the interest" : `${l.months_left} payments left, ends ${esc(this._date(l.payoff_month, { month: "short", year: "numeric" }))} · ${this._money(l.interest_left)} interest to come`}</span></div>
        <div class="amt">${this._money(l.balance)}</div></div>
        <div class="under">${this._extraLines("loan", l)}<button class="chip" data-do="spot" data-kind="loan" data-id="${l.id}">+ One-off payment</button><button class="chip" data-do="whatif" data-id="${l.id}">What if…</button></div>`).join("")}
      ${d.plans.length ? `<h3>PCP and payment plans</h3>${d.plans.map((p) => this._planCard(p)).join("")}` : ""}
      <button class="primary add" data-do="new" data-kind="loan">Add loan</button>
      <button class="add" data-do="new" data-kind="creditcard">Add credit card</button>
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
        <span class="sub">${p.to_save_for ? `of ${this._money(p.to_save_for)} still to be paid` : "nothing left to save for"}${p.save_from ? ` · paid from ${esc(this._payer(p))}` : ""}</span>${this._transferLine(p)}${this._interestLine(p)}</div>
        <div class="amt">${this._money(p.saved)}</div><button data-do="spot" data-kind="plan" data-id="${p.id}" aria-label="One-off payment in or out">±</button></div>${p.extras.length ? `<div class="under">${this._extraLines("plan", p)}</div>` : ""}`).join("")}` : ""}
      <button class="primary add" data-do="new" data-kind="savings">Add savings</button>`;
  }

  _list(kind) { return (["bill", "income", "transfer"].includes(kind) ? this._shown() : this._data)[{ bill: "bills", income: "incomes", loan: "loans", savings: "savings", plan: "plans", holding: "holdings", allowance: "allowances", pocket: "pockets", transfer: "transfers" }[kind]]; }

  _action({ do: what, kind, id, payment, period, extra, sure, cents }) {
    if (this._readonly() && what !== "tab") { this._error = "You can look at this budget but not change it."; return this._render(); }
    if (what === "monthpicker") return this._monthPicker();
    if (this._future() && ["toggle", "saved", "aside"].includes(what)) { this._error = "That month has not arrived yet, so nothing can be marked paid or put aside."; return this._render(); }
    if (what === "usesensor") return this._quick("set_account", { balance: Number(cents) });
    if (what === "accountmeta") return this._accountMetaForm();
    if (what === "fundedlabel") return this._fundedForm((this._data.funded || []).find((r) => r.id === id));
    if (what === "inboundlabel") return this._inboundForm(this._data.incomes.find((r) => r.id === id));
    if (what === "goalreal") {
      const r = this._goalResult, a = this._goalArgs();
      return this._form("savings", { balance: a.saved, target: a.target, target_date: a.by ? `${a.by}-28` : null, monthly: r.monthly, rate: 0 });
    }
    if (what === "goalsave") return this._dialog("Save as scenario", this._field("Name", "name", "", `maxlength="80" required`), (f) => this._change("scenario_save", { name: f.namedItem("name").value, args: this._goalArgs() }));
    if (what === "scenarioopen") {
      const s = this._data.scenarios.find((x) => x.id === id);
      this._goal = { target: fromCents(s.args.target), saved: fromCents(s.args.saved || 0), mode: s.args.by ? "by" : "monthly", monthly: s.args.monthly ? fromCents(s.args.monthly) : "", by: s.args.by || "" };
      this._goalResult = null; this._goalError = "";
      return this._render();
    }
    if (what === "scenariodel") return this._quick("scenario_delete", { id });
    if (what === "badd") return this._budgetForm(null);
    if (what === "bpersonal") return this._quick2(() => this._manage("add", { name: "Personal", view: [], edit: [] }));
    if (what === "baccess") return this._budgetForm(this._payload.budgets.find((b) => b.id === id));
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
    if (what === "new" && kind === "transfer") return this._transferForm();
    if (what === "new" && kind === "creditcard") return this._form("loan", { card: true, mode: "carry", rows: [], day: undefined });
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
      if (kind === "transfer") return this._transferForm(item);
      if (kind === "income" && item.transfer) return this._inboundForm(item);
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
    try { this._apply(await this._call(type)); }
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
    try { this._past_imports = await this._call("history", change); }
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
    body.append("budget", this._current() || "");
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
    }, item ? () => this._change("delete", { kind: "holding", id: item.id }) : null, item ? { kind: "holding", id: item.id } : null);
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

  _dialog(title, fields, onSave, onDelete, move) {
    const p = this._payload, here = this._current();
    const homes = p ? p.budgets.filter((b) => b.level === "edit") : [];
    if (move && p?.is_owner && homes.length > 1) fields += `<label>Belongs to<select name="belongs">${homes.map((b) => `<option value="${b.id}" ${b.id === here ? "selected" : ""}>${esc(b.name)}</option>`).join("")}</select></label>`;
    const dlg = document.createElement("dialog");
    dlg.innerHTML = `<form><h2>${esc(title)}</h2><p class="error" hidden></p>${fields}
      <div class="actions">${onDelete ? `<button type="button" class="danger">Delete</button>` : ""}<button type="button" class="cancel">Cancel</button><button type="submit" class="primary">Save</button></div></form>`;
    this.shadowRoot.querySelector(".wrap").append(dlg);
    const close = () => { dlg.remove(); this._render(); };
    const run = async (fn) => {
      try { await fn(); close(); }
      catch (err) { const p = dlg.querySelector(".error"); p.textContent = err.message; p.hidden = false; }
    };
    dlg.querySelector("form").addEventListener("submit", (ev) => {
      ev.preventDefault();
      const els = dlg.querySelector("form").elements;
      run(async () => {
        await onSave(els);
        const to = els.namedItem("belongs");
        if (move && to && to.value !== here) await this._manage("move", { from: here, to: to.value, kind: move.kind, id: move.id });
      });
    });
    dlg.querySelector(".cancel").addEventListener("click", close);
    dlg.addEventListener("cancel", (ev) => { ev.preventDefault(); close(); });
    const del = dlg.querySelector(".actions .danger");
    if (del) del.addEventListener("click", () => {
      if (!del.dataset.sure) { del.dataset.sure = "1"; del.textContent = "Tap again to delete"; return; }
      run(onDelete);
    });
    const mode = dlg.querySelector("select[name=mode]");
    if (mode) mode.addEventListener("change", () => { dlg.querySelector(".carryonly").hidden = mode.value === "full"; });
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
        known ? () => this._change("delete", { kind, id: item.id }) : null, known ? { kind, id: item.id } : null);
    }
    if (kind === "bill" || kind === "income") {
      const month = this._data.month;
      fields += this._moneyField("Usual amount", "amount", i.amount, `min="0" required`)
        + day(kind === "bill" ? "Day of month it is paid" : "Day of month it arrives")
        + `<label>How often<select name="every">${Object.entries(FREQ).map(([v, l]) => `<option value="${v}" ${Number(v) === (i.every || 1) ? "selected" : ""}>${l}</option>`).join("")}</select></label>`
        + this._field("A month it falls due (only matters if not monthly)", "anchor", i.anchor || month, `type="month" required`)
        + this._spanFields(i)
        + (kind === "bill" ? this._pocketSelect(i.pocket) : "")
        + (kind === "bill" ? `<label class="toggle"><span>Retrieve from Energy dashboard (electricity)</span><input type="checkbox" role="switch" name="linked" ${i.source === "energy" ? "checked" : ""}></label>
          <div class="linked" ${i.source === "energy" ? "" : "hidden"}>${i.estimate ? `<p class="sub good">${esc(i.estimate)}: ${this._money(i.month_amount)}</p>` : ""}`
          + this._moneyField("If estimated: standing charges and levies per bill", "extra", i.extra || null, `min="0"`)
          + `<label><input type="checkbox" name="export" ${i.export === false ? "" : "checked"}>If estimated: take off export credit</label>
             <p class="sub">The usual amount above is only used when no estimate is available.</p></div>` : "")
        + (item && item.due_this_month ? this._moneyField(this._monthOnly(), "month_amount", item.amount_changed ? item.month_amount : null, `min="0"`) : "");
    } else if (kind === "loan") {
      const row = item && (item.rows.find((r) => r.period === this._data.month) || item.rows[0]);
      const taken = row ? row.paid : null;
      const full = i.card && i.mode === "full";
      fields += (i.card ? this._moneyField("Balance owed today (the statement amount if you pay in full)", "balance", i.balance, `min="0" required`)
          + this._moneyField("Credit limit (optional)", "limit", i.limit || null, `min="0"`)
          + `<label>How do you pay it<select name="mode"><option value="carry" ${full ? "" : "selected"}>A fixed amount each month, keeping a balance</option><option value="full" ${full ? "selected" : ""}>The statement in full each month</option></select></label>`
          : this._moneyField("Amount still owed today", "balance", i.balance, `min="0" required`))
        + `<div class="carryonly" ${full ? "hidden" : ""}>${this._moneyField(i.card ? "Fixed monthly payment" : "Monthly payment", "payment", i.payment, `min="0" ${i.card ? "" : "required"}`)}</div>`
        + this._field("Interest rate (% per year)", "rate", i.rate ?? (i.card ? 0 : undefined), `type="number" step="0.001" min="0" max="100" inputmode="decimal" required`)
        + day("Day of month it is paid") + (i.card ? `<p class="sub" style="margin:-6px 0 0">A card is paid on exactly this day, weekends included.</p>` : "")
        + this._spanFields(i)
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
    const noun = kind === "loan" && i.card ? "credit card" : { bill: "bill", income: "income", loan: "loan", savings: "savings" }[kind];
    this._dialog(`${saved ? "Edit" : "Add"} ${noun}`, fields, async (f) => {
      const next = { name: f.name.value };
      if (saved) next.id = item.id;
      if (kind === "bill" || kind === "income") {
        Object.assign(next, { amount: toCents(f.amount.value), day: Number(f.day.value), every: Number(f.every.value), anchor: f.anchor.value, starts: f.starts.value, ends: f.ends.value });
        if (kind === "bill") next.pocket = f.pocket ? f.pocket.value || null : (item && item.pocket) || null;
        if (kind === "bill" && f.linked.checked) Object.assign(next, { source: "energy", extra: toCents(f.extra.value || 0), export: f.export.checked });
      } else if (kind === "loan") {
        Object.assign(next, { starts: f.starts.value, ends: f.ends.value, balance: toCents(f.balance.value), payment: toCents(f.payment.value || 0), rate: Number(f.rate.value), day: Number(f.day.value), taken: f.taken.value ? f.taken.value === "yes" : null });
        if (i.card) {
          Object.assign(next, { card: true, mode: f.mode.value, limit: toCents(f.limit.value || 0) });
          if (next.mode === "carry" && !f.payment.value) throw new Error("Enter the fixed monthly payment, or choose to pay the statement in full.");
        }
        next.pocket = f.pocket ? f.pocket.value || null : (item && item.pocket) || null;
      } else {
        Object.assign(next, { save_day: Number(f.save_day.value || 0), rate: Number(f.rate.value || 0), dirt: f.dirt.checked, balance: toCents(f.balance.value), target: toCents(f.target.value || 0), target_date: f.target_date.value, monthly: toCents(f.monthly.value || 0) });
      }
      await this._change("save", { kind, item: next });
      if (f.month_amount) await this._change("set_month_amount", { kind, id: item.id, period: item.period, amount: f.month_amount.value === "" ? null : toCents(f.month_amount.value) });
      if (this._tab === "import") await this._history({});
    }, saved ? () => this._change("delete", { kind, id: item.id }) : null, saved ? { kind, id: item.id } : null);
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
    const others = this._payload.budgets.filter((b) => b.id !== this._current());
    fields += `<div class="lines">${(i.payments || [{}]).map(line).join("")}</div>`
      + (pcp ? "" : `<button type="button" class="more">Add another payment</button>`)
      + this._moneyField(pcp ? "Saved towards the balloon so far" : "Saved towards these payments so far", "saved", i.saved || 0, `min="0" required`)
      + (others.length ? `<label>${pcp ? "Balloon savings paid from" : "Savings paid from"}<select name="save_from"><option value="">This budget</option>${others.map((b) => `<option value="${b.id}" ${b.id === i.save_from ? "selected" : ""}>${esc(b.name)}</option>`).join("")}</select></label><p class="sub">Choose another budget if the money you put aside comes from there. It then counts against that budget, which sees only the amount and the date.</p>` : "")
      + this._interestFields(i);
    const noun = pcp ? "car PCP" : "payment plan";
    this._dialog(`${item ? "Edit" : "Add"} ${noun}`, fields, async (f) => {
      const next = { type, name: f.namedItem("name").value, saved: toCents(f.namedItem("saved").value), rate: Number(f.namedItem("rate").value || 0), dirt: f.namedItem("dirt").checked, save_day: Number(f.namedItem("save_day").value || 0) };
      if (item) next.id = item.id;
      next.save_from = f.namedItem("save_from") ? f.namedItem("save_from").value : "";
      if (pcp) next.pocket = f.namedItem("pocket") ? f.namedItem("pocket").value || null : (item && item.pocket) || null;
      if (pcp) Object.assign(next, { monthly: toCents(f.namedItem("monthly").value), day: Number(f.namedItem("day").value), last_month: f.namedItem("last_month").value, taken: parse(f.namedItem("taken").value) });
      next.payments = [...this.shadowRoot.querySelectorAll("dialog fieldset")].map((set) => ({
        id: set.dataset.id || null, date: set.querySelector("[name=date]").value,
        amount: toCents(set.querySelector("[name=amount]").value), paid: parse(set.querySelector("[name=paid]").value),
      }));
      await this._change("save", { kind: "plan", item: next });
    }, item ? () => this._change("delete", { kind: "plan", id: item.id }) : null, item ? { kind: "plan", id: item.id } : null);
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
        const r = await this._call("simulate", { args: {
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
