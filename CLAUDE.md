# BC Burn Morel Finder

## Project Purpose

This tool helps mushroom foragers find promising burn morel locations in British Columbia by mapping historical forest fire perimeters from the BC government's open data WFS API. Burn morels (Morchella tomentosa and related species) fruit prolifically in the 1–2 seasons following a forest fire, particularly in subalpine conifer forests.

The goal is a clean interactive map showing recent burn areas with enough info to decide whether a site is worth exploring.

## Data Source

**BC Wildfire Historical Fire Perimeters**  
Layer: `WHSE_LAND_AND_NATURAL_RESOURCE.PROT_HISTORICAL_FIRE_POLYS_SP`  
WFS endpoint: `https://openmaps.gov.bc.ca/geo/pub/wfs`  
No API key required. Returns GeoJSON. Queryable by CQL filter.

Key fields in the data:
- `FIRE_YEAR` — year the fire occurred (integer)
- `FIRE_NUMBER` — unique fire identifier (e.g. "K51234")
- `FIRE_SIZE_HECTARES` — area burned in hectares
- `FIRE_CAUSE` — Lightning / Person / Unknown
- `GEOGRAPHIC_DESCRIPTION` — plain-language location name when available
- `SHAPE` — the polygon geometry

The current year's fires are in a *separate* layer (`PROT_CURRENT_FIRE_POLYS_SP`) and get merged into historical on April 1 each year.

## What to Build

### Phase 1 — Core script (`fetch_fires.py`)
A Python script that:
1. Fetches fire perimeters from the WFS API for a configurable year range (default: last 2 completed fire seasons)
2. Filters to fires above a minimum size threshold (default: 200 ha — smaller burns are usually not worth the trip)
3. Reprojects to WGS84 (EPSG:4326) for mapping
4. Saves the result as `fires.geojson` locally (so the map can work offline after first fetch)

### Phase 2 — Interactive map (`map.py`)
Using `folium`, generate an HTML map (`map.html`) that:
- Shows each burn polygon colored by year (e.g. most recent = brighter/warmer color)
- On click, shows a popup with: Fire #, Year, Size (ha), Cause, Location name
- Has a simple legend showing year → color mapping
- Includes a basemap that shows terrain (use CartoDB Voyager or Stamen Terrain)
- Centers on BC by default

### Phase 3 — Enhancements (do these after Phase 1 & 2 work)
- Add a CLI flag `--years 2023 2024` to control which fire years to include
- Add a CLI flag `--min-ha 200` to control the size filter
- Add a CLI flag `--region` to filter by a named BC region or bounding box
- Add elevation data overlay or note (morels favor 1000–2000m elevation in BC)
- Export filtered results to GPX waypoints (centroid of each polygon) for Garmin/phone import

## Technical Stack

- Python 3.10+
- `requests` — for WFS API calls
- `geopandas` — for GeoJSON handling and any spatial operations
- `folium` — for interactive HTML map output
- `click` — for CLI argument parsing
- `shapely` — for geometry operations (comes with geopandas)

Install with:
```
pip install requests geopandas folium click shapely
```

## File Structure

```
bc-burn-morel-finder/
├── CLAUDE.md          # this file
├── README.md          # user-facing docs
├── fetch_fires.py     # fetches and filters fire data from BC WFS
├── map.py             # generates the interactive HTML map
├── main.py            # entry point that runs fetch + map in sequence
├── fires.geojson      # cached fire data (generated, gitignored)
└── map.html           # output map (generated, gitignored)
```

## WFS Query Notes

The WFS base URL pattern for a CQL-filtered GeoJSON request:
```
https://openmaps.gov.bc.ca/geo/pub/wfs
  ?SERVICE=WFS
  &VERSION=2.0.0
  &REQUEST=GetFeature
  &typeName=WHSE_LAND_AND_NATURAL_RESOURCE.PROT_HISTORICAL_FIRE_POLYS_SP
  &outputFormat=json
  &SRSNAME=EPSG:4326
  &CQL_FILTER=FIRE_YEAR IN (2024,2025) AND FIRE_SIZE_HECTARES >= 200
```

The API has a default page size limit of 10,000 features, which is more than enough for 1–2 years of fires filtered to >200 ha.

If the `FIRE_YEAR` field name causes issues, the alternate field to try is `FIRE_YEAR` (same name, but double-check via a GetCapabilities call if queries fail).

## Foraging Context

When displaying or filtering fires, keep these biology notes in mind:
- **Year 1 after fire**: Best for burn morels. Fruit prolifically, especially in May–June at elevation.
- **Year 2 after fire**: Good but declining. Some sites fruit again especially if conditions were dry in Year 1.
- **Year 3+**: Mostly done. Soil fungal communities are recovering but morels are largely gone.
- **Elevation**: Subalpine burns (1000–1800m) in BC interior are the prime targets. Coastal fires produce fewer morels.
- **Cause**: Lightning fires (natural ignition) tend to be in more remote/pristine terrain. Not a filter, just useful context.
- **Size**: Bigger fires = more ground to cover = more likely to find productive patches. 200 ha is a reasonable minimum; 1000+ ha fires are the prime targets.

## Error Handling

- If the WFS API is unreachable, check for a cached `fires.geojson` and use that with a warning
- If no fires match the filter, print a clear message and suggest loosening the year range or size threshold
- The API sometimes returns 500 errors for very large unfiltered requests — always include at minimum a `FIRE_YEAR` filter

## Coding Style

- Keep it simple and readable — this may be maintained by someone not deeply technical
- Add comments explaining what each section does and *why* (e.g. why we use CQL_FILTER, what EPSG:4326 means)
- Print progress messages so the user knows what's happening (fetching, filtering, saving, rendering)
- Use `if __name__ == "__main__"` guards
