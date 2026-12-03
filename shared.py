import hashlib
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from theme import TEAL, TEAL_LIGHT, MUTED, TEXT, BORDER, CARD, BG

DISPLAY = {
    "Agriculture, forestry and fishing": "Agriculture, Forestry and Fishing",
    "Mining and quarrying": "Mining and Quarrying",
    "Manufacturing": "Manufacturing",
    "Electricity supply": "Electricity Supply",
    "Water supply; sewerage, waste management": "Water Supply; Sewerage, Waste Management",
    "Construction": "Construction",
    "Wholesale and retail trade; repairs": "Wholesale and Retail Trade; Repairs",
    "Transportation and storage": "Transportation and Storage",
    "Accommodation and food service activities": "Accommodation and Food Service Activities",
    "Information and communication": "Information and Communication",
    "Financial and insurance activities": "Financial and Insurance Activities",
    "Real estate": "Real Estate",
    "Professional, scientific and technical activities": "Professional, Scientific and Technical Activities",
    "Administrative and support service activities": "Administrative and Support Service Activities",
    "Public administration and defence": "Public Administration and Defence",
    "Education": "Education",
    "Human health and social work activities": "Human Health and Social Work Activities",
    "Arts, entertainment and recreation": "Arts, Entertainment and Recreation",
    "Other service activities": "Other Service Activities",
    "Activities of households as employers": "Activities of Households as Employers",
    "Taxes on products": "Taxes on Products",
    "Financial Intermediation Services Indirectly Measured (FISIM)": "Financial Intermediation Services Indirectly Measured (FISIM)",
}


def display_name(name):
    """Capitalised, full sector name (falls back to the raw name)."""
    key = str(name).rstrip("; ").strip()
    return DISPLAY.get(key, key)


def section(title, sub, finding=None, min_h=0):
    """Section heading, a one-to-two sentence overview, and an optional finding line."""
    st.session_state["_last_section"] = (title, sub, finding)   # used by the full-screen pop-up
    st.markdown(f"##### {title}")
    html = f'<div style="min-height:{min_h}px">'
    html += f'<div style="color:{MUTED};font-size:0.9rem;margin-bottom:6px">{sub}</div>'
    if finding:
        html += f'<div style="color:{TEXT};font-weight:600;margin-bottom:4px">{finding}</div>'
    html += "</div>"
    st.markdown(html.replace("$", r"\$"), unsafe_allow_html=True)


def apply_theme():
    """Shared styling. Call once, in app.py."""
    st.markdown(f"""
<style>
/* full-screen and download buttons: right-aligned above each chart */
[class*="st-key-fs_"], [class*="st-key-dl_"] {{ display: flex; justify-content: flex-end; }}
[class*="st-key-fs_"] button, [class*="st-key-dl_"] button {{ color: {TEAL}; font-weight: 600; }}
/* chart camera button */
.modebar-btn path {{ fill: {MUTED} !important; }}
.modebar-btn:hover path {{ fill: {TEAL} !important; }}
/* menu highlight */
[data-testid="stTopNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"] {{ background-color: #12332F !important; }}
[data-testid="stTopNavLink"]:hover, [data-testid="stSidebarNavLink"]:hover {{ background-color: #1B2A2D !important; }}
/* dropdown lists wide enough for full sector names */
div[data-baseweb="popover"] {{ min-width: 440px !important; }}
/* KPI cards: same height, long text wraps instead of being cut off */
[data-testid="stMetric"] {{ height: 140px !important; }}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {{
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}}
[class*="st-key-kpi_name"] [data-testid="stMetricValue"] * {{
    font-size: 1.05rem !important; white-space: normal !important; line-height: 1.2 !important;
}}
/* full-screen pop-up: nearly the whole window */
div[data-testid="stDialog"] div[role="dialog"] {{ width: 96vw; max-width: 96vw; }}
</style>
""", unsafe_allow_html=True)


def reset_button(defaults, key, where=st):
    """'Reset to default' button. defaults = {widget_key: starting_value}."""
    def _reset():
        for k, v in defaults.items():
            st.session_state[k] = v
    where.button("Reset to default", key=key, on_click=_reset,
                 icon=":material/restart_alt:", type="tertiary")


def chart_data(fig):
    """The numbers behind a chart, as a table. Label-only helper traces are skipped."""
    try:
        frames = []
        for tr in fig.data:
            if getattr(tr, "mode", None) == "text":
                continue
            x, y = getattr(tr, "x", None), getattr(tr, "y", None)
            if x is None or y is None:
                continue
            horizontal = getattr(tr, "orientation", None) == "h"
            cat, val = (y, x) if horizontal else (x, y)
            cat = pd.Series(list(cat))
            if pd.api.types.is_datetime64_any_dtype(cat):
                cat = cat.dt.strftime("%Y-%m-%d")
            frames.append(pd.DataFrame({
                "Series": tr.name or "",
                "Category": cat.astype(str).str.replace("<br>", " ", regex=False),
                "Value": list(val)}))
        if not frames:
            return None
        df = pd.concat(frames, ignore_index=True)
        if (df["Series"] == "").all():
            df = df.drop(columns="Series")
        return df
    except Exception:
        return None


_FS_VERSION = 7        # bump this number whenever you change install_fullscreen below


def install_fullscreen():
    """Give every st.plotly_chart a Full screen button, a data download and a PNG (camera) button."""
    current = st.plotly_chart
    if getattr(current, "_fs_version", None) == _FS_VERSION:
        return
    original = getattr(current, "_original", current)         # the real Streamlit function

    def plotly_chart(fig, *args, **kwargs):
        ctx = st.session_state.get("_last_section")          # title, overview and finding of this chart
        title, sub, finding = ctx if ctx else ("Chart", "", None)
        heading = re.sub(r":material/[a-z0-9_]+:\s*", "", title).strip() or "Chart"
        slug = re.sub(r"[^a-z0-9]+", "_", heading.lower()).strip("_")[:50] or "chart"

        kwargs["config"] = {**kwargs.get("config", {}),
                            "displayModeBar": True, "displaylogo": False,
                            "modeBarButtons": [["toImage"]],
                            "toImageButtonOptions": {"format": "png", "scale": 2, "filename": slug}}
        h = hashlib.md5(fig.to_json().encode()).hexdigest()[:12]

        _, c_dl, c_fs = st.columns([1, 1, 1])
        df = chart_data(fig)
        if df is not None:
            c_dl.download_button("Download data", df.to_csv(index=False).encode("utf-8"),
                                 file_name=f"{slug}.csv", mime="text/csv", key="dl_" + h,
                                 icon=":material/download:", type="tertiary", on_click="ignore")
        if c_fs.button("Full screen", key="fs_" + h, icon=":material/fullscreen:", type="tertiary"):
            @st.dialog(heading, width="large")
            def _show():
                if sub:
                    st.caption(sub.replace("$", r"\$"))
                if finding:
                    st.markdown(f"**{finding}**".replace("$", r"\$"))
                big = go.Figure(fig)
                big.update_layout(height=700)
                original(big, **kwargs)
            _show()
        original(fig, *args, **kwargs)

    plotly_chart._fs_version = _FS_VERSION
    plotly_chart._original = original
    st.plotly_chart = plotly_chart