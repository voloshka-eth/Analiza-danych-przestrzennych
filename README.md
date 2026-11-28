# Analiza danych przestrzennych Opola — GeoPandas i Rasterio

**Sprawozdanie z ćwiczenia laboratoryjnego**

Celem ćwiczenia była analiza danych przestrzennych Opola: pomiarów pyłu PM2.5, granic dzielnic i lokalizacji szkół podstawowych. W drugiej części obliczyłem wskaźnik NDVI na podstawie dwóch rastrów GeoTIFF (B04 i B08). Wyniki przedstawiłem na mapach oraz w prostej aplikacji Streamlit.

## 1. Pliki i przygotowanie środowiska

Dane wejściowe znajdują się w folderze `dane/`:

| Plik | Zastosowanie |
|---|---|
| `pm25_sensors.csv` | Pomiary PM2.5 (dane syntetyczne z błędami) |
| `opole_districts.geojson` | Granice 29 dzielnic Opola |
| `opole_schools.geojson` | Lokalizacja 19 szkół podstawowych |
| `S2_L2A_2026-10-06_B04.tiff` | Kanał czerwony (Red) |
| `S2_L2A_2026-10-06_B08.tiff` | Kanał bliskiej podczerwieni (NIR) |

Do uruchomienia projektu potrzebny jest **Python 3.11 lub nowszy**. Po pobraniu repozytorium otwieram jego katalog w VS Code i uruchamiam terminal (PowerShell).

**Krok 1.** Sprawdzam wersję Pythona:

```powershell
python --version
```

**Krok 2.** Tworzę środowisko wirtualne:

```powershell
python -m venv .venv
```

**Krok 3.** Instaluję biblioteki z pliku `requirements.txt` (bez aktywowania środowiska):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Krok 4.** Uruchamiam Jupyter Lab:

```powershell
.\.venv\Scripts\python.exe -m jupyter lab
```

Otwieram kolejno `lab_geopandas.ipynb` i `lab_rasterio.ipynb`, a następnie wybieram **Run → Run All Cells**. Wyniki zapisują się w folderze `wyniki/`.

**Krok 5.** Aby sprawdzić aplikację Streamlit, w osobnym terminalu wykonuję:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Aplikacja otwiera się pod adresem **http://localhost:8501**. Główna strona pokazuje PM2.5 i szkoły, a stronę NDVI można wybrać z menu bocznego. Strona NDVI korzysta z plików wynikowych wygenerowanych przez `lab_rasterio.ipynb`, dlatego najpierw należy uruchomić notebook.

## 2. Część A — GeoPandas

### A1. Geometria i GeoDataFrame

Utworzyłem punkt (`Point`) i wielokąt (`Polygon`) za pomocą Shapely. Sprawdziłem ich właściwości oraz utworzyłem `GeoDataFrame` w układzie `EPSG:4326`. We współrzędnych geograficznych podajemy najpierw długość (`lon`, x), a potem szerokość (`lat`, y).

### A2. Odczyt danych CSV

Wczytałem plik `pm25_sensors.csv` za pomocą pandas. Sprawdziłem rozmiar tabeli, wartości minimalne i maksymalne, braki danych oraz duplikaty. Początkowo plik zawierał **145 rekordów**. Zauważyłem m.in. błędne wartości `-999` oraz zamienione kolumny współrzędnych.

### A3. Czyszczenie danych

Wykonałem następujące operacje:

1. Usunąłem **5 duplikatów** — pozostało 140 wierszy.
2. Usunąłem **6 wierszy bez kompletnych współrzędnych** — pozostały 134 wiersze.
3. Poprawiłem **3 rekordy** z zamienionymi `lat` i `lon`.
4. Usunąłem **4 błędne odczyty PM2.5** o wartości `-999`.

Po czyszczeniu zostało **130 pomiarów**. Zamienione współrzędne można naprawić na podstawie ich zakresów, natomiast `-999` jest kodem błędu, a nie rzeczywistym pomiarem.

### A4. Punkty pomiarowe na mapie

Utworzyłem `GeoDataFrame` czujników przez `points_from_xy(lon, lat)` i ustawiłem `EPSG:4326`. Porównałem poprawne położenie z wariantem, w którym `lat` i `lon` zostały zamienione. Po zamianie punkty pojawiają się w złym miejscu.

![Porównanie współrzędnych](wyniki/porownanie_wspolrzednych.png)

### A5. Układy współrzędnych

Przeliczyłem punkty do `EPSG:2180`, aby mierzyć odległości w metrach. Porównałem również odległość Gdańsk–Zakopane w `EPSG:2180` i `EPSG:3857` z odległością geodezyjną. `EPSG:3857` nadaje się do map internetowych, ale w tym przypadku wyraźnie zawyża odległość. Do pomiarów w Polsce użyłem `EPSG:2180`.

### A6. Dzielnice Opola

Wczytałem `opole_districts.geojson`, przeliczyłem go do `EPSG:2180`, a następnie obliczyłem powierzchnię każdej dzielnicy w km². Plik zawiera **29 dzielnic**, których łączna powierzchnia wynosi około **148,8 km²**.

![Powierzchnia dzielnic](wyniki/powierzchnia_dzielnic.png)

### A7. Złączenie przestrzenne (`sjoin`)

Połączyłem pomiary z dzielnicami, używając `gpd.sjoin(..., predicate="within")`. Wszystkie **130 pomiarów** zostały przypisane do dzielnic. Dla każdego obszaru policzyłem średnią PM2.5 i liczbę pomiarów, a następnie przygotowałem kartogram z pięcioma klasami kwantylowymi.

Trzy dzielnice nie miały żadnego pomiaru: **Bierkowice, Borki i Grotowice**.

Najwyższa średnia spośród dzielnic z co najmniej trzema pomiarami:

| Dzielnica | Średnia PM2.5 [µg/m³] | Liczba pomiarów |
|---|---:|---:|
| Stare Miasto | 29,63 | 3 |
| Śródmieście | 26,79 | 7 |
| Zaodrze | 22,53 | 6 |

### A8. Bufory wokół szkół

Wczytałem punkty szkół i utworzyłem bufory o promieniu **500 m** w układzie `EPSG:2180`. Następnie przez `sjoin` sprawdziłem, które czujniki znajdują się w tych obszarach.

- W danych jest **19 szkół**.
- Dla **11 szkół** znaleziono co najmniej jeden czujnik w promieniu 500 m.
- Średnia PM2.5 z pomiarów dopasowanych do buforów wynosi około **22,3 µg/m³**.
- Suma buforów po połączeniu i przycięciu do granic miasta pokrywa około **9,5%** jego powierzchni.
- Po zmianie promienia na **1500 m** wszystkie 19 szkół mają czujnik w pobliżu.

Nie wykonuje się `buffer(500)` w `EPSG:4326`, ponieważ jego jednostką są stopnie, a nie metry.

### A9. Zapis wyników

Zapisałem przygotowane dane do `wyniki/pm25.gpkg` jako dwie warstwy (`districts` i `sensors`). Dodatkowo zapisałem warstwę dzielnic w GeoJSON oraz tabele i mapy w `wyniki/`. Plik GeoPackage można otworzyć również w QGIS.

## 3. Część B — Rasterio i NDVI

### B1. Odczyt plików GeoTIFF

Otworzyłem rastry B04 (Red) i B08 (NIR) w Rasterio i sprawdziłem ich metadane. Oba pliki mają rozmiar **2083 × 1717 pikseli**, typ `float32`, CRS `EPSG:4326` i zgodną siatkę pikseli.

### B2. Transformacja afiniczna i `nodata`

Sprawdziłem transformację rastra oraz zamianę numeru wiersza i kolumny na współrzędne geograficzne. W analizie uwzględniłem brak danych i piksele, dla których nie można obliczyć NDVI.

### B3–B4. Obliczenie NDVI

Odczytałem oba kanały jako tablice NumPy. NDVI obliczyłem ze wzoru:

\[
NDVI = \frac{B08 - B04}{B08 + B04}
\]

Piksele z zerowym mianownikiem i wartościami nieprawidłowymi zostały pominięte. Otrzymałem **3 321 193 prawidłowe piksele** i **255 318 pikseli bez wyniku**. Średni NDVI dla całego obszaru rastra wyniósł około **0,552**.

### B5. Reprojekcja rastra

Zapisałem NDVI jako GeoTIFF i przeliczyłem go do `EPSG:2180` funkcją `reproject`. Dzięki temu mogłem połączyć dane rastrowe z geometrią dzielnic w metrycznym układzie współrzędnych.

### B6–B7. Statystyki dla dzielnic

Dla każdej dzielnicy obliczyłem średnią, medianę NDVI i przybliżony procent pokrycia poprawnymi pikselami rastra. Dane obejmują przynajmniej fragment **23 z 29 dzielnic**. Średnia NDVI ważona liczbą prawidłowych pikseli w pokrytych fragmentach dzielnic to około **0,496**. Wyniki zapisałem w `wyniki/statystyki_ndvi_dzielnice.csv`.

## 4. Aplikacja Streamlit

Przygotowałem aplikację z dwiema stronami:

- **PM2.5** (`app.py`) — mapa dzielnic, czujników i szkół; suwak do zmiany promienia bufora; tabele wyników.
- **NDVI** (`pages/2_NDVI.py`) — mapa NDVI, statystyki obszarów i możliwość pobrania pliku CSV.

### Zrzuty i wizualizacje wyników

Poniżej zamieszczam rzeczywiste obrazy wygenerowane podczas wykonania ćwiczenia na plikach wejściowych. Nie są to przykładowe grafiki ani zrzuty interfejsu Streamlit — aplikację można sprawdzić lokalnie poleceniem z punktu 1.

**1. Średnie stężenie PM2.5 w dzielnicach Opola**

![Wynik analizy PM2.5 — dzielnice Opola](wyniki/dzielnice_pm25.png)

**2. Szkoły podstawowe i bufory o promieniu 500 m**

![Szkoły podstawowe i bufory 500 m](wyniki/szkoly_pm25_500m.png)

**3. Porównanie kanałów satelitarnych B04 i B08**

![Kanały Sentinel-2 B04 i B08](wyniki/kanaly_B04_B08.png)

**4. Mapa obliczonego NDVI**

![Mapa NDVI z oryginalnych plików GeoTIFF](wyniki/mapa_ndvi.png)

**5. Średni NDVI oraz stopień pokrycia dzielnic rastrem**

![NDVI i pokrycie dzielnic Opola](wyniki/dzielnice_ndvi_i_pokrycie.png)

Wszystkie te pliki są w folderze `wyniki/`, więc obrazy wyświetlą się bezpośrednio w README na GitHubie. W repozytorium można dodatkowo umieścić osobne zrzuty okna Streamlit po jego uruchomieniu.

## 5. Wnioski

Ćwiczenie pozwoliło mi połączyć analizę tabelaryczną z lokalizacją obiektów na mapie. Najważniejsze było poprawne czyszczenie danych i dobranie układu współrzędnych przed liczeniem odległości, powierzchni oraz buforów.

W analizie PM2.5 najwyższe średnie z co najmniej trzech pomiarów pojawiły się w Starym Mieście, Śródmieściu i Zaodrzu. W przypadku szkół ważny okazał się promień bufora: przy 500 m dane dostępne były dla 11 szkół, a przy 1500 m dla wszystkich 19.

W części rastrowej obliczyłem NDVI i sprawdziłem różnice między obszarami. Nie wszystkie dzielnice były jednak pokryte rastrem, dlatego nie można bezpośrednio porównywać wyników bez uwzględnienia procentu pokrycia.

**Ograniczenia:** Dostarczone rastry nie obejmują całego Opola; nie weryfikowałem też osobnej maski chmur. Dane PM2.5 i GeoTIFF nie pochodzą z tego samego momentu.

## 6. Pliki wynikowe

| Plik | Zawartość |
|---|---|
| `wyniki/pm25.gpkg` | Dzielnice i czujniki (GeoPackage) |
| `wyniki/pm25_districts.geojson` | Dzielnice ze statystykami PM2.5 |
| `wyniki/ranking_dzielnic_pm25.csv` | Ranking dzielnic |
| `wyniki/szkoly_pm25_500m.csv` | Wyniki dla szkół |
| `wyniki/statystyki_ndvi_dzielnice.csv` | Średnia i mediana NDVI, pokrycie |
| `wyniki/mapa_ndvi.png` | Mapa wskaźnika NDVI |

Dwa duże rastry wynikowe (`ndvi_opole.tif` i `ndvi_opole_EPSG2180.tif`) powstają po uruchomieniu `lab_rasterio.ipynb`, one nie są przechowywane w repozytorium.

---

