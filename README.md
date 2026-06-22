# BC Burn Morel Finder 🍄🔥

Find promising burn morel locations in British Columbia by mapping recent forest fire perimeters.

Burn morels (*Morchella tomentosa* and related species) fruit prolifically in the 1–2 seasons after a forest fire, especially in subalpine conifer forests in the BC interior. This tool pulls fire perimeter data from the BC government's open data API and generates an interactive map you can open in any browser.

## Quick Start

```bash
# Install dependencies
pip install requests geopandas folium click shapely branca

# Run (fetches data + builds map)
python main.py

# Open the map
open map.html     # macOS
# or just double-click map.html in Finder/Explorer
```

## Options

```
python main.py --help

Options:
  --years INTEGER    Fire years to include (repeat for multiple)
  --min-ha FLOAT     Minimum fire size in hectares [default: 200]
  --map-only         Re-render map from cached fires.geojson
  --fetch-only       Download data only, skip map render
```

### Examples

```bash
# Include 2023, 2024, and 2025 fires
python main.py --years 2023 --years 2024 --years 2025

# Only big fires (1000+ ha)
python main.py --min-ha 1000

# Re-render the map after changing color scheme without re-fetching
python main.py --map-only
```

## How the Map Works

Each colored polygon is a fire perimeter. Colors indicate the fire year:

| Color | Year | Morel Outlook |
|-------|------|---------------|
| 🔴 Red-orange | 2025 | **Prime** — Year 1 post-fire |
| 🟠 Dark orange | 2024 | **Good** — Year 2 post-fire |
| 🟡 Gold | 2023 | Declining — Year 3 |
| 🟢 Yellow-green | 2022 | Mostly done — Year 4 |
| ⚫ Slate | 2021 | Unlikely — Year 5+ |

Click any polygon to see: fire number, size, cause (lightning/person/unknown), and location name.

## Foraging Notes

- **Best elevation**: 1000–1800m in the BC interior
- **Best timing**: Late May through June, following snowmelt at elevation
- **Best fire size**: Larger burns (500+ ha) give more ground to explore
- **Access**: Check BC Forest Service road conditions before heading out
- **Always verify**: Use BC Wildfire Service iMap or the KMZ downloads to cross-reference

## Data Source

Fire perimeter data comes from [BC Wildfire Service](https://catalogue.data.gov.bc.ca/dataset/fire-perimeters-historical) via the BC Open Data WFS API. Updated annually (previous year's fires added April 1). Licensed under the [Open Government Licence – British Columbia](https://www2.gov.bc.ca/gov/content/data/open-data/open-government-licence-bc).

Not to be used for legal purposes.
