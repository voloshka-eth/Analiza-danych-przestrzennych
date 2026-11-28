"""Statystyki NDVI na przesłanych GeoTIFF, bez wnioskowania o pochodzeniu sceny."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'wyniki'
st.title('NDVI — analiza rastrowa Opola')
meta_path=OUT/'raster_source.json'
if not meta_path.exists():
    st.error('Uruchom najpierw lab_rasterio.ipynb (Run All).')
    st.stop()
meta=json.loads(meta_path.read_text(encoding='utf-8'))
st.caption('Źródło: '+meta.get('source_label','brak informacji'))
st.warning('Zasięg TIFF nie obejmuje całego Opola. Brak maski chmur; wyniki NDVI są orientacyjne.')
c1,c2,c3,c4=st.columns(4)
c1.metric('Średni NDVI całego rastra',f"{meta['mean_ndvi']:.3f}")
c2.metric('Średni NDVI w pokrytych fragmentach dzielnic',f"{meta['city_mean_ndvi_covered_area']:.3f}")
c3.metric('Prawidłowe piksele',f"{meta['valid_pixel_count']:,}")
c4.metric('Dzielnice z danymi',f"{meta['districts_with_ndvi']} / {meta['district_count']}")
for name,caption in [(meta['ndvi_map'],'Mapa NDVI'),(meta['district_map'],'NDVI i pokrycie dzielnic')]:
    p=OUT/name
    if p.is_file(): st.image(str(p),caption=caption,use_container_width=True)
csv_path=OUT/meta['district_csv']
if csv_path.exists():
    st.subheader('Statystyki NDVI w dzielnicach')
    stats=pd.read_csv(csv_path)
    st.dataframe(stats,use_container_width=True,hide_index=True)
    st.download_button('Pobierz statystyki CSV',csv_path.read_bytes(),file_name=csv_path.name,mime='text/csv')
st.caption('NDVI = (NIR − Red)/(NIR + Red). Odczyty odnoszą się do części obszaru dostępnej w przesłanych rastrach.')
