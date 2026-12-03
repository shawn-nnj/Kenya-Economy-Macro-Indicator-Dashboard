import os
import textwrap

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared import section, display_name, reset_button
from theme import (page_css, CARD, TEXT, MUTED, TEAL, AMBER, RED as T_RED, GREY as T_GREY,
                   GRID, ZERO)

st.markdown(page_css("Menu"), unsafe_allow_html=True)

BLUE, GREY, RED = TEAL, T_GREY, T_RED
YEARS = list(range(2017, 2026))
LAST = YEARS[-1]
CHART_H = 820


# ---------- data ----------
@st.cache_data
def load(stamp):          # stamp = file date, so new data is picked up after a redeploy
    def get(name):
        return pd.read_csv(f"{name}.csv").set_index("Industry")
    contrib, nom = get("contrib"), get("nom")
    gdp = pd.read_csv("gdp.csv").set_index("Year")["GDP at market prices"]
    for d in (contrib, nom):
        d.columns = [int(c) for c in d.columns]
    nom = nom.loc[nom.index.isin(contrib.index)]
    return contrib, nom, gdp


contrib, nom, gdp = load(os.path.getmtime("contrib.csv"))


def kpi_name(name, limit=None):
    return display_name(name)                     # full name, never cut


def axis_name(name, width=36):
    return "<br>".join(textwrap.wrap(display_name(name), width))   # wrap long names, don't cut


def growth_of(y):
    return (gdp[y] / gdp[y - 1] - 1) * 100 if (y - 1) in gdp.index else None


# ---------- header + clickable year ----------
st.title(":material/trending_up: Growth Drivers: What Moved Kenya's GDP")
st.caption("Which sectors pushed Kenya's economy forward each year, and which held it back. "
           "Pick a year to update every number and chart below.")

# ---- year picker: 2023 to 2025 always visible, 2017-2022 slide out on click ----
RECENT = [y for y in YEARS if y >= 2023]   # always visible
EARLY = [y for y in YEARS if y < 2023]
st.session_state.setdefault("gd_year", LAST)             # the one selected year
st.session_state.setdefault("gd_early_open", False)      # are the earlier years showing?


def _pick(group):
    key = "gd_year_" + group
    other = "gd_year_early" if group == "recent" else "gd_year_recent"
    v = st.session_state[key]
    if v is None:                                        # clicking the selected year again keeps it selected
        st.session_state[key] = st.session_state["gd_year"]
        return
    st.session_state["gd_year"] = v
    st.session_state[other] = None
    if group == "early":
        st.session_state["gd_early_open"] = True


def _toggle_early():
    st.session_state["gd_early_open"] = not st.session_state["gd_early_open"]


# keep both controls in step with the one selected year
_y = st.session_state["gd_year"]
st.session_state["gd_year_recent"] = _y if _y in RECENT else None
st.session_state["gd_year_early"] = _y if _y in EARLY else None

_open = st.session_state["gd_early_open"]
st.markdown(f"""
<style>
.st-key-gd_early {{
    overflow: hidden;
    max-width: {"640px" if _open else "0px"};
    opacity: {1 if _open else 0};
    pointer-events: {"auto" if _open else "none"};
    transition: max-width .5s ease, opacity .4s ease;
}}
.st-key-gd_early > * {{ min-width: max-content; }}
/* 2023 to 2025 and Reset stay pinned to the far right and never move */
.st-key-gd_right {{ margin-left: auto; }}
</style>
""", unsafe_allow_html=True)

with st.container(horizontal=True, vertical_alignment="center", key="gd_row"):
    with st.container(horizontal=True, vertical_alignment="center", width="content", key="gd_left"):
        st.button("Earlier years" if not _open else "Hide earlier years", key="gd_early_btn",
                  on_click=_toggle_early, icon=":material/history:")
        with st.container(key="gd_early", width="content"):
            st.segmented_control("Earlier years", EARLY, key="gd_year_early", on_change=_pick,
                                 args=("early",), label_visibility="collapsed")
    with st.container(horizontal=True, vertical_alignment="center", width="content", key="gd_right"):
        st.segmented_control("Recent years", RECENT, key="gd_year_recent", on_change=_pick,
                             args=("recent",), label_visibility="collapsed")
        reset_button({"gd_year": LAST, "gd_early_open": False}, key="gd_reset")

year = st.session_state["gd_year"]

st.subheader(f"{year} at a Glance")
st.caption("Headline numbers for the selected year, compared with the year before.")

# ---------- numbers for the selected year ----------
c_year = contrib[year].dropna().sort_values(ascending=False)
g, g_prev = growth_of(year), growth_of(year - 1)
nom_now = nom[year].sum() / 1e6
nom_prev = nom[year - 1].sum() / 1e6 if (year - 1) in nom.columns else None
lead_name, lead_val = c_year.index[0], float(c_year.iloc[0])
worst_name, worst_val = c_year.index[-1], float(c_year.iloc[-1])
top4 = float(c_year.head(4).sum())

# ---------- KPI cards ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric(":material/trending_up: Real GDP Growth", f"{g:.1f}%",
          f"{g - g_prev:+.1f} pp vs {year - 1}" if g_prev is not None else "First year in series",
          delta_color="normal" if g_prev is not None else "off",
          help="Growth in GDP after removing the effect of price changes.")
k2.metric(":material/payments: Nominal GDP", f"KSh {nom_now:.1f} tn",
          f"{(nom_now / nom_prev - 1) * 100:+.1f}% vs {year - 1}" if nom_prev else "First year in series",
          delta_color="normal" if nom_prev else "off",
          help="Size of the economy at current prices, in KSh trillion.")
k3.container(key="kpi_name_a").metric(
    ":material/emoji_events: Leading Contributor", kpi_name(lead_name),
    f"{lead_val:+.2f} pp of growth", delta_color="off",
    help=f"{display_name(lead_name)} added {lead_val:.2f} percentage points to the "
         f"{g:.1f}% real GDP growth in {year}.")
if worst_val < 0:
    k4.container(key="kpi_name_b").metric(
        ":material/trending_down: Largest Detractor", kpi_name(worst_name),
        f"{worst_val:+.2f} pp of growth",
        help=f"{display_name(worst_name)} took {abs(worst_val):.2f} percentage points "
             f"off real GDP growth in {year}.")
else:
    names = ", ".join(display_name(n) for n in c_year.head(4).index)
    share4 = top4 / c_year.sum() * 100 if c_year.sum() else 0
    k4.metric(":material/groups: Top-4 Sectors", f"{share4:.0f}%", "of total growth",
              delta_color="off", help=f"The four largest contributors: {names}.")

st.write("")


# ---------- charts ----------
def drivers_chart(y):
    s = contrib[y].dropna().sort_values()
    total = float(s.sum())
    third = round(float(s.sort_values(ascending=False).iloc[2]), 2)   # 3rd-largest, as displayed
    colors = [RED if v < 0 else (BLUE if round(float(v), 2) >= third and v > 0 else GREY)
              for v in s.values]
    names = [axis_name(n) for n in s.index]
    vals = [float(v) for v in s.values]

    fig = go.Figure(go.Bar(
        x=vals, y=names, orientation="h", marker_color=colors,
        text=[f"{v:+.2f}" if v >= 0 else "" for v in vals],      # positives labelled at bar end
        textposition="outside", cliponaxis=False))
    neg = [(n, v) for n, v in zip(names, vals) if v < 0]
    if neg:                                                       # negatives labelled right of zero
        fig.add_trace(go.Scatter(
            x=[0] * len(neg), y=[n for n, _ in neg], mode="text",
            text=[f"  {v:+.2f}" for _, v in neg], textposition="middle right",
            textfont=dict(color=RED, size=12), showlegend=False, hoverinfo="skip"))

    span = max(vals) - min(0, min(vals))
    fig.update_layout(
        font=dict(color=TEXT), paper_bgcolor=CARD, plot_bgcolor=CARD,
        height=CHART_H, margin=dict(l=250, r=30, t=30, b=60), showlegend=False,
        xaxis=dict(title="Contribution (percentage points)",
                   showgrid=True, gridcolor=GRID, zeroline=True,
                   zerolinecolor=ZERO, color=TEXT,
                   range=[min(0, min(vals)) - 0.06 * span, max(vals) + 0.16 * span]),
        yaxis=dict(color=TEXT, automargin=True, tickfont=dict(size=11)))
    if total > 0:
        t4 = s.sort_values(ascending=False).head(4).sum() / total * 100
        finding = (f"{display_name(s.index[-1])} added {s.iloc[-1]:.2f} pp of the "
                   f"{total:.1f}% growth in {y}; the top four sectors drove {t4:.0f}% of it.")
    else:
        finding = f"Sector contributions netted to {total:.1f}% in {y}."
    return fig, finding


def trend_chart(selected):
    vals = [growth_of(y) for y in YEARS]
    colors = [RED if y == 2020 else BLUE if y == 2021 else GREY for y in YEARS]
    outline = [AMBER if y == selected else "rgba(0,0,0,0)" for y in YEARS]
    fig = go.Figure(go.Bar(
        x=[str(y) for y in YEARS], y=[float(v) for v in vals], marker_color=colors,
        marker_line_color=outline, marker_line_width=2.5,
        text=[f"{v:.1f}%" for v in vals], textposition="outside", cliponaxis=False))
    i20, i21 = YEARS.index(2020), YEARS.index(2021)
    fig.add_annotation(x=i20, y=vals[i20], text="COVID-19", showarrow=False,
                       yshift=-28, font=dict(size=11, color=RED))
    fig.add_annotation(x=i21, y=vals[i21], text="Rebound", showarrow=False,
                       yshift=34, font=dict(size=11, color=BLUE))
    fig.update_layout(
        font=dict(color=TEXT), paper_bgcolor=CARD, plot_bgcolor=CARD,
        height=CHART_H, margin=dict(l=70, r=20, t=30, b=60), showlegend=False,
        xaxis=dict(type="category", color=TEXT),
        yaxis=dict(title="Real GDP growth (%)", showgrid=True, gridcolor=GRID,
                   zeroline=True, zerolinecolor=ZERO, color=TEXT,
                   range=[-2, max(float(v) for v in vals) + 2.5], automargin=True))
    v20, v21 = vals[i20], vals[i21]
    word = "shrank" if v20 < 0 else "grew only"
    finding = (f"The economy {word} {abs(v20):.1f}% in 2020 because of COVID-19, "
               f"then rebounded {v21:.1f}% in 2021.")
    return fig, finding


fig_d, find_d = drivers_chart(year)
fig_t, find_t = trend_chart(year)
left, right = st.columns(2)

with left.container(key="card_drivers"):
    section(":material/leaderboard: Contribution by Sector",
            f"How many percentage points each sector added to, or took from, real GDP growth "
            f"in {year}. Blue marks the largest contributors and red any drag.",
            find_d, min_h=150)
    st.plotly_chart(fig_d, theme=None)

with right.container(key="card_trend"):
    section(":material/show_chart: Real GDP Growth Over Time",
            f"Annual real GDP growth, 2017 to {LAST}. The selected year ({year}) has an amber "
            f"outline; COVID-19 is shown in red and the rebound in blue.",
            find_t, min_h=150)
    st.plotly_chart(fig_t, theme=None)

st.caption("Contribution to growth = change in a sector's real output divided by the "
           "previous year's GDP, in percentage points; contributions add up to real GDP growth. "
           "Nominal GDP is the sum of sector value added at current prices.")
st.caption("Source: Kenya National Bureau of Statistics (KNBS), Economic Survey 2026 and Kenya Facts "
           "and Figures 2026, GDP by activity; author's calculations. 2025 figures are "
           "provisional and earlier years have been revised by KNBS.")