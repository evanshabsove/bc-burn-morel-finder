"""
fetch_fires.py
--------------
Fetches historical fire perimeter polygons from the BC government's open
WFS (Web Feature Service) API and saves them as a local GeoJSON file.

Data source: BC Wildfire Historical Fire Perimeters
  https://catalogue.data.gov.bc.ca/dataset/fire-perimeters-historical

No API key required. Data is open under the Open Government Licence – BC.
"""

import json
import sys
from pathlib import Path

import requests
import geopandas as gpd

# ---------------------------------------------------------------------------
# Configuration — change these defaults as needed
# ---------------------------------------------------------------------------

WFS_BASE_URL = "https://openmaps.gov.bc.ca/geo/pub/wfs"
LAYER_NAME = "WHSE_LAND_AND_NATURAL_RESOURCE.PROT_HISTORICAL_FIRE_POLYS_SP"

DEFAULT_YEARS = [2024, 2025]   # The two most recently completed fire seasons
DEFAULT_MIN_HA = 200            # Minimum fire size in hectares (smaller burns rarely produce morels)
OUTPUT_FILE = Path("fires.geojson")


def build_wfs_url(years: list[int], min_ha: float) -> str:
    """
    Build the WFS request URL with CQL filters.

    CQL (Common Query Language) is the filter syntax used by BC's GeoServer.
    We filter by FIRE_YEAR and FIRE_SIZE_HECTARES to keep the response small.
    """
    year_list = ", ".join(str(y) for y in years)
    cql_filter = f"FIRE_YEAR IN ({year_list}) AND FIRE_SIZE_HECTARES >= {min_ha}"

    params = {
        "SERVICE": "WFS",
        "VERSION": "2.0.0",
        "REQUEST": "GetFeature",
        "typeName": LAYER_NAME,
        "outputFormat": "json",
        # EPSG:4326 = standard lat/lon coordinates (WGS84), what folium/leaflet expects
        "SRSNAME": "EPSG:4326",
        "CQL_FILTER": cql_filter,
    }

    # Build query string manually so we can print it for debugging
    query_string = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{WFS_BASE_URL}?{query_string}"


def fetch_fires(years: list[int] = DEFAULT_YEARS, min_ha: float = DEFAULT_MIN_HA) -> gpd.GeoDataFrame:
    """
    Fetch fire perimeters from the BC WFS API and return as a GeoDataFrame.
    Falls back to cached fires.geojson if the API is unreachable.
    """
    url = build_wfs_url(years, min_ha)

    print(f"Fetching fires for years {years}, minimum {min_ha} ha...")
    print(f"API URL: {url}\n")

    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        data = response.json()

    except requests.exceptions.ConnectionError:
        print("⚠️  Could not reach the BC WFS API (no internet connection?).")
        if OUTPUT_FILE.exists():
            print(f"   Using cached data from {OUTPUT_FILE}")
            return gpd.read_file(OUTPUT_FILE)
        else:
            print("   No cached file found either. Exiting.")
            sys.exit(1)

    except requests.exceptions.HTTPError as e:
        print(f"⚠️  API returned an error: {e}")
        print("   Try narrowing the year range or increasing min_ha.")
        sys.exit(1)

    except requests.exceptions.Timeout:
        print("⚠️  API request timed out. The server may be slow — try again.")
        sys.exit(1)

    feature_count = len(data.get("features", []))
    print(f"✓ Received {feature_count} fire polygons from BC Wildfire Service")

    if feature_count == 0:
        print("\nNo fires matched your filters. Suggestions:")
        print(f"  - Expand the year range (currently {years})")
        print(f"  - Lower the minimum size (currently {min_ha} ha)")
        sys.exit(0)

    # Parse into a GeoDataFrame (a spatially-aware pandas DataFrame)
    gdf = gpd.GeoDataFrame.from_features(data["features"], crs="EPSG:4326")

    # Keep only the columns we care about (makes the output file smaller)
    columns_to_keep = [
        "FIRE_YEAR",
        "FIRE_NUMBER",
        "FIRE_SIZE_HECTARES",
        "FIRE_CAUSE",
        "GEOGRAPHIC_DESCRIPTION",
        "geometry",
    ]
    # Only keep columns that actually exist in the response
    existing_cols = [c for c in columns_to_keep if c in gdf.columns]
    gdf = gdf[existing_cols]

    # Sort by year descending, then size descending
    gdf = gdf.sort_values(
        ["FIRE_YEAR", "FIRE_SIZE_HECTARES"],
        ascending=[False, False]
    ).reset_index(drop=True)

    return gdf


def save_fires(gdf: gpd.GeoDataFrame, output_path: Path = OUTPUT_FILE) -> None:
    """Save the GeoDataFrame to a GeoJSON file for caching and map use."""
    gdf.to_file(output_path, driver="GeoJSON")
    print(f"✓ Saved {len(gdf)} fires to {output_path}")


def summarize(gdf: gpd.GeoDataFrame) -> None:
    """Print a quick summary of what was fetched."""
    print("\n--- Fire Summary ---")
    for year in sorted(gdf["FIRE_YEAR"].unique(), reverse=True):
        year_fires = gdf[gdf["FIRE_YEAR"] == year]
        total_ha = year_fires["FIRE_SIZE_HECTARES"].sum()
        print(f"  {year}: {len(year_fires)} fires, {total_ha:,.0f} ha total burned")
    print(f"\n  Largest fires:")
    cols = ["FIRE_YEAR", "FIRE_NUMBER", "FIRE_SIZE_HECTARES"]
    if "GEOGRAPHIC_DESCRIPTION" in gdf.columns:
        cols.append("GEOGRAPHIC_DESCRIPTION")
    top5 = gdf.nlargest(5, "FIRE_SIZE_HECTARES")[cols]
    for _, row in top5.iterrows():
        name = row.get("GEOGRAPHIC_DESCRIPTION") or "—"
        print(f"    {row['FIRE_YEAR']} | {row['FIRE_NUMBER']} | {row['FIRE_SIZE_HECTARES']:,.0f} ha | {name}")
    print()


if __name__ == "__main__":
    gdf = fetch_fires(years=DEFAULT_YEARS, min_ha=DEFAULT_MIN_HA)
    summarize(gdf)
    save_fires(gdf)
