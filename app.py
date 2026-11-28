"""Aplikacja Streamlit: pomiary PM2.5 w Opolu (dane syntetyczne).
Uruchomienie: streamlit run app.py (z folderu lab_geo).
"""
from pathlib import Path
import pandas as pd
import geopandas as gpd
import folium
import streamlit as st
from streamlit_folium import st_folium
from branca.colormap import linear

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "dane"
st.set_page_config(page_title="Opole | PM2.5", layout="wide")
st.title("Jakość powietrza PM2.5 — Opole")
st.caption("Dane syntetyczne, pomiary 1 października 2026 r. ok. 08:00–09:00. Nie jest to monitoring na żywo.")

@st.cache_data
def load():
    raw = pd.read_csv(DATA / "pm25_sensors.csv", parse_dates=["measured_at"])
    df = raw.drop_duplicates().dropna(subset=["lat", "lon"]).copy()
    swap = df["lat"].between(14, 24.5) & df["lon"].between(49, 55)
    df.loc[swap, ["lat", "lon"]] = df.loc[swap, ["lon", "lat"]].to_numpy()
    df = df[df["pm25"] >= 0].reset_index(drop=True)
    sensors = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")
    districts = gpd.read_file(DATA / "opole_districts.geojson").to_crs("EPSG:4326")
    schools = gpd.read_file(DATA / "opole_schools.geojson").to_crs("EPSG:4326")
    return sensors, districts, schools

sensors, districts, schools = load()
radius = st.sidebar.slider("Promień wokół szkół [m]", 200, 1000, 500, 100)
show_sensors = st.sidebar.checkbox("Czujniki", value=True)
show_schools = st.sidebar.checkbox("Szkoły i bufory", value=True)

joined = gpd.sjoin(sensors, districts[["name", "geometry"]].rename(columns={"name": "district"}), how="left", predicate="within")
agg = joined.groupby("district").pm25.agg(["count", "mean"]).rename(columns={"count": "n_sensors", "mean": "avg_pm25"})
dstats = districts.merge(agg, left_on="name", right_index=True, how="left")
dstats["n_sensors"] = dstats["n_sensors"].fillna(0).astype(int)

sp = sensors.to_crs("EPSG:2180")
scm = schools.to_crs("EPSG:2180")
buffers = scm[["osm_id", "geometry"]].copy()
buffers["geometry"] = buffers.geometry.buffer(radius)
near = gpd.sjoin(sp[["sensor_id", "pm25", "geometry"]], buffers, how="inner", predicate="within")
sagg = near.groupby("osm_id").pm25.agg(["count", "mean"]).rename(columns={"count": "n_sensors", "mean": "avg_pm25"})
sstats = schools.merge(sagg, left_on="osm_id", right_index=True, how="left")
sstats["n_sensors"] = sstats["n_sensors"].fillna(0).astype(int)

c1, c2, c3 = st.columns(3)
c1.metric("Pomiary po czyszczeniu", len(sensors))
c2.metric("Dzielnice z pomiarami", int((dstats.n_sensors > 0).sum()))
c3.metric(f"Szkoły z czujnikiem do {radius} m", int((sstats.n_sensors > 0).sum()), f"z {len(schools)} szkół", delta_color="off")

scale = linear.YlOrRd_09.scale(9, 35)
center = [float(sensors.geometry.y.mean()), float(sensors.geometry.x.mean())]
m = folium.Map(location=center, zoom_start=11, tiles="OpenStreetMap")

def style_district(f):
    v = f["properties"].get("avg_pm25")
    return {"fillColor": scale(float(v)) if isinstance(v, (int, float)) else "#d4d4d4", "fillOpacity": 0.55, "color": "#666666", "weight": 0.8}
folium.GeoJson(dstats.to_json(), style_function=style_district, tooltip=folium.GeoJsonTooltip(fields=["name", "n_sensors", "avg_pm25"], aliases=["Dzielnica:", "Pomiary:", "Średnia PM2.5:"])).add_to(m)
if show_sensors:
    for _, row in sensors.iterrows():
        folium.CircleMarker([row.geometry.y, row.geometry.x], radius=4, color="#333333", fill=True, fill_color="#fe9933", tooltip=f"{row.sensor_id}: {row.pm25:.1f} µg/m³").add_to(m)
if show_schools:
    for _, row in buffers.to_crs(4326).iterrows():
        folium.GeoJson(row.geometry.__geo_interface__, style_function=lambda f: {"color": "#2986ba", "fillColor": "#83c3e2", "fillOpacity": 0.09, "weight": 1}).add_to(m)
    for _, row in sstats.iterrows():
        mean_label = f"{row.avg_pm25:.2f} µg/m³" if pd.notna(row.avg_pm25) else "brak pomiaru w buforze"
        folium.CircleMarker([row.geometry.y, row.geometry.x], radius=7, color="#064975", fill=True, fill_color="#137abd", tooltip=f"{row['name']}: {mean_label}").add_to(m)
scale.caption = "Średnia PM2.5 [µg/m³] — obszary szare: brak danych"
scale.add_to(m)
st_folium(m, width=None, height=580, returned_objects=[])

c1, c2 = st.columns(2)
with c1:
    st.subheader("Ranking dzielnic")
    st.dataframe(dstats[["name", "n_sensors", "avg_pm25"]].sort_values("avg_pm25", ascending=False).rename(columns={"name": "Dzielnica", "n_sensors": "Pomiary", "avg_pm25": "Średnia PM2.5"}), use_container_width=True, hide_index=True)
with c2:
    st.subheader(f"Szkoły — średnia z czujników do {radius} m")
    st.dataframe(sstats[["name", "n_sensors", "avg_pm25"]].sort_values("avg_pm25", ascending=False).rename(columns={"name": "Szkoła", "n_sensors": "Czujniki", "avg_pm25": "Średnia PM2.5"}), use_container_width=True, hide_index=True)

