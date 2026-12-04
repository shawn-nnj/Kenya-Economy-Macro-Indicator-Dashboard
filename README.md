# Kenya Economy & Macro Indicator Dashboard

An interactive dashboard that shows where Kenya's economic growth comes from and how the main macro indicators are moving. It is built with Python and Streamlit, using only public data from the Kenya National Bureau of Statistics (KNBS) and the Central Bank of Kenya (CBK).

**Live app:** https://kenya-economy-macro-indicator-dashboard.streamlit.app/

## Why this exists

Investors and analysts usually have to dig through several PDF reports to answer basic questions about the Kenyan economy. Which sectors are driving growth? Is inflation easing? What is happening to the shilling and to fuel prices? This dashboard puts those answers on three pages that anyone can explore without opening a report.

## What's inside

### Growth drivers
- Annual real GDP growth, 2017 to 2025, with the selected year highlighted.
- Each sector's contribution to growth for that year, in percentage points, so the biggest drivers and drags stand out.
- A year picker that keeps 2023 to 2025 on screen and slides out 2017 to 2022 on request.

### Sector analysis
- Pick any sector and see its growth against the whole economy, its share of GDP, and how it ranks.
- Switch between real (constant 2016 prices) and nominal (current prices) values and choose the period.
- A sub-sector breakdown shows which parts of a sector drove its growth, where KNBS publishes the detail (up to 2023).

### Macro indicators
- Inflation against the CBK policy rate and its target band.
- The shilling's exchange rate, official foreign exchange reserves and import cover.
- Diaspora remittances as a 12-month total, plus public debt, private sector credit and bank loans.
- Fuel pump prices (petrol, diesel, kerosene) and the world crude oil price.
- An indicator explorer with a boxed label showing the latest figure and its change on a year earlier.

### On every page
- **Reset to default** returns the filters to their starting values.
- **Download data** saves any chart's data as a CSV file.
- **Full screen** opens a chart in a large view, and the camera icon saves it as a PNG.
- A dark theme with a teal and amber palette.

## Data sources

| Page | Source |
|---|---|
| Growth drivers, Sector analysis | KNBS, *Economic Survey 2026* and *Kenya Facts and Figures 2026* (GDP by activity) |
| Macro indicators | CBK, *Monthly Economic Indicators* (July 2025, December 2025 and August 2026 editions) |
| Remittances | CBK, Diaspora Remittances |

All data is public. The 2025 GDP figures are provisional, and KNBS has revised earlier years. Months with no published figure are left blank, not estimated.

## How to read the numbers

- **Real vs nominal.** Real values use constant 2016 prices, so they show actual growth with price changes removed. Nominal values use current prices.
- **Contribution to growth** is the change in a sector's real output divided by the previous year's real GDP, in percentage points. Contributions add up to total GDP growth.
- **Shares of GDP** use current prices.
- **Financial intermediation services indirectly measured (FISIM)** is an accounting adjustment, which is why it often shows as a small negative contribution.

## Run it locally

You need Python 3.10 or later.

```bash
git clone https://github.com/<your-username>/kenya-economy-macro-indicator-dashboard.git
cd kenya-economy-macro-indicator-dashboard
pip install -r requirements.txt
streamlit run app.py
```

`requirements.txt` needs:

```
streamlit>=1.58
pandas
plotly
```

## Project structure

```
app.py                  entry point, page navigation
shared.py               shared helpers: reset button, chart downloads, full screen
theme.py                dark theme colours and page styling
views/
  growth_drivers.py
  sector_analysis.py
  macro_indicators.py
.streamlit/config.toml  dark theme settings
gdp_all.csv, nom.csv,
contrib.csv, gdp.csv    GDP by activity (KNBS)
monthly.csv             monthly macro indicators (CBK, KNBS)
```

## Updating the data

1. Replace the CSV files with the new figures, keeping the same column layout.
2. Commit the change. Streamlit redeploys on its own, and the pages pick up the new files.
3. If a page still shows old numbers, reboot the app from the Streamlit menu.

## Limitations

- Sub-sector detail is published only up to 2023, so that breakdown stops there.
- The monthly series start in 2024 and some start in mid-2024, because they are built from the CBK reports listed above.
- CBK reports official reserves with import cover on a 36-month average, which may differ from other published measures.
- This is an analysis tool, not investment advice.

## Author

Shawn Njoroge · Email: shwnnjrg@gmail . Linkedin: www.linkedin.com/in/shawn-njoroge
