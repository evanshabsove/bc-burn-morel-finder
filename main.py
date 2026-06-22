"""
main.py
-------
Entry point for BC Burn Morel Finder.
Fetches fire data and generates an interactive map in one command.

Usage:
  python main.py                          # defaults: last 2 seasons, ≥200 ha
  python main.py --years 2023 2024 2025   # specific years
  python main.py --min-ha 500             # only larger fires
  python main.py --map-only               # skip fetch, just re-render map
  python main.py --fetch-only             # fetch data, don't render map
"""

import click
from pathlib import Path
from fetch_fires import fetch_fires, save_fires, summarize, DEFAULT_YEARS, DEFAULT_MIN_HA
from map import generate_map


@click.command()
@click.option(
    "--years",
    multiple=True,
    type=int,
    default=DEFAULT_YEARS,
    show_default=True,
    help="Fire years to include. Can pass multiple: --years 2023 --years 2024",
)
@click.option(
    "--min-ha",
    default=DEFAULT_MIN_HA,
    show_default=True,
    type=float,
    help="Minimum fire size in hectares to include.",
)
@click.option(
    "--map-only",
    is_flag=True,
    default=False,
    help="Skip fetching — just re-render map.html from existing fires.geojson.",
)
@click.option(
    "--fetch-only",
    is_flag=True,
    default=False,
    help="Fetch and save fires.geojson but don't render the map.",
)
def main(years, min_ha, map_only, fetch_only):
    """
    BC Burn Morel Finder — map recent BC forest fires to find burn morel spots.

    Fetches fire perimeter data from BC Wildfire Service (open data, no key needed)
    and generates map.html — open it in any browser.
    """

    print("=" * 50)
    print("  BC Burn Morel Finder 🍄🔥")
    print("=" * 50)
    print()

    years_list = list(years)

    if not map_only:
        gdf = fetch_fires(years=years_list, min_ha=min_ha)
        summarize(gdf)
        save_fires(gdf)
        print()

    if not fetch_only:
        generate_map()
        print()

    print("Done! 🗺️")


if __name__ == "__main__":
    main()
