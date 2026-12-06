# Global Energy & Climate Dashboard

**Python · Pandas · Matplotlib · Plotly Dash**
**🔗 Live demo:** https://energy-climate-dashboard.onrender.com/ *(free hosting: may take ~1 min to wake up on first visit)*

This project looks at global energy-consumption trends from 1965 to 2024 next to climate indicators: CO₂ emissions, carbon intensity and warming. The results come together in an interactive Dash dashboard that tells a data-driven sustainability story.

![Dashboard overview](figures/dashboard_overview.png)

## Key findings

| # | Finding | Evidence |
|---|---------|----------|
| 1 | **Demand keeps growing.** World primary energy use is about **4×** its 1965 level. Fossil fuels still supply **81%** (94% in 1965), and absolute fossil use reached a record in 2024. | `figures/01_world_energy_mix.png` |
| 2 | **Energy is getting cleaner, but not fast enough.** Since 1990, energy use is up **84%** and CO₂ up **70%**. Carbon intensity (CO₂ per unit of energy) fell only **8%**. | `figures/02_energy_vs_co2_index.png` |
| 3 | **Decoupling is possible.** From 1990 to 2022 the UK grew GDP 74% while cutting CO₂ 48%. Germany (+94% / −36%) and France (+63% / −25%) did the same. U.S. CO₂ is flat while GDP doubled. | `figures/03_decoupling.png` |
| 4 | **Responsibility is unequal.** China emits about **32%** of global CO₂, but the average American emits **1.7×** more per person. High-income countries emit about **30×** more per person than low-income ones. | `figures/04_top_emitters.png` |
| 5 | **The energy mix is the lever.** Across countries, log energy per person and log CO₂ per person correlate at r ≈ 0.98. France and Sweden sit well below the trend because their power is mostly nuclear and hydro. | `figures/05_energy_vs_co2_per_capita.png` |

## The dashboard

The dashboard is a scrolling data story: a row of KPI cards followed by six chapters. Everything responds to a **focus country/region** selector and a **year slider**:

- **KPI cards:** primary energy, CO₂, CO₂ per person, fossil share and renewables share for the chosen place and year, each with its change since 1990
1. **Energy mix:** a stacked area chart by source, switchable between totals (TWh) and shares (%)
2. **Energy vs. emissions:** energy, CO₂ and carbon intensity indexed to 1990
3. **Decoupling:** GDP vs. CO₂, with an automatic verdict (absolute, relative or no decoupling)
4. **World map:** a choropleth of six switchable metrics (CO₂ per person, total CO₂, renewables share, low-carbon electricity, …)
5. **Energy vs. CO₂ per person:** a log-log bubble chart sized by population, with your focus country highlighted
6. **Compare countries:** up to 8 countries or regions on any of 8 metrics

The narrative text beside each chart is **generated from the data** for whichever country you pick, so it stays accurate as you explore.

![Map](figures/dashboard_map.png)

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                                        # open http://127.0.0.1:8050
```

The cleaned dataset is included in `data/processed/`, so the app runs straight away. To rebuild it from the latest Our World in Data release:

```bash
python src/data_prep.py --refresh
```

## Project structure

```
├── app.py                     # Dash app: layout, callbacks, data-driven narrative
├── assets/
│   ├── style.css              # dashboard styling (Dash auto-loads /assets)
│   └── topojson/              # bundled map shapes so the map works offline
├── src/data_prep.py           # download → merge → clean → derive metrics
├── notebooks/analysis.ipynb   # exploratory analysis + Matplotlib figures
├── figures/                   # exported charts and dashboard screenshots
└── data/processed/energy_climate.csv
```

## Method

- **Sources:** [Our World in Data](https://github.com/owid/energy-data) energy and [CO₂](https://github.com/owid/co2-data) datasets. Underlying sources include the Energy Institute Statistical Review, Ember, the Global Carbon Project and the Maddison Project (GDP).
- **Cleaning:** the two datasets are merged on country and year (outer join) and filtered to 1965 onward. Each row is classified as a country, an OWID region or an income group. Overlapping source-specific aggregates (e.g. "Europe (EI)", "OECD (Ember)") are dropped so nothing is double-counted.
- **Derived metrics:** fossil and renewable consumption totals, GDP per capita, and 1990-based indices.
- **Coverage caveats:** country energy data is near-complete through 2023, while 2024 covers about 80 major energy users. GDP ends in 2022. The notebook documents coverage by year, and the dashboard handles missing data with clear messages instead of empty charts.
- **Charts:** a fixed, colour-blind-validated categorical palette and a single-hue sequential scale for the map. There are no dual-axis charts; different measures are compared by indexing them to 1990.
