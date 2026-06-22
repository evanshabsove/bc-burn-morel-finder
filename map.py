"""
map.py
------
Generates an interactive HTML map of BC burn areas from fires.geojson.
Open map.html in any browser — no server required.

Uses folium, which wraps Leaflet.js under the hood.
"""

from pathlib import Path
import geopandas as gpd
import folium
from folium import GeoJson, GeoJsonTooltip, GeoJsonPopup
from branca.element import Template, MacroElement

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

INPUT_FILE = Path("fires.geojson")
OUTPUT_FILE = Path("map.html")

# BC center coordinates (roughly Kamloops area — good default for interior burns)
BC_CENTER = [53.7, -124.0]
DEFAULT_ZOOM = 6

# Colors per fire year — warmer/brighter = more recent = better morel prospects
# Add more years here as needed
YEAR_COLORS = {
    2025: "#FF4500",   # Red-orange — excellent morel year (Year 1 post-fire)
    2024: "#FF8C00",   # Dark orange — good morel year (Year 2 post-fire)
    2023: "#FFD700",   # Gold — declining (Year 3)
    2022: "#9ACD32",   # Yellow-green — mostly done (Year 4)
    2021: "#708090",   # Slate — unlikely to produce (Year 5+)
}
DEFAULT_COLOR = "#AAAAAA"  # For any year not in the dict above

MOREL_NOTES = {
    2025: "Year 1 after fire — prime burn morel season. Check in May–June.",
    2024: "Year 2 after fire — still productive, especially at higher elevation.",
    2023: "Year 3 after fire — morel activity declining significantly.",
    2022: "Year 4 after fire — morel season largely over for this burn.",
    2021: "Year 5+ after fire — unlikely to produce morels.",
}


def get_year_color(year: int) -> str:
    """Return the display color for a given fire year."""
    return YEAR_COLORS.get(int(year), DEFAULT_COLOR)


def get_morel_note(year: int) -> str:
    """Return a foraging note for a given fire year."""
    return MOREL_NOTES.get(int(year), "Older burn — morel activity unlikely.")


def style_function(feature):
    """
    Called by folium for each polygon to determine its visual style.
    feature is a GeoJSON feature dict with a 'properties' key.
    """
    year = feature["properties"].get("FIRE_YEAR", 0)
    color = get_year_color(year)
    return {
        "fillColor": color,
        "color": color,          # border color
        "weight": 1.5,           # border thickness
        "fillOpacity": 0.45,
        "opacity": 0.8,
    }


def highlight_function(feature):
    """Style applied when the user hovers over a polygon."""
    year = feature["properties"].get("FIRE_YEAR", 0)
    color = get_year_color(year)
    return {
        "fillColor": color,
        "color": "#FFFFFF",
        "weight": 2.5,
        "fillOpacity": 0.7,
        "opacity": 1.0,
    }


def build_popup_html(properties: dict) -> str:
    """Build the HTML content shown when a user clicks a fire polygon."""
    year = properties.get("FIRE_YEAR", "Unknown")
    number = properties.get("FIRE_NUMBER", "Unknown")
    size_ha = properties.get("FIRE_SIZE_HECTARES")
    cause = properties.get("FIRE_CAUSE", "Unknown")
    location = properties.get("GEOGRAPHIC_DESCRIPTION") or "Not recorded"
    note = get_morel_note(year) if year != "Unknown" else ""
    color = get_year_color(year) if year != "Unknown" else DEFAULT_COLOR

    size_str = f"{float(size_ha):,.0f} ha" if size_ha is not None else "Unknown"

    return f"""
    <div style="font-family: sans-serif; min-width: 220px; max-width: 300px;">
      <div style="background:{color}; color:white; padding:8px 12px; border-radius:4px 4px 0 0;">
        <strong style="font-size:1.1em;">{year} Fire</strong>
        <span style="float:right; opacity:0.85;">{number}</span>
      </div>
      <div style="padding:10px 12px; background:#f9f9f9; border-radius:0 0 4px 4px;">
        <table style="width:100%; border-collapse:collapse; font-size:0.9em;">
          <tr><td style="color:#666; padding:2px 0;">Size</td><td><strong>{size_str}</strong></td></tr>
          <tr><td style="color:#666; padding:2px 0;">Cause</td><td>{cause}</td></tr>
          <tr><td style="color:#666; padding:2px 0;">Location</td><td>{location}</td></tr>
        </table>
        <div style="margin-top:8px; padding:6px 8px; background:#fff8e1;
                    border-left:3px solid {color}; font-size:0.85em; color:#444;">
          🍄 {note}
        </div>
      </div>
    </div>
    """


def add_legend(m: folium.Map, years_present: list) -> folium.Map:
    """Add a color legend to the map."""
    legend_items = ""
    for year in sorted(years_present, reverse=True):
        color = get_year_color(year)
        note = get_morel_note(year).split(" — ")[0]  # Just the short label
        legend_items += f"""
        <div style="margin:4px 0; display:flex; align-items:center; gap:8px;">
          <div style="width:16px; height:16px; background:{color};
                      border-radius:3px; flex-shrink:0;"></div>
          <span><strong>{year}</strong> — {note}</span>
        </div>"""

    legend_html = f"""
    <div style="position:fixed; bottom:30px; left:30px; z-index:1000;
                background:white; padding:14px 18px; border-radius:8px;
                box-shadow:0 2px 10px rgba(0,0,0,0.2); font-family:sans-serif;
                font-size:0.85em; max-width:280px;">
      <div style="font-weight:bold; margin-bottom:8px; font-size:1em;">
        🔥 BC Burn Morel Finder
      </div>
      <div style="color:#666; font-size:0.8em; margin-bottom:10px;">
        Click any burn area for details
      </div>
      {legend_items}
      <div style="margin-top:10px; padding-top:8px; border-top:1px solid #eee;
                  font-size:0.75em; color:#888;">
        Data: BC Wildfire Service (open.canada.ca)<br>
        Morels are most abundant in Year 1–2 post-fire.
      </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    return m


def build_map(gdf: gpd.GeoDataFrame) -> folium.Map:
    """Create the folium map with fire polygons and popups."""

    m = folium.Map(
        location=BC_CENTER,
        zoom_start=DEFAULT_ZOOM,
        # Voyager has terrain context without being too busy
        tiles="CartoDB Voyager",
        attr="© OpenStreetMap contributors, © CartoDB",
    )

    # Add a satellite/terrain toggle
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri",
        name="Terrain (Esri)",
        overlay=False,
        control=True,
    ).add_to(m)

    # Process each fire polygon
    for _, row in gdf.iterrows():
        if row.geometry is None:
            continue

        props = row.to_dict()
        # geometry is not JSON serializable, handle separately
        props.pop("geometry", None)

        popup_html = build_popup_html(props)
        popup = folium.Popup(
            folium.IFrame(popup_html, width=320, height=200),
            max_width=340,
        )

        # Convert single row back to GeoDataFrame for GeoJson layer
        single = gpd.GeoDataFrame([row], crs=gdf.crs)

        folium.GeoJson(
            single.__geo_interface__,
            style_function=style_function,
            highlight_function=highlight_function,
            popup=popup,
            tooltip=folium.GeoJsonTooltip(
                fields=["FIRE_YEAR", "FIRE_NUMBER", "FIRE_SIZE_HECTARES"],
                aliases=["Year:", "Fire #:", "Size (ha):"],
                localize=True,
                sticky=False,
            ),
        ).add_to(m)

    # Add the legend
    years_present = sorted(gdf["FIRE_YEAR"].unique().tolist(), reverse=True)
    m = add_legend(m, years_present)

    # Layer control (toggle between basemaps)
    folium.LayerControl().add_to(m)

    return m


def generate_map(input_path: Path = INPUT_FILE, output_path: Path = OUTPUT_FILE) -> None:
    """Main function: load data, build map, save HTML."""

    if not input_path.exists():
        print(f"⚠️  No data file found at {input_path}")
        print("   Run fetch_fires.py first to download fire data.")
        return

    print(f"Loading fire data from {input_path}...")
    gdf = gpd.read_file(input_path)
    print(f"✓ Loaded {len(gdf)} fire polygons")

    print("Building map...")
    m = build_map(gdf)

    m.save(str(output_path))
    print(f"✓ Map saved to {output_path}")
    print(f"\n  Open {output_path} in your browser to explore burn sites.")
    print(f"  Click any colored polygon for foraging notes.")


if __name__ == "__main__":
    generate_map()
