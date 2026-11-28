# Dane przestrzenne Opola — GeoPandas i Rasterio

Projekt z laboratorium: analiza odczytów PM2.5, dzielnic i szkół w Opolu oraz obliczenie NDVI z dwóch plików GeoTIFF.

## Uruchomienie

Wymagany Python **3.11+**. W terminalu, w katalogu projektu:

```bash
python -m venv .venv
```

Aktywacja środowiska:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Linux / macOS: `source .venv/bin/activate`

Następnie:

```bash
pip install -r requirements.txt
jupyter lab
```

W Jupyter Lab uruchamiamy po kolei **Run All Cells** w:

1. `lab_geopandas.ipynb` — część A, dane wektorowe.
2. `lab_rasterio.ipynb` — część B, rastry i NDVI.

Wyniki zapisują się w katalogu `wyniki/`. Można też uruchomić aplikację:

```bash
streamlit run app.py
```

Na głównej stronie są pomiary PM2.5 i szkoły. W bocznym menu Streamlit dostępna jest strona NDVI.

## Część A — GeoPandas

### Czyszczenie danych

W pliku CSV było **145** rekordów. Usunąłem 5 duplikatów, 6 rekordów bez kompletnych współrzędnych oraz 4 błędne odczyty PM2.5 (`-999`). W 3 rekordach poprawiłem zamienioną szerokość i długość geograficzną. Ostatecznie zostało **130 pomiarów**.

Dane przekształciłem z **EPSG:4326** do **EPSG:2180**, aby liczyć odległości i bufory w metrach. Dla porównania obliczyłem też odległość Gdańsk–Zakopane w EPSG:2180 i EPSG:3857. Web Mercator znacznie zawyża ten pomiar.

### Wyniki

Przez `sjoin` dopasowałem wszystkie 130 pomiarów do **29 dzielnic**. W trzech dzielnicach nie było czujników: Bierkowice, Borki i Grotowice.

Najwyższa średnia PM2.5 wśród dzielnic z co najmniej 3 pomiarami:

| Dzielnica | PM2.5 [µg/m³] | Pomiary |
|---|---:|---:|
| Stare Miasto | 29,63 | 3 |
| Śródmieście | 26,79 | 7 |
| Zaodrze | 22,53 | 6 |

W buforze **500 m** od szkoły znajduje się czujnik dla **11 z 19 szkół**. Średnia z pomiarów dopasowanych do tych buforów to ok. **22,3 µg/m³**. Bufory pokrywają ok. **9,5%** powierzchni miasta. Przy promieniu 1500 m co najmniej jeden czujnik ma każda z 19 szkół.

![Średnia PM2.5 według dzielnic](wyniki/dzielnice_pm25.png)

## Część B — Rasterio i NDVI

Wczytałem oryginalne pliki `B04` (światło czerwone) i `B08` (bliska podczerwień). Oba rastry mają **2083 × 1717 pikseli**, CRS **EPSG:4326** i tę samą siatkę. Sprawdziłem też transformację afiniczną oraz `nodata`.

Obliczyłem wskaźnik:

**NDVI = (B08 − B04) / (B08 + B04)**

Dla **255 318** pikseli mianownik był równy zero, dlatego nie brałem ich pod uwagę. Pozostało **3 321 193** prawidłowych pikseli. Średni NDVI dla *całego obszaru rastra* wyniósł **0,552**.

Raster NDVI przeliczyłem do **EPSG:2180**, a następnie policzyłem średnią i medianę dla każdej dzielnicy. Dane obejmują przynajmniej fragment **23 z 29 dzielnic**. Średni NDVI dla pokrytych fragmentów dzielnic (ważony liczbą pikseli) to ok. **0,496**.

![NDVI z plików B04 i B08](wyniki/mapa_ndvi.png)

![Średni NDVI oraz pokrycie dzielnic](wyniki/dzielnice_ndvi_i_pokrycie.png)

## Zrzuty ekranu z aplikacji

Tutaj można dodać własne screeny ze Streamlit. Wystarczy zapisać obraz w folderze `screenshots/` i wkleić do README np.:

```markdown
![Mapa PM2.5 w Streamlit](screenshots/streamlit_pm25.png)
![Widok NDVI w Streamlit](screenshots/streamlit_ndvi.png)
```

<!-- Po dodaniu screenów odkomentuj poniższe linie:
![Mapa PM2.5 w Streamlit](screenshots/streamlit_pm25.png)
![Widok NDVI w Streamlit](screenshots/streamlit_ndvi.png)
-->

## Zapisane pliki

- `dane/` — CSV, dwa GeoJSON i dwa otrzymane TIFF.
- `lab_geopandas.ipynb`, `lab_rasterio.ipynb` — notebooki z kodem i wynikami.
- `wyniki/pm25.gpkg` — dzielnice i czujniki w dwóch warstwach.
- `wyniki/` — mapy PNG/HTML, statystyki CSV i GeoJSON.
- `wyniki/ndvi_opole.tif`, `wyniki/ndvi_opole_EPSG2180.tif` — **powstają po uruchomieniu części B** (nie są dołączone do repozytorium, żeby nie powielać dużych plików).
- `app.py`, `pages/2_NDVI.py` — aplikacja Streamlit.

## Uwagi

PM2.5 to **dane syntetyczne**, więc nie należy traktować ich jako aktualnego pomiaru jakości powietrza. Rastry B04/B08 pochodzą z plików przekazanych do ćwiczenia; ich źródła i maski chmur nie weryfikowałem osobno. Nie obejmują całego miasta, dlatego wyników NDVI z dzielnic o małym pokryciu nie można bezpośrednio porównywać. Dane PM2.5 i TIFF nie opisują tego samego momentu.
