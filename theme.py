"""Dark theme: palette and shared CSS. Teal and amber on charcoal."""

BG, CARD, BORDER = "#0F1419", "#171D24", "#2A323C"
TEXT, MUTED = "#E6EAEE", "#9AA5B1"
TEAL, TEAL_LIGHT = "#2DD4BF", "#5EEAD4"
AMBER, RED, GREY = "#F5B942", "#F87171", "#4B5563"
GRID, ZERO = "#242C36", "#6B7683"


def page_css(sidebar_label):
    """Page styling. sidebar_label is the text on the sidebar-opener button."""
    return f"""
<style>
.stApp {{background-color: {BG};}}
h1, h2, h3, h5 {{color: {TEAL_LIGHT} !important;}}

[data-testid="stMetric"] {{
    background: {CARD}; border: 1px solid {BORDER}; border-top: 3px solid {TEAL};
    border-radius: 10px; padding: 14px 18px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.4);
    box-sizing: border-box; overflow: hidden;
}}
[data-testid="stMetricLabel"] {{color: {MUTED};}}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
    font-size: 1.65rem; font-weight: 700; color: {TEAL_LIGHT};
    white-space: nowrap; line-height: 1.25;
}}
[class*="st-key-card"] {{
    background: {CARD}; border: 1px solid {BORDER}; border-top: 3px solid {TEAL};
    border-radius: 10px; padding: 14px 18px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.4);
}}
/* sidebar opener */
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid*="xpandSidebar"] {{
    background: {TEAL} !important; border-radius: 8px; padding: 4px 12px;
    display: flex !important; align-items: center; gap: 6px; width: auto !important;
}}
[data-testid="stExpandSidebarButton"] *, [data-testid="stSidebarCollapsedControl"] *,
[data-testid="collapsedControl"] *, [data-testid*="xpandSidebar"] * {{
    color: {BG} !important; fill: {BG} !important;
}}
[data-testid="stExpandSidebarButton"]::after, [data-testid="stSidebarCollapsedControl"]::after,
[data-testid="collapsedControl"]::after, [data-testid*="xpandSidebar"]::after {{
    content: "{sidebar_label}"; color: {BG}; font-weight: 600; font-size: 0.95rem;
}}
</style>
"""