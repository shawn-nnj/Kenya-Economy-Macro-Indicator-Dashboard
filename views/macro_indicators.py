import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared import section, reset_button
from theme import page_css, CARD, TEXT, MUTED, TEAL, TEAL_LIGHT, AMBER, RED as T_RED, GRID, ZERO

st.markdown(page_css("Filters"), unsafe_allow_html=True)

BLUE, LIGHT, GREY, DARK, RED = TEAL, AMBER, "#4B5563", MUTED, T_RED
SLATE = "#94A3B8"
TARGET_LO, TARGET_HI = 2.5, 7.5          # CBK inflation target band (5% +/- 2.5 pp)
CFG = {"displayModeBar": False}          # hide the Plotly toolbar so it never covers the data

# column, label, unit, divisor
INDICATORS = [
    ("inflation", "Inflation Rate", "%", 1),
    ("cbr", "Central Bank Rate (CBR)", "%", 1),
    ("usdkes", "Exchange Rate (KSh per US$)", "KSh", 1),
    ("reserves", "Forex Reserves", "US$ m", 1),
    ("import_cover", "Import Cover", "months", 1),
    ("remittances", "Diaspora Remittances", "US$ m", 1),
    ("psc", "Private Sector Credit", "KSh tn", 1e6),
    ("loans", "Banking Gross Loans", "KSh bn", 1),
    ("npl", "Banking Gross NPLs", "KSh bn", 1),
    ("horti", "Horticulture Exports (Value)", "KSh bn", 1e3),
    ("crude", "Crude Oil Price (Murban)", "US$ per barrel", 1),
    ("petrol", "Petrol Pump Price", "KSh per litre", 1),
    ("diesel", "Diesel Pump Price", "KSh per litre", 1),
    ("kerosene", "Kerosene Pump Price", "KSh per litre", 1),
    ("lpg", "LPG Price (13 kg cylinder)", "KSh per 13 kg", 1),
    ("energy_infl", "Energy Inflation", "%", 1),
]
LABELS = {c: l for c, l, u, dv in INDICATORS}


@st.cache_data
def load(stamp):          # stamp = file date, so new data is picked up after a redeploy
    return pd.read_csv("monthly.csv", index_col=0, parse_dates=True)


m = load(os.path.getmtime("monthly.csv"))
first_date, last_date = m.index.min(), m.index.max()

# latest month with data for each indicator, and where it comes from
SOURCES = {
    "inflation": "KNBS / CBK (Monthly Economic Indicators, table 1.1)",
    "cbr": "CBK (table 2.3)",
    "usdkes": "CBK (table 4.2, monthly average)",
    "reserves": "CBK (table 4.3). Official reserves",
    "import_cover": "CBK (table 4.3). Based on a 36-month average of imports",
    "remittances": "CBK Diaspora Remittances",
    "psc": "CBK (table 2.1a)",
    "loans": "CBK (table 5.1)",
    "npl": "CBK (table 5.1)",
    "horti": "KNBS (table 3.1)",
    "crude": "KNBS (table 3.1). Monthly average, Abu Dhabi FOB",
    "petrol": "KNBS (table 3.1). Average retail price",
    "diesel": "KNBS (table 3.1). Average retail price",
    "kerosene": "KNBS (table 3.1). Average retail price",
    "lpg": "KNBS (table 3.1). Average retail price",
    "energy_infl": "KNBS / CBK (table 1.1). 12-month change in the energy index",
    "debt_dom": "National Treasury / CBK (table 7.1)",
    "debt_ext": "National Treasury / CBK (table 7.1)",
}
COVERAGE = {c: m[c].last_valid_index() for c in m.columns}


def mon(d):
    return d.strftime("%b %Y")


def md(text):
    """escape $ so Streamlit does not read 'US$ ... US$' as a maths formula"""
    return text.replace("$", r"\$")


def xs(s):
    return [d.strftime("%Y-%m-%d") for d in s.index]


def ys(s):
    return [float(v) for v in s.values]


# ---------- filters ----------
st.sidebar.header("Macro Indicators")
st.sidebar.markdown("**Period**")
labels = [mon(d) for d in m.index]
a, b = st.sidebar.select_slider("Period", options=labels, value=(labels[0], labels[-1]),
                                label_visibility="collapsed", key="mi_period")
reset_button({"mi_period": (labels[0], labels[-1]), "mi_col": INDICATORS[0][0]},
             key="mi_reset", where=st.sidebar)
start, end = m.index[labels.index(a)], m.index[labels.index(b)]
if start >= end:
    st.warning("Choose a period of at least two months.")
    st.stop()


def series(col):
    return m[col].loc[start:end].dropna()


def latest(col):
    """latest value in the period, and the value 12 months earlier (or None)"""
    s = series(col)
    if s.empty:
        return None, None, None
    d, v = s.index[-1], float(s.iloc[-1])
    prev_d = (d - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0)
    v0 = m[col].dropna().get(prev_d)
    return d, v, (None if v0 is None else float(v0))


def base_layout(fig, height=380):
    fig.update_layout(
        font=dict(color=TEXT), paper_bgcolor=CARD, plot_bgcolor=CARD,
        height=height, margin=dict(l=80, r=20, t=30, b=40),
        legend=dict(orientation="h", y=1.12, x=0),
        xaxis=dict(type="date", showgrid=False, color=TEXT, tickformat="%b %Y"),
        yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, color=TEXT,
                   tickformat=",", automargin=True, title_standoff=12))
    return fig


def pad(fig, values, below=0.10, above=0.14, floor=None):
    """add head-room so point labels are never clipped or sitting on the plot edge"""
    lo, hi = min(values), max(values)
    span = (hi - lo) or abs(hi) or 1
    bottom = lo - below * span
    if floor is not None:
        bottom = max(floor, bottom)
    fig.update_yaxes(range=[bottom, hi + above * span])

def callout(fig, x, y, text, ax=0, ay=-40):
    """label in a white box on a short leader line, so the data line can't hide it"""
    fig.add_annotation(x=x.strftime("%Y-%m-%d"), y=y, text=text, showarrow=True,
                       arrowhead=0, arrowwidth=1, arrowcolor=BLUE, ax=ax, ay=ay,
                       bgcolor=CARD, bordercolor=BLUE, borderwidth=1, borderpad=3,
                       font=dict(size=12, color=TEAL_LIGHT))

# ---------- header ----------
st.title(":material/monitoring: Macro Indicators: Prices, Rates, Currency and External Position")
_core_last = max(COVERAGE[c] for c in ("inflation", "cbr", "usdkes", "psc"))
st.caption(f"Monthly indicators for Kenya, {mon(start)} to {mon(end)}. Most series are updated "
           f"to {mon(_core_last)}; remittances to {mon(COVERAGE['remittances'])}. "
           "Each indicator's latest month is listed under Data coverage at the bottom.")

# ---------- KPI cards ----------
st.subheader("Key Macro Economic Indicators")
st.caption("The most recent month in the selected period, compared with the previous year.")

c1, c2, c3, c4 = st.columns(4)

d, v, v0 = latest("inflation")
if d is not None:
    c1.metric(f":material/local_offer: Inflation, {mon(d)}", f"{v:.1f}%",
              None if v0 is None else f"{v - v0:+.1f} pp vs a year ago",
              delta_color="inverse",
              help="Annual change in consumer prices. The CBK target band is 2.5% to 7.5%. "
                   "Green means inflation fell.")
d, v, v0 = latest("cbr")
if d is not None:
    c2.metric(f":material/percent: Central Bank Rate, {mon(d)}", f"{v:.1f}%",
              None if v0 is None else f"{v - v0:+.1f} pp vs a year ago",
              delta_color="off",
              help="The CBK's policy interest rate. It sets the direction of borrowing costs.")
d, v, v0 = latest("usdkes")
if d is not None:
    c3.metric(md(f":material/currency_exchange: KSh per US$, {mon(d)}"), f"{v:.1f}",
              None if v0 is None else f"{(v / v0 - 1) * 100:+.1f}% vs a year ago",
              delta_color="inverse",
              help=md("Shillings needed to buy one US dollar. A lower number means a stronger "
                      "shilling, shown in green."))
d, v, v0 = latest("import_cover")
if d is not None:
    c4.metric(f":material/shield: Import Cover, {mon(d)}", f"{v:.1f} months",
              None if v0 is None else f"{v - v0:+.1f} months vs a year ago",
              help="How many months of imports the Central Bank's reserves could pay for.")

st.write("")

# ---------- chart 1: inflation against CBR ----------
s_inf, s_cbr = series("inflation"), series("cbr")
with st.container(key="card_inflation"):
    if s_inf.empty:
        st.info("No inflation data in this period.")
    else:
        pk_d, pk = s_inf.idxmax(), float(s_inf.max())
        n_hi = int((s_inf > TARGET_HI).sum())
        if n_hi == 0:
            t1 = (f"Inflation stayed inside the {TARGET_LO}% to {TARGET_HI}% target band "
                  f"throughout; it peaked at {pk:.1f}% in {mon(pk_d)}.")
        else:
            t1 = (f"Inflation was above the {TARGET_HI}% ceiling in {n_hi} of {len(s_inf)} "
                  f"months, peaking at {pk:.1f}% in {mon(pk_d)}.")
        fig = go.Figure()
        fig.add_hrect(y0=TARGET_LO, y1=TARGET_HI, fillcolor="rgba(45,212,191,0.10)",
                      line_width=0, layer="below")
        fig.add_annotation(xref="paper", x=0.005, yref="y", y=TARGET_HI,
                           text=f"CBK target band {TARGET_LO}% to {TARGET_HI}%",
                           showarrow=False, xanchor="left", yanchor="bottom",
                           font=dict(size=11, color=DARK))
        if not s_cbr.empty:
            fig.add_trace(go.Scatter(x=xs(s_cbr), y=ys(s_cbr), name="Central Bank Rate",
                                     line=dict(color=AMBER, width=2, shape="hv")))
        fig.add_trace(go.Scatter(x=xs(s_inf), y=ys(s_inf), name="Inflation",
                                 line=dict(color=BLUE, width=3)))
        fig.add_trace(go.Scatter(x=[pk_d.strftime("%Y-%m-%d")], y=[pk],
                                 mode="markers+text", text=[f"{pk:.1f}%"],
                                 textposition="top center", textfont=dict(size=12, color=TEAL_LIGHT),
                                 showlegend=False, cliponaxis=False,
                                 marker=dict(color=BLUE, size=9)))
        base_layout(fig, 400)
        fig.update_yaxes(ticksuffix="%")
        pad(fig, ys(s_inf) + ys(s_cbr) + [TARGET_LO, TARGET_HI], floor=0)
        section(":material/query_stats: Inflation and the Policy Rate",
                "How fast consumer prices are rising (teal) against the CBK's target band "
                "(shaded) and the Central Bank Rate (amber). When inflation is above the band, "
                "the CBK usually raises the rate.", t1)
        st.plotly_chart(fig, theme=None, config=CFG)

left, right = st.columns(2)

# ---------- chart 2: exchange rate ----------
s_fx = series("usdkes")
with left.container(key="card_fx"):
    if s_fx.empty:
        st.info("No exchange-rate data in this period.")
    else:
        lo_d, hi_d = s_fx.idxmax(), s_fx.index[-1]
        if lo_d == hi_d:
            t2 = (f"The shilling is at its weakest in this period: "
                  f"KSh {s_fx.max():.0f} per US$ in {mon(lo_d)}.")
        else:
            t2 = (f"The shilling was weakest at KSh {s_fx.max():.0f} per US$ in {mon(lo_d)}; "
                  f"KSh {s_fx.iloc[-1]:.0f} in {mon(hi_d)}.")
        fig = go.Figure(go.Scatter(x=xs(s_fx), y=ys(s_fx), line=dict(color=BLUE, width=3),
                                   name="KSh per US$"))
        pts = [lo_d] if lo_d == hi_d else [lo_d, hi_d]
        fig.add_trace(go.Scatter(x=[p.strftime("%Y-%m-%d") for p in pts],
                                 y=[float(s_fx[p]) for p in pts], mode="markers",
                                 showlegend=False, marker=dict(color=BLUE, size=9)))
        callout(fig, lo_d, float(s_fx.max()), f"Weakest: {s_fx.max():.0f}", ax=0, ay=-45)
        if lo_d != hi_d:
            callout(fig, hi_d, float(s_fx.iloc[-1]), f"Latest: {s_fx.iloc[-1]:.0f}", ax=-60, ay=45)
        base_layout(fig)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title_text="KSh per US$ (higher = weaker shilling)")
        pad(fig, ys(s_fx), below=0.25, above=0.25)
        section(":material/currency_exchange: Shilling Exchange Rate",
                "How many shillings one US dollar buys. A higher line means a weaker shilling, "
                "which makes imports and dollar debt more expensive.", t2, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

# ---------- chart 3: remittances (rolling 12-month total) ----------
allr = m["remittances"].dropna()
roll = (allr.rolling(12).sum() / 1000).dropna()          # US$ bn, last 12 months
s_rem = roll.loc[start:end]
with right.container(key="card_rem"):
    if s_rem.empty:
        st.info("No remittance data in this period.")
    else:
        d_last, v_last = s_rem.index[-1], float(s_rem.iloc[-1])
        prev_d = (d_last - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0)
        t3 = f"Remittances totalled USD {v_last:.1f} bn in the 12 months to {mon(d_last)}"
        if prev_d in roll.index:
            t3 += f", {(v_last / float(roll[prev_d]) - 1) * 100:+.0f}% on the year before."
        else:
            t3 += "."
        fig = go.Figure(go.Scatter(x=xs(s_rem), y=ys(s_rem), line=dict(color=BLUE, width=3),
                                   fill="tozeroy", fillcolor="rgba(45,212,191,0.12)",
                                   name="12-month total (US$ bn)"))
        pts = [s_rem.index[0], d_last] if len(s_rem) > 1 else [d_last]
        fig.add_trace(go.Scatter(x=[p.strftime("%Y-%m-%d") for p in pts],
                                 y=[float(s_rem[p]) for p in pts], mode="markers",
                                 showlegend=False, marker=dict(color=BLUE, size=9)))
        if len(pts) > 1:
            callout(fig, pts[0], float(s_rem.iloc[0]), f"{s_rem.iloc[0]:.1f} bn", ax=0, ay=-40)
        callout(fig, d_last, v_last, f"Latest: {v_last:.1f} bn", ax=-60, ay=-40)
        base_layout(fig)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title_text="US$ billion, last 12 months", rangemode="tozero")
        pad(fig, ys(s_rem) + [0], below=0, above=0.25)
        section(":material/send_money: Diaspora Remittances",
                "Money sent home by Kenyans abroad, a major source of foreign currency. "
                "Each point adds up the previous 12 months, which smooths out month-to-month "
                "swings. Monthly figures are in the Indicator Explorer below.", t3, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

left2, right2 = st.columns(2)

# ---------- chart 4: public debt ----------
debt = (m[["debt_dom", "debt_ext"]].loc[start:end].dropna()) / 1e6      # KSh trillion
with left2.container(key="card_debt"):
    if debt.empty:
        st.info("No public-debt data in this period.")
    else:
        tot = debt.sum(axis=1)
        ext_share = float(debt["debt_ext"].iloc[-1] / tot.iloc[-1] * 100)
        t4 = (f"Public debt was KSh {tot.iloc[-1]:.1f} tn in {mon(tot.index[-1])}; "
              f"{ext_share:.0f}% is external.")
        if len(tot) > 1:
            grow = (tot.iloc[-1] / tot.iloc[0] - 1) * 100
            word = "up" if grow >= 0 else "down"
            t4 = (f"Public debt was KSh {tot.iloc[-1]:.1f} tn in {mon(tot.index[-1])}, "
                  f"{word} {abs(grow):.0f}% since {mon(tot.index[0])}; "
                  f"{ext_share:.0f}% is external.")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs(debt), y=ys(debt["debt_dom"]), name="Domestic",
                                 stackgroup="d", line=dict(color=BLUE, width=0.5),
                                 fillcolor=BLUE))
        fig.add_trace(go.Scatter(x=xs(debt), y=ys(debt["debt_ext"]), name="External",
                                 stackgroup="d", line=dict(color=LIGHT, width=0.5),
                                 fillcolor=LIGHT))
        base_layout(fig)
        fig.update_yaxes(title_text="KSh trillion")
        section(":material/account_balance: Public Debt",
                "Total public debt owed by the government, split between domestic lenders "
                "(teal) and external lenders (amber).", t4, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

# ---------- chart 5: reserves ----------
s_res = series("reserves")
with right2.container(key="card_res"):
    if s_res.empty:
        st.info("No reserves data in this period.")
    else:
        lo_d, last_d = s_res.idxmin(), s_res.index[-1]
        if lo_d == last_d:
            t5 = (f"Forex reserves are at their lowest in this period: "
                  f"USD {s_res.min() / 1000:.1f} bn in {mon(lo_d)}.")
        else:
            t5 = (f"Forex reserves were lowest at USD {s_res.min() / 1000:.1f} bn in "
                  f"{mon(lo_d)}; USD {s_res.iloc[-1] / 1000:.1f} bn in {mon(last_d)}.")
        fig = go.Figure(go.Scatter(x=xs(s_res), y=ys(s_res), line=dict(color=BLUE, width=3),
                                   name="Reserves (US$ m)"))
        pts = [lo_d] if lo_d == last_d else [lo_d, last_d]
        fig.add_trace(go.Scatter(x=[p.strftime("%Y-%m-%d") for p in pts],
                                 y=[float(s_res[p]) for p in pts], mode="markers",
                                 showlegend=False, marker=dict(color=BLUE, size=9)))
        callout(fig, lo_d, float(s_res.min()), f"Lowest: {s_res.min() / 1000:.1f} bn", ax=0, ay=50)
        if lo_d != last_d:
            callout(fig, last_d, float(s_res.iloc[-1]),
                    f"Latest: {s_res.iloc[-1] / 1000:.1f} bn", ax=-60, ay=-50)
        base_layout(fig)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title_text="US$ million")
        pad(fig, ys(s_res), below=0.30, above=0.25)
        section(":material/savings: Foreign Exchange Reserves",
                "US dollars held by the central bank. They cushion the shilling and pay for "
                "imports; labels show the lowest point and the latest reading.", t5, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

# ---------- petroleum ----------
left3, right3 = st.columns(2)
FUELS = [("petrol", "Petrol", TEAL), ("diesel", "Diesel", AMBER), ("kerosene", "Kerosene", SLATE)]
with left3.container(key="card_pump"):
    pump = m[[c for c, *_ in FUELS]].loc[start:end].dropna(how="all")
    if pump.empty:
        st.info("No fuel-price data in this period (CBK reports start in Jul 2024).")
    else:
        d_p = pump["petrol"].dropna().index[-1]
        v_p = float(pump["petrol"].dropna().iloc[-1])
        prev = m["petrol"].dropna().get((d_p - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0))
        t6 = f"Petrol retailed at KSh {v_p:.0f} per litre in {mon(d_p)}"
        t6 += "." if prev is None else f", {(v_p / float(prev) - 1) * 100:+.0f}% on a year earlier."
        fig = go.Figure()
        for c, nm, col_ in FUELS:
            sc = pump[c].dropna()
            fig.add_trace(go.Scatter(x=xs(sc), y=ys(sc), name=nm, mode="lines",
                                     line=dict(color=col_, width=3, shape="hv")))
        base_layout(fig)
        fig.update_layout(showlegend=True)
        fig.update_yaxes(title_text="KSh per litre")
        pad(fig, [float(v) for v in pump.stack().values], below=0.10, above=0.12)
        section(":material/local_gas_station: Fuel Pump Prices",
                "Average retail price of petrol, diesel and kerosene. Pump prices are reset "
                "monthly, so the lines move in steps.", t6, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

s_oil = series("crude")
with right3.container(key="card_crude"):
    if s_oil.empty:
        st.info("No crude-oil data in this period (CBK reports start in Jul 2024).")
    else:
        pk_d, pk = s_oil.idxmax(), float(s_oil.max())
        t7 = (f"Crude averaged USD {float(s_oil.iloc[-1]):.0f} a barrel in {mon(s_oil.index[-1])}; "
              f"the period high was USD {pk:.0f} in {mon(pk_d)}.")
        fig = go.Figure(go.Scatter(x=xs(s_oil), y=ys(s_oil), line=dict(color=BLUE, width=3),
                                   name="US$ per barrel"))
        pts = [pk_d] if pk_d == s_oil.index[-1] else [pk_d, s_oil.index[-1]]
        fig.add_trace(go.Scatter(x=[p.strftime("%Y-%m-%d") for p in pts],
                                 y=[float(s_oil[p]) for p in pts], mode="markers",
                                 showlegend=False, marker=dict(color=BLUE, size=9)))
        callout(fig, pk_d, pk, f"High: {pk:.0f}", ax=0, ay=-40)
        if len(pts) > 1:
            callout(fig, pts[1], float(s_oil.iloc[-1]), f"Latest: {s_oil.iloc[-1]:.0f}", ax=60, ay=-40)
        base_layout(fig)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title_text="US$ per barrel")
        pad(fig, ys(s_oil), below=0.15, above=0.25)
        section(":material/oil_barrel: Crude Oil Price",
                "World oil price (Murban, Abu Dhabi), which drives Kenya's import bill and, "
                "with the shilling, the pump price.", t7, min_h=130)
        st.plotly_chart(fig, theme=None, config=CFG)

# ---------- explorer: any indicator ----------
with st.container(key="card_explorer"):
    section(":material/travel_explore: Indicator Explorer",
            "Pick any of the indicators below to see how it moved over the "
            "selected period.")
    col = st.selectbox("Choose an indicator", [c for c, *_ in INDICATORS],
                       format_func=lambda c: LABELS[c], key="mi_col")
    _, label, unit, div = next(i for i in INDICATORS if i[0] == col)
    s = series(col) / div
    if s.empty:
        st.info("No data for this indicator in the selected period.")
    else:
        d_last = s.index[-1]
        prev_d = (d_last - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0)
        raw = m[col].dropna() / div
        v_last = float(s.iloc[-1])
        tail = ""
        if prev_d in raw.index:
            v_prev = float(raw[prev_d])
            if unit == "%":                                   # rates: change in points
                diff = v_last - v_prev
                tail = (", unchanged from last year" if abs(diff) < 0.05
                        else f", {'up' if diff > 0 else 'down'} {abs(diff):.1f} pp from last year")
            elif v_prev != 0:
                chg = (v_last / v_prev - 1) * 100
                tail = (", unchanged from last year" if abs(chg) < 0.05
                        else f", {'up' if chg > 0 else 'down'} {abs(chg):.1f}% from last year")
        fmt = f"{v_last:,.1f}" if v_last < 1000 else f"{v_last:,.0f}"
        if unit == "%":
            shown = f"{fmt}%"
        elif unit.startswith(("KSh", "US$")):
            cur, _, rest = unit.partition(" ")
            shown = f"{cur} {fmt} {rest}".strip()
        else:
            shown = f"{fmt} {unit}"
        st.markdown(md(f"**{label}: {shown} in {mon(d_last)}{tail}.**"))
        fig = go.Figure(go.Scatter(x=xs(s), y=ys(s), line=dict(color=BLUE, width=3),
                                   name=label))
        fig.add_trace(go.Scatter(x=[d_last.strftime("%Y-%m-%d")], y=[v_last],
                                 mode="markers", showlegend=False,
                                 marker=dict(color=BLUE, size=9)))
        _chg = tail.lstrip(", ").replace("from last year", "vs a year ago") or "no year-ago figure"
        callout(fig, d_last, v_last, f"Latest: {shown}<br>{_chg}", ax=-90, ay=-55)
        base_layout(fig, 360)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title_text=unit)
        pad(fig, ys(s), above=0.35)
        st.plotly_chart(fig, theme=None, config=CFG)

# ---------- data coverage ----------
with st.expander("Data coverage and sources"):
    cov = pd.DataFrame({
        "Indicator": [LABELS[c] for c, *_ in INDICATORS],
        "Latest month": [mon(COVERAGE[c]) for c, *_ in INDICATORS],
        "Source": [SOURCES[c] for c, *_ in INDICATORS]})
    st.dataframe(cov, hide_index=True, width="stretch")

st.caption("Source: Central Bank of Kenya Monthly Economic Indicators (to August 2026) and "
           "Diaspora Remittances, Kenya National Bureau of Statistics and The National Treasury. "
           "Inflation target band: 5% +/- 2.5 percentage points. Months with no published "
           "figure are left blank, not estimated.")