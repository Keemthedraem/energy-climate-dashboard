"""
Global Energy & Climate Dashboard (Dash + Plotly)

Run:   python app.py      then open http://127.0.0.1:8050
Data:  data/processed/energy_climate.csv (built by src/data_prep.py; built automatically if missing)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed" / "energy_climate.csv"

if not DATA.exists():  # first run: build the processed table from the raw OWID files
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import data_prep
    DATA.parent.mkdir(parents=True, exist_ok=True)
    data_prep.build().to_csv(DATA, index=False)

df = pd.read_csv(DATA)
df = df[df["year"] <= 2024]  # 2025 has CO2 only; energy series end in 2024

# ---------------------------------------------------------------- style constants
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#ececec"
FONT = "Inter, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"

FUELS = [("coal", "Coal"), ("oil", "Oil"), ("gas", "Gas"), ("nuclear", "Nuclear"),
         ("hydro", "Hydro"), ("wind", "Wind"), ("solar", "Solar"), ("other", "Other renewables")]

METRICS = {
    "co2_per_capita": ("CO₂ per person", "t"),
    "co2": ("Total CO₂ emissions", "Mt"),
    "energy_per_capita": ("Energy use per person", "kWh"),
    "renewables_share_energy": ("Renewables share of energy", "%"),
    "fossil_share_energy": ("Fossil fuel share of energy", "%"),
    "low_carbon_share_elec": ("Low-carbon share of electricity", "%"),
    "carbon_intensity_elec": ("Carbon intensity of electricity", "gCO₂/kWh"),
    "co2_per_gdp": ("CO₂ per $ of GDP", "kg/$"),
}
MAP_METRICS = ["co2_per_capita", "co2", "renewables_share_energy", "low_carbon_share_elec",
               "energy_per_capita", "carbon_intensity_elec"]

countries = sorted(df.loc[df.entity_type == "country", "country"].unique())
aggregates = ["World", "Africa", "Asia", "Europe", "North America", "South America", "Oceania",
              "European Union (27)", "High-income countries", "Upper-middle-income countries",
              "Lower-middle-income countries", "Low-income countries"]
ENTITY_OPTIONS = [{"label": a, "value": a} for a in aggregates] + [{"label": c, "value": c} for c in countries]
YEARS = (1965, 2024)


def base_layout(fig, title=None, height=380, ytitle=None):
    fig.update_layout(
        template="plotly_white", height=height, font=dict(family=FONT, color=TEXT, size=12.5),
        title=dict(text=title, x=0, xanchor="left", y=0.985, yanchor="top", yref="container",
                   font=dict(size=15)) if title else None,
        margin=dict(l=10, r=20, t=82 if title else 20, b=10),
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, color=TEXT)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        plot_bgcolor="white", paper_bgcolor="white",
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=TEXT2))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=TEXT2),
                     title=dict(text=ytitle, font=dict(color=TEXT2, size=12)) if ytitle else None)
    return fig


def empty_fig(msg, height=380):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(color=TEXT2, size=14), x=0.5, y=0.5,
                       xref="paper", yref="paper")
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return base_layout(fig, height=height)


def series(entity):
    return df[df.country == entity].set_index("year").sort_index()


def fmt(v, unit=""):
    if v is None or pd.isna(v):
        return "n/a"
    if unit == "%":
        return f"{v:.1f}%"
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    return f"{v:.1f}" if abs(v) < 100 else f"{v:.0f}"


# ---------------------------------------------------------------- layout
def kpi(id_):
    return html.Div(className="kpi", children=[html.Div(id=f"{id_}-label", className="kpi-label"),
                                               html.Div(id=f"{id_}-value", className="kpi-value"),
                                               html.Div(id=f"{id_}-delta", className="kpi-delta")])


def chapter(num, title, text, graph_id, controls=None):
    return html.Section(className="chapter", children=[
        html.Div(className="chapter-text", children=[
            html.Div(f"{num:02d}", className="chapter-num"), html.H2(title),
            html.P(text) if isinstance(text, str) else text,  # static text or a callback-filled Div
        ] + ([controls] if controls is not None else [])),
        html.Div(className="chapter-chart", children=dcc.Loading(dcc.Graph(id=graph_id, config={"displaylogo": False}),
                                                                 type="dot", color=PALETTE[0])),
    ])


app = Dash(__name__, title="Global Energy & Climate Dashboard")
server = app.server

app.layout = html.Div(className="page", children=[
    html.Header(className="hero", children=[
        html.Div("DATA STORY · 1965–2024", className="eyebrow"),
        html.H1("Global Energy & Climate"),
        html.P("The world uses four times more energy than in 1965, and fossil fuels still supply most of it. "
               "This dashboard follows energy consumption against climate indicators to show where the "
               "transition is working, and where it isn't.", className="lede"),
    ]),

    html.Div(className="controls", children=[
        html.Div(className="control", children=[
            html.Label("Focus country or region", htmlFor="entity"),
            dcc.Dropdown(id="entity", options=ENTITY_OPTIONS, value="World", clearable=False)]),
        html.Div(className="control wide", children=[
            html.Label("Year", htmlFor="year"),
            dcc.Slider(id="year", min=YEARS[0], max=YEARS[1], step=1, value=2023,
                       marks={y: str(y) for y in range(1965, 2025, 10)} | {2024: "2024"},
                       tooltip={"placement": "bottom", "always_visible": False})]),
    ]),

    html.Div(className="kpis", children=[kpi(k) for k in ["k1", "k2", "k3", "k4", "k5"]]),

    chapter(1, "Demand keeps growing",
            html.Div(id="mix-story"), "mix-chart",
            dcc.RadioItems(id="mix-mode", className="radio", value="abs", inline=True,
                           options=[{"label": "Total (TWh)", "value": "abs"}, {"label": "Share (%)", "value": "share"}])),
    chapter(2, "Cleaner energy, but not fast enough", html.Div(id="index-story"), "index-chart"),
    chapter(3, "Can economies grow and cut emissions?", html.Div(id="decouple-story"), "decouple-chart"),

    html.Section(className="chapter full", children=[
        html.Div(className="chapter-text row", children=[
            html.Div([html.Div("04", className="chapter-num"), html.H2("Where emissions come from"),
                      html.P("Total emissions are concentrated in a few large economies, but per-person emissions "
                             "show a different map. Switch metrics to compare, and use the year slider above to "
                             "watch the map change. Hover a country for its value.")]),
            html.Div(className="control", children=[
                html.Label("Map metric", htmlFor="map-metric"),
                dcc.Dropdown(id="map-metric", clearable=False, value="co2_per_capita",
                             options=[{"label": METRICS[m][0], "value": m} for m in MAP_METRICS])]),
        ]),
        dcc.Loading(dcc.Graph(id="map-chart", config={"displaylogo": False,
                                                    # bundled map shapes -> map works offline
                                                    "topojsonURL": "/assets/topojson/"}), type="dot", color=PALETTE[0]),
        html.Div(id="map-note", className="note"),
    ]),

    chapter(5, "The energy mix is the lever",
            html.P("Countries that use more energy per person almost always emit more CO₂ per person. The ones "
                   "sitting well below the trend, like France and Sweden, run on nuclear and hydro power. "
                   "Your focus country is highlighted in orange."),
            "scatter-chart"),

    html.Section(className="chapter full", children=[
        html.Div(className="chapter-text row", children=[
            html.Div([html.Div("06", className="chapter-num"), html.H2("Compare countries"),
                      html.P("Choose up to eight countries or regions and a metric to compare their trends.")]),
            html.Div(className="control", children=[
                html.Label("Countries / regions", htmlFor="compare"),
                dcc.Dropdown(id="compare", options=ENTITY_OPTIONS, multi=True,
                             value=["China", "United States", "India", "Germany", "United Kingdom"])]),
            html.Div(className="control", children=[
                html.Label("Metric", htmlFor="compare-metric"),
                dcc.Dropdown(id="compare-metric", clearable=False, value="renewables_share_energy",
                             options=[{"label": v[0], "value": k} for k, v in METRICS.items()])]),
        ]),
        dcc.Loading(dcc.Graph(id="compare-chart", config={"displaylogo": False}), type="dot", color=PALETTE[0]),
    ]),

    html.Footer(children=[
        html.P(["Data: ", html.A("Our World in Data", href="https://github.com/owid/energy-data", target="_blank"),
                " energy and CO₂ datasets (sources include the Energy Institute Statistical Review, Ember, "
                "Global Carbon Project). Country energy data is most complete through 2023; 2024 covers the "
                "~80 largest energy users. GDP series end in 2022."]),
    ]),
])


# ---------------------------------------------------------------- callbacks
@app.callback(
    [Output(f"k{i}-{p}", "children") for i in range(1, 6) for p in ("label", "value", "delta")],
    Input("entity", "value"), Input("year", "value"))
def update_kpis(entity, year):
    s = series(entity)
    specs = [("primary_energy_consumption", "Primary energy", " TWh"),
             ("co2", "CO₂ emissions", " Mt"),
             ("co2_per_capita", "CO₂ per person", " t"),
             ("fossil_share_energy", "Fossil share of energy", "%"),
             ("renewables_share_energy", "Renewables share", "%")]
    out = []
    for col, label, unit in specs:
        v = s[col].get(year, np.nan) if col in s else np.nan
        base = s[col].get(1990, np.nan) if col in s else np.nan
        out.append(f"{label} · {year}")
        out.append(fmt(v, "%" if unit == "%" else "") + ("" if unit == "%" or pd.isna(v) else unit))
        if pd.isna(v) or pd.isna(base) or year == 1990:
            out.append("")
        elif unit == "%":
            d = v - base
            out.append(f"{'+' if d >= 0 else '−'}{abs(d):.1f} pts vs 1990")
        else:
            d = (v / base - 1) * 100
            out.append(f"{'+' if d >= 0 else '−'}{abs(d):.0f}% vs 1990")
    return out


@app.callback(Output("mix-chart", "figure"), Output("mix-story", "children"),
              Input("entity", "value"), Input("mix-mode", "value"), Input("year", "value"))
def update_mix(entity, mode, year):
    s = series(entity)
    mix = pd.DataFrame({k: s.get(f"{k}_consumption") for k, _ in FUELS[:-1]})
    mix["other"] = s.get("biofuel_consumption", 0).fillna(0) + s.get("other_renewable_consumption", 0).fillna(0)
    mix = mix.dropna(subset=["coal", "oil", "gas"])
    if mix.empty:
        return empty_fig(f"No energy-mix data for {entity}"), html.P("No energy-mix data for this selection.")
    mix = mix.fillna(0)
    shown = mix.div(mix.sum(axis=1), axis=0) * 100 if mode == "share" else mix
    fig = go.Figure()
    for i, (k, label) in enumerate(FUELS):
        fig.add_trace(go.Scatter(
            x=shown.index, y=shown[k], name=label, stackgroup="one", mode="lines",
            line=dict(width=0.6, color="white"), fillcolor=PALETTE[i],
            hovertemplate=f"{label}: %{{y:,.{1 if mode == 'share' else 0}f}}{'%' if mode == 'share' else ' TWh'}<extra></extra>"))
    fig.add_vline(x=year, line=dict(color=TEXT2, width=1, dash="dot"))
    base_layout(fig, f"Primary energy by source: {entity}", ytitle="% of total" if mode == "share" else "TWh")
    fig.update_layout(hovermode="x unified", legend=dict(traceorder="normal"))

    share = mix.div(mix.sum(axis=1), axis=0) * 100
    first, last = mix.index.min(), mix.index.max()
    fossil_now = share.loc[last, ["coal", "oil", "gas"]].sum()
    fossil_then = share.loc[first, ["coal", "oil", "gas"]].sum()
    growth = mix.sum(axis=1).loc[last] / mix.sum(axis=1).loc[first]
    ws = share.loc[last, ["wind", "solar"]].sum()
    story = html.Div([
        html.P(f"{entity}'s energy use in {last} was {growth:.1f}× its {first} level. Fossil fuels supplied "
               f"{fossil_now:.0f}% of it, compared with {fossil_then:.0f}% in {first}."),
        html.P(f"Wind and solar together now provide {ws:.1f}%. They are growing fast, but so far mostly "
               "on top of fossil fuels rather than replacing them." if entity == "World" else
               f"Wind and solar together now provide {ws:.1f}% of primary energy."),
    ])
    return fig, story


@app.callback(Output("index-chart", "figure"), Output("index-story", "children"), Input("entity", "value"))
def update_index(entity):
    s = series(entity).loc[1990:, ["primary_energy_consumption", "co2", "co2_per_unit_energy"]].dropna()
    if s.empty or 1990 not in s.index:
        return empty_fig(f"Not enough data for {entity} since 1990"), html.P("Not enough data since 1990.")
    idx = s / s.loc[1990] * 100
    labels = {"primary_energy_consumption": "Primary energy", "co2": "CO₂ emissions",
              "co2_per_unit_energy": "Carbon intensity of energy"}
    fig = go.Figure()
    for i, (c, lab) in enumerate(labels.items()):
        fig.add_trace(go.Scatter(x=idx.index, y=idx[c], name=lab, mode="lines", line=dict(color=PALETTE[i], width=2),
                                 hovertemplate=f"{lab}: %{{y:.0f}}<extra></extra>"))
        fig.add_annotation(x=idx.index[-1], y=idx[c].iloc[-1], text=f"{idx[c].iloc[-1]:.0f}", showarrow=False,
                           xanchor="left", xshift=6, font=dict(size=11, color=TEXT))
    fig.add_hline(y=100, line=dict(color=TEXT2, width=1))
    base_layout(fig, f"Indexed to 1990 = 100: {entity}", ytitle="Index (1990 = 100)")
    fig.update_layout(hovermode="x unified")
    last = idx.index[-1]
    e, c, ci = idx.loc[last]
    story = html.Div([
        html.P(f"Since 1990, {entity}'s energy use has changed by {e - 100:+.0f}% and its CO₂ emissions by "
               f"{c - 100:+.0f}% (to {last})."),
        html.P(f"The carbon intensity of its energy, meaning CO₂ per unit of energy, changed by {ci - 100:+.0f}%. "
               + ("Emissions fall only when intensity drops faster than demand grows."
                  if c > 100 else "Here, cleaner energy and/or lower demand pushed emissions below 1990 levels.")),
    ])
    return fig, story


@app.callback(Output("decouple-chart", "figure"), Output("decouple-story", "children"), Input("entity", "value"))
def update_decouple(entity):
    s = series(entity).loc[1990:2022, ["gdp", "co2"]].dropna()
    if s.empty or 1990 not in s.index:
        return (empty_fig(f"No GDP data for {entity}. Try a country."),
                html.P("GDP series are available for most individual countries (to 2022) but not for every region. "
                       "Pick a country to see its decoupling story."))
    idx = s / s.loc[1990] * 100
    fig = go.Figure()
    for i, (c, lab) in enumerate([("gdp", "GDP (inflation-adjusted)"), ("co2", "CO₂ emissions")]):
        fig.add_trace(go.Scatter(x=idx.index, y=idx[c], name=lab, mode="lines", line=dict(color=PALETTE[i], width=2),
                                 hovertemplate=f"{lab}: %{{y:.0f}}<extra></extra>"))
    fig.add_hline(y=100, line=dict(color=TEXT2, width=1))
    base_layout(fig, f"GDP vs. CO₂, indexed (1990 = 100): {entity}", ytitle="Index (1990 = 100)")
    fig.update_layout(hovermode="x unified")
    g, c = idx.iloc[-1]
    if c < 100 and g > 100:
        verdict = "This is absolute decoupling: the economy grew while emissions fell."
    elif g > c:
        verdict = "This is relative decoupling: emissions grew, but more slowly than the economy."
    else:
        verdict = "There's no decoupling yet: emissions grew as fast as the economy, or faster."
    story = html.Div([html.P(f"From 1990 to 2022, {entity}'s GDP changed by {g - 100:+.0f}% and its CO₂ "
                             f"emissions by {c - 100:+.0f}%."), html.P(verdict)])
    return fig, story


@app.callback(Output("map-chart", "figure"), Output("map-note", "children"),
              Input("map-metric", "value"), Input("year", "value"))
def update_map(metric, year):
    label, unit = METRICS[metric]
    d = df[(df.entity_type == "country") & (df.year == year)].dropna(subset=[metric])
    d = d[~d.iso_code.str.startswith("OWID")]
    if d.empty:
        return empty_fig(f"No {label.lower()} data for {year}", 520), ""
    hi = d[metric].quantile(0.97)  # cap colour scale so a few extreme values don't wash out the map
    fig = go.Figure(go.Choropleth(
        locations=d.iso_code, z=d[metric].clip(upper=hi), text=d.country,
        customdata=d[metric], colorscale=[[i / (len(BLUE_RAMP) - 1), c] for i, c in enumerate(BLUE_RAMP)],
        marker_line_color="white", marker_line_width=0.5,
        colorbar=dict(title=dict(text=unit, font=dict(color=TEXT2)), thickness=10, len=0.6, outlinewidth=0,
                      tickfont=dict(color=TEXT2)),
        hovertemplate="<b>%{text}</b><br>" + label + ": %{customdata:,.1f} " + unit + "<extra></extra>"))
    base_layout(fig, f"{label}, {year}", height=520)
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                    projection_rotation=dict(lon=10), lataxis_range=[-58, 85],
                    showcountries=True, countrycolor="white", showland=True, landcolor="#f2f2f2", bgcolor="white")
    top = d.nlargest(5, metric)
    note = (f"{len(d)} countries with data. Highest: " +
            ", ".join(f"{r.country} ({fmt(r[metric], unit)}{'' if unit == '%' else ' ' + unit})" for _, r in top.iterrows())
            + ". Colours are capped at the 97th percentile so outliers don't wash out the map.")
    return fig, note


@app.callback(Output("scatter-chart", "figure"), Input("year", "value"), Input("entity", "value"))
def update_scatter(year, entity):
    d = df[(df.entity_type == "country") & (df.year == year)].dropna(
        subset=["energy_per_capita", "co2_per_capita", "population"])
    d = d[(d.population > 1e6) & (d.energy_per_capita > 0) & (d.co2_per_capita > 0)]
    if d.empty:
        return empty_fig(f"No data for {year}", 460)
    size = np.sqrt(d.population) / np.sqrt(d.population.max()) * 50 + 6
    fig = go.Figure(go.Scatter(
        x=d.energy_per_capita, y=d.co2_per_capita, mode="markers", text=d.country, name="Countries",
        marker=dict(size=size, color=PALETTE[0], opacity=0.55, line=dict(color="white", width=1)),
        customdata=np.stack([d.population / 1e6, d.renewables_share_energy.fillna(np.nan)], axis=-1),
        hovertemplate="<b>%{text}</b><br>Energy: %{x:,.0f} kWh/person<br>CO₂: %{y:.1f} t/person"
                      "<br>Population: %{customdata[0]:,.0f}M<br>Renewables: %{customdata[1]:.1f}%<extra></extra>"))
    hl = d[d.country == entity]
    if len(hl):
        fig.add_trace(go.Scatter(x=hl.energy_per_capita, y=hl.co2_per_capita, mode="markers+text", name=entity,
                                 text=hl.country, textposition="top center", hoverinfo="skip",
                                 textfont=dict(color=TEXT, size=12),
                                 marker=dict(size=size[hl.index].clip(lower=12), color=PALETTE[1],
                                             line=dict(color="white", width=2))))
    for c in ["France", "Sweden", "Qatar", "India", "China", "United States"]:
        r = d[d.country == c]
        if len(r) and c != entity:
            fig.add_annotation(x=np.log10(r.energy_per_capita.iloc[0]), y=np.log10(r.co2_per_capita.iloc[0]),
                               text=c, showarrow=False, yshift=12, font=dict(size=10.5, color=TEXT2))
    base_layout(fig, f"Energy vs. CO₂ per person, {year} (log scales, bubble = population)", height=460)
    xt = [100, 300, 1000, 3000, 10000, 30000, 100000, 300000]
    yt = [0.03, 0.1, 0.3, 1, 3, 10, 30]
    fig.update_xaxes(type="log", title=dict(text="Primary energy per person (kWh)", font=dict(color=TEXT2)),
                     showgrid=True, gridcolor=GRID, tickvals=xt, ticktext=[f"{v:,}" for v in xt])
    fig.update_yaxes(type="log", title=dict(text="CO₂ per person (tonnes)", font=dict(color=TEXT2)),
                     tickvals=yt, ticktext=[str(v) for v in yt])
    fig.update_layout(showlegend=False)
    return fig


@app.callback(Output("compare-chart", "figure"), Input("compare", "value"), Input("compare-metric", "value"),
              Input("year", "value"))
def update_compare(entities, metric, year):
    entities = (entities or [])[:8]
    label, unit = METRICS[metric]
    if not entities:
        return empty_fig("Pick at least one country or region", 420)
    fig = go.Figure()
    for i, e in enumerate(entities):
        s = series(e)[metric].dropna() if metric in df else pd.Series(dtype=float)
        if s.empty:
            continue
        fig.add_trace(go.Scatter(x=s.index, y=s, name=e, mode="lines", line=dict(color=PALETTE[i], width=2),
                                 hovertemplate=f"{e}: %{{y:,.1f}} {unit}<extra></extra>"))
    fig.add_vline(x=year, line=dict(color=TEXT2, width=1, dash="dot"))
    base_layout(fig, f"{label} ({unit})", height=420)
    fig.update_layout(hovermode="x unified")
    return fig


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
