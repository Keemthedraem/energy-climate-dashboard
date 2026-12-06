"""
Data preparation: load Our World in Data's energy and CO2 datasets,
merge them on (country, year), tidy entity types, and save one analysis-ready table.

Run:  python src/data_prep.py            (add --refresh to re-download the latest data)
Out:  data/processed/energy_climate.csv
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data"
OUT = ROOT / "data" / "processed"

START_YEAR = 1965  # first year of consistent energy-mix coverage (Energy Institute data)

FUELS = ["coal", "oil", "gas", "nuclear", "hydro", "solar", "wind", "biofuel", "other_renewable"]

ENERGY_COLS = (
    ["country", "year", "iso_code", "gdp",
     "primary_energy_consumption", "energy_per_capita", "energy_per_gdp",
     "fossil_share_energy", "renewables_share_energy", "low_carbon_share_energy",
     "coal_share_energy", "renewables_share_elec", "low_carbon_share_elec",
     "solar_share_elec", "wind_share_elec", "carbon_intensity_elec"]
    + [f"{f}_consumption" for f in FUELS]
)

CO2_COLS = [
    "country", "year", "population",
    "co2", "co2_per_capita", "co2_per_gdp", "co2_per_unit_energy",
    "coal_co2", "oil_co2", "gas_co2",
    "cumulative_co2", "share_global_co2", "share_global_cumulative_co2",
    "consumption_co2_per_capita", "total_ghg", "temperature_change_from_ghg",
]

# Aggregates we keep (OWID's own regions/income groups). Source-specific aggregates such as
# "Europe (EI)" or "OECD (Ember)" overlap each other, so they are dropped.
REGIONS = ["World", "Africa", "Asia", "Europe", "North America", "South America", "Oceania",
           "European Union (27)"]
INCOME_GROUPS = ["High-income countries", "Upper-middle-income countries",
                 "Lower-middle-income countries", "Low-income countries"]


def classify(row) -> str:
    if row["country"] in REGIONS:
        return "region"
    if row["country"] in INCOME_GROUPS:
        return "income_group"
    iso = row["iso_code"]
    if isinstance(iso, str) and len(iso) == 3:
        return "country"
    return "other"


SOURCES = {
    "owid-energy-data.csv": "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv",
    "owid-co2-data.csv": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
}


def download_raw(force: bool = False) -> None:
    """Fetch the latest OWID files into data/ (skipped if already present)."""
    import urllib.request
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        if force or not (RAW / name).exists():
            print(f"Downloading {name} ...")
            urllib.request.urlretrieve(url, RAW / name)


def build() -> pd.DataFrame:
    download_raw()
    energy = pd.read_csv(RAW / "owid-energy-data.csv", usecols=ENERGY_COLS)
    co2 = pd.read_csv(RAW / "owid-co2-data.csv", usecols=CO2_COLS)

    df = energy.merge(co2, on=["country", "year"], how="outer")
    df = df[df["year"] >= START_YEAR].copy()

    # iso_code is only in the energy file; fill it from the CO2 file for rows that are CO2-only
    iso_lookup = pd.read_csv(RAW / "owid-co2-data.csv", usecols=["country", "iso_code"]) \
        .dropna().drop_duplicates("country").set_index("country")["iso_code"]
    df["iso_code"] = df["iso_code"].fillna(df["country"].map(iso_lookup))

    df["entity_type"] = df.apply(classify, axis=1)
    df = df[df["entity_type"] != "other"]

    # Derived metrics
    df["fossil_consumption"] = df[["coal_consumption", "oil_consumption", "gas_consumption"]].sum(axis=1, min_count=3)
    df["renewables_consumption"] = df[["hydro_consumption", "solar_consumption", "wind_consumption",
                                       "biofuel_consumption", "other_renewable_consumption"]].sum(axis=1, min_count=1)
    df["gdp_per_capita"] = df["gdp"] / df["population"]

    df = df.sort_values(["country", "year"]).reset_index(drop=True)
    return df


if __name__ == "__main__":
    import sys
    if "--refresh" in sys.argv:
        download_raw(force=True)
    OUT.mkdir(parents=True, exist_ok=True)
    data = build()
    data.to_csv(OUT / "energy_climate.csv", index=False)
    print(f"Saved {len(data):,} rows x {data.shape[1]} cols -> {OUT / 'energy_climate.csv'}")
    print(data["entity_type"].value_counts().to_string())
