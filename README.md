# khulna_crime_news_visualization

Crime news scraping, Khulna City bilingual filtering, and visual analytics pipeline (`2024-08-05` to `2026-12-14`) using `playwright-browser-manager`, `BeautifulSoup`, `pandas`, `matplotlib`, and `seaborn`.

![Khulna City Spatial Crime Density Heatmap](assets/khulna_crime_heatmap.png)

## Project Structure

- `setup_gmail_profile.py` — Optional persistent Chrome/Brave profile & Gmail cookie login setup via `BrowserManager`.
- `data_scrap_stage1.py` — Stage 1 Google SERP scraper collecting `title`, `link`, `news_date`, and `meta_desc` across monthly windows with `status.json` resume support.
- `khulna_filters.py` — Bilingual (Bangla & English) Khulna City location dictionary (8 KMP thanas + 66 KCC areas/landmarks), 14 crime type categories, and regex helpers for ages and `Name (Age)` pairs.
- `data_scrap_stage2.py` — Stage 2 individual article scraper (`requests` + `BeautifulSoup` + optional `BrowserManager` fallback) with `stage2_status.json` resume support.
- `generate_visuals.py` — Cleans/re-filters Stage 2 data into `khulna_city_crime_clean.csv` and generates 5 high-DPI visualization PNGs in `visuals/`.

## Generated Visualizations (`visuals/`)

1. `1_location_crime_heatmap.png` — Location × Crime Type matrix heatmap (top 15 Khulna City hotspots)
2. `2_month_crime_heatmap.png` — Month × Crime Type temporal intensity heatmap
3. `3_top_locations_stacked.png` — Stacked horizontal bar chart of top Khulna City hotspots by crime type
4. `4_monthly_trend_and_share.png` — Monthly crime news trend and crime category breakdown
5. `5_khulna_city_geo_kde_heatmap.png` — Spatial crime density heatmap (Latitude / Longitude KDE + hotspot bubbles)

## Usage

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Save Gmail cookies for Google Search
python setup_gmail_profile.py

# 3. Stage 1: Scrape Google SERP links
python data_scrap_stage1.py

# 4. Stage 2: Scrape individual news articles & extract location/crime
python data_scrap_stage2.py

# 5. Generate clean dataset & PNG heatmaps/charts
python generate_visuals.py
```
