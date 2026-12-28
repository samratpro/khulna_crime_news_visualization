"""Generate Khulna City crime heatmaps and charts using pure Python (pandas, matplotlib, seaborn).

Reads `khulna_news_stage2.csv`, re-applies the refined Khulna City location and
crime filters from `khulna_filters.py`, exports `khulna_city_crime_clean.csv`,
and saves 5 high-DPI PNG charts in `visuals/`:
  1. `visuals/1_location_crime_heatmap.png`     (Location x Crime Matrix Heatmap)
  2. `visuals/2_month_crime_heatmap.png`        (Month x Crime Temporal Heatmap)
  3. `visuals/3_top_locations_stacked.png`      (Top Khulna City Hotspots Stacked Bar)
  4. `visuals/4_monthly_trend_and_share.png`    (Monthly Trend & Crime Distribution)
  5. `visuals/5_khulna_city_geo_kde_heatmap.png`(Geographic Spatial Density Heatmap)
"""

import csv
import os
import sys
from typing import Dict, List, Tuple

from bs4 import BeautifulSoup
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from khulna_filters import KHULNA_LOCATIONS, extract_crime_types, extract_khulna_locations

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

INPUT_CSV = "khulna_news_stage2.csv"
CLEAN_CSV = "khulna_city_crime_clean.csv"
OUT_DIR = "visuals"

LOC_BN: Dict[str, str] = {
    name: str(info["bn"][0]) for name, info in KHULNA_LOCATIONS.items()
}
LOC_BN["Khulna City (General)"] = "খুলনা মহানগর (সাধারণ)"

CRIME_BN: Dict[str, str] = {
    "Murder / Homicide": "খুন / হত্যা",
    "Arrest / Detention": "গ্রেপ্তার / আটক",
    "Shooting / Gunfire": "গুলি / গোলাগুলি",
    "Extortion": "চাঁদাবাজি",
    "Snatching / Robbery": "ছিনতাই / ডাকাতি",
    "Mob Violence": "গণপিটুনি",
    "Assault / Clash": "হামলা / সংঘর্ষ",
    "Arms & Explosives": "অস্ত্র ও বিস্ফোরক",
    "Drugs / Narcotics": "মাদক",
    "Rape / Sexual Assault": "ধর্ষণ / যৌন নির্যাতন",
    "Abduction / Kidnapping": "অপহরণ",
    "Theft / Burglary": "চুরি",
    "Arson / Vandalism": "অগ্নিসংযোগ / ভাঙচুর",
    "Case / Legal Action": "মামলা / আইনি ব্যবস্থা",
    "Other Crimes": "অন্যান্য অপরাধ",
}

# Coordinates (lat, lon) for Khulna City locations
KHULNA_COORDS: Dict[str, Tuple[float, float]] = {
    "Khulna Sadar": (22.8152, 89.5668),
    "Sonadanga": (22.8214, 89.5462),
    "Khalishpur": (22.8475, 89.5382),
    "Daulatpur": (22.8780, 89.5205),
    "Khan Jahan Ali": (22.8980, 89.5060),
    "Labanchora": (22.7855, 89.5745),
    "Harintana": (22.7965, 89.5280),
    "Aranghata": (22.8855, 89.5015),
    "Shibbari": (22.8241, 89.5532),
    "Boyra": (22.8382, 89.5350),
    "Nirala": (22.8048, 89.5518),
    "Gollamari": (22.8065, 89.5385),
    "Moylapota": (22.8126, 89.5535),
    "Tutpara": (22.8058, 89.5675),
    "Dakbangla": (22.8186, 89.5646),
    "Picture Palace": (22.8168, 89.5635),
    "Ferighat": (22.8208, 89.5612),
    "Royal More": (22.8155, 89.5588),
    "Power House More": (22.8205, 89.5578),
    "Jora Gate": (22.8270, 89.5510),
    "New Market": (22.8295, 89.5465),
    "Sheikhpara": (22.8168, 89.5508),
    "Bagmara": (22.8028, 89.5692),
    "Banargati": (22.8135, 89.5435),
    "Mujgunni": (22.8425, 89.5355),
    "Goberchaka": (22.8182, 89.5418),
    "Rayermahal": (22.8335, 89.5235),
    "Kashipur": (22.8565, 89.5340),
    "Charerhat": (22.8595, 89.5410),
    "Notun Rasta": (22.8520, 89.5335),
    "Religate": (22.8885, 89.5145),
    "Fulbarigate": (22.9020, 89.5065),
    "Teligati": (22.8995, 89.5005),
    "Shiromoni": (22.9210, 89.4930),
    "Mirerdanga": (22.9125, 89.4970),
    "Gilatala": (22.9310, 89.4865),
    "Zero Point": (22.7978, 89.5142),
    "Mohammadnagar": (22.7960, 89.5410),
    "Bastuhara": (22.8365, 89.5425),
    "Pabla": (22.8740, 89.5190),
    "Maheshwarpasha": (22.8850, 89.5160),
    "Deana": (22.8825, 89.5105),
    "Goalkhali": (22.8345, 89.5355),
    "Goalpara": (22.8495, 89.5415),
    "Nayabati": (22.8535, 89.5365),
    "Boikali": (22.8340, 89.5470),
    "Jinnahpara": (22.7895, 89.5695),
    "Iqbal Nagar": (22.8115, 89.5635),
    "Dolkhola": (22.8105, 89.5585),
    "Shantidham": (22.8135, 89.5570),
    "Taltola": (22.8015, 89.5645),
    "Kalibari": (22.8195, 89.5690),
    "Alamnagar": (22.8405, 89.5285),
    "Nabinagar": (22.8075, 89.5485),
    "Sattar Gate": (22.8895, 89.5125),
    "Boro Bazar": (22.8192, 89.5705),
    "Nutan Bazar": (22.8085, 89.5715),
    "Rupsha Ghat": (22.8045, 89.5785),
    "Hadis Park": (22.8152, 89.5648),
    "PTI More": (22.8115, 89.5605),
    "Satrasta More": (22.8118, 89.5562),
    "KDA Avenue": (22.8185, 89.5540),
    "BIDC Road": (22.8465, 89.5390),
    "Khan Jahan Ali Road": (22.8105, 89.5630),
    "Upper Jessore Road": (22.8178, 89.5610),
    "Lower Jessore Road": (22.8198, 89.5625),
    "Sher-e-Bangla Road": (22.8130, 89.5515),
    "Hazi Mohsin Road": (22.8145, 89.5615),
    "South Central Road": (22.8138, 89.5645),
    "Samsur Rahman Road": (22.8128, 89.5620),
    "KUET": (22.9006, 89.5024),
    "Khulna University": (22.8022, 89.5339),
    "Khulna Medical College": (22.8285, 89.5370),
    "Khulna General Hospital": (22.8165, 89.5682),
    "Khulna City (General)": (22.8158, 89.5560),
}


def build_clean_dataset() -> pd.DataFrame:
    """Re-classify Stage 2 rows with Khulna City filters and export clean CSV."""
    clean_rows: List[Dict[str, object]] = []
    with open(INPUT_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            title = r.get("title", "")
            meta_desc = r.get("meta_desc", "")
            body = r.get("article_text") or meta_desc
            if "<p>" in body:
                body = BeautifulSoup(body, "html.parser").get_text("\n", strip=True)

            text = f"{title}\n{body}"
            locs = extract_khulna_locations(text, title=title)
            crimes = extract_crime_types(text)
            if not locs or not crimes:
                continue

            primary_loc = locs[0]
            lat, lon = KHULNA_COORDS.get(primary_loc, (22.8158, 89.5560))
            news_date = (r.get("news_date") or "").strip()
            year_month = news_date[:7] if len(news_date) >= 7 and news_date[:4].isdigit() else "Unknown"

            clean_rows.append(
                {
                    "title": title,
                    "link": r.get("link", ""),
                    "news_date": news_date,
                    "year_month": year_month,
                    "source": r.get("source", ""),
                    "primary_location": primary_loc,
                    "all_locations": "; ".join(locs),
                    "primary_crime_type": crimes[0],
                    "all_crime_types": "; ".join(crimes),
                    "lat": lat,
                    "lon": lon,
                    "ages_regex": r.get("ages_regex", ""),
                    "name_age_regex": r.get("name_age_regex", ""),
                    "scrape_status": r.get("scrape_status", ""),
                }
            )

    df = pd.DataFrame(clean_rows)
    df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    print(f"Saved clean Khulna City crime dataset: {CLEAN_CSV} ({len(df)} rows)")
    return df


def generate_png_charts(df: pd.DataFrame) -> None:
    """Create 5 high-resolution PNG figures with Bangla labels in `visuals/`."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams["font.sans-serif"] = ["Noto Sans Bengali", "Nirmala UI", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    plot_df = df.copy()
    plot_df["loc_bn"] = plot_df["primary_location"].map(lambda x: LOC_BN.get(x, x))
    plot_df["crime_bn"] = plot_df["primary_crime_type"].map(lambda x: CRIME_BN.get(x, x))

    # 1) Location x Crime Type Matrix Heatmap (exclude General for hotspot clarity, show top 15 specific areas)
    spec = plot_df[plot_df["primary_location"] != "Khulna City (General)"]
    top_locs = spec["loc_bn"].value_counts().head(15).index.tolist()
    top_crimes = plot_df["crime_bn"].value_counts().head(8).index.tolist()

    ct_loc_crime = pd.crosstab(spec["loc_bn"], spec["crime_bn"])
    ct_loc_crime = ct_loc_crime.reindex(index=top_locs, columns=top_crimes, fill_value=0)

    fig, ax = plt.subplots(figsize=(12, 7.5))
    sns.heatmap(
        ct_loc_crime,
        annot=True,
        fmt="d",
        cmap="YlOrRd",
        linewidths=0.5,
        cbar_kws={"label": "অপরাধ সংবাদের সংখ্যা"},
        ax=ax,
    )
    ax.set_title("খুলনা মহানগর অপরাধ হিটম্যাপ: এলাকা বনাম অপরাধের ধরন (শীর্ষ ১৫ এলাকা)", fontsize=14, fontweight="bold", pad=14)
    ax.set_xlabel("অপরাধের ধরন", fontsize=11)
    ax.set_ylabel("খুলনা মহানগর এলাকা / থানা", fontsize=11)
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "1_location_crime_heatmap.png"), dpi=300)
    plt.close(fig)

    # 2) Month x Crime Type Temporal Heatmap
    timed = plot_df[plot_df["year_month"] != "Unknown"].copy()
    ct_month = pd.crosstab(timed["crime_bn"], timed["year_month"])
    ct_month = ct_month.reindex(index=top_crimes, fill_value=0)
    ct_month = ct_month.reindex(sorted(ct_month.columns), axis=1)

    fig, ax = plt.subplots(figsize=(15, 5.5))
    sns.heatmap(
        ct_month,
        annot=True,
        fmt="d",
        cmap="rocket_r" if "rocket_r" in plt.colormaps() else "magma_r",
        linewidths=0.4,
        cbar_kws={"label": "সংবাদের সংখ্যা"},
        ax=ax,
    )
    ax.set_title("খুলনা মহানগর মাসভিত্তিক অপরাধ তীব্রতা হিটম্যাপ (২০২৪-০৮ থেকে ২০২৬-১২)", fontsize=14, fontweight="bold", pad=14)
    ax.set_xlabel("মাস", fontsize=11)
    ax.set_ylabel("অপরাধের ধরন", fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "2_month_crime_heatmap.png"), dpi=300)
    plt.close(fig)

    # 3) Top 15 Specific Khulna City Locations Stacked by Crime Type
    top6_crimes = plot_df["crime_bn"].value_counts().head(6).index.tolist()
    spec_stacked = spec[spec["loc_bn"].isin(top_locs)].copy()
    spec_stacked["crime_group"] = spec_stacked["crime_bn"].where(
        spec_stacked["crime_bn"].isin(top6_crimes), CRIME_BN["Other Crimes"]
    )
    ct_stack = pd.crosstab(spec_stacked["loc_bn"], spec_stacked["crime_group"])
    ct_stack = ct_stack.loc[ct_stack.sum(axis=1).sort_values(ascending=True).index]

    fig, ax = plt.subplots(figsize=(11.5, 7))
    ct_stack.plot(kind="barh", stacked=True, colormap="tab10", ax=ax, edgecolor="white", linewidth=0.5)
    ax.set_title("শীর্ষ ১৫ খুলনা মহানগর অপরাধপ্রবণ এলাকা (অপরাধের ধরন অনুযায়ী)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("অপরাধ সংবাদের সংখ্যা", fontsize=11)
    ax.set_ylabel("খুলনা মহানগর এলাকা / থানা", fontsize=11)
    ax.legend(title="প্রধান অপরাধের ধরন", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "3_top_locations_stacked.png"), dpi=300)
    plt.close(fig)

    # 4) Two-Panel Summary: Monthly Crime Trend + Crime Type Distribution
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1.5, 1]})

    monthly_counts = timed["year_month"].value_counts().sort_index()
    ax1.plot(monthly_counts.index, monthly_counts.values, marker="o", linewidth=2.2, color="#d62728")
    ax1.fill_between(monthly_counts.index, monthly_counts.values, color="#d62728", alpha=0.15)
    ax1.set_title("মাসভিত্তিক খুলনা মহানগর অপরাধ সংবাদের ধারা", fontsize=13, fontweight="bold")
    ax1.set_xlabel("মাস")
    ax1.set_ylabel("সংবাদের সংখ্যা")
    ax1.tick_params(axis="x", rotation=45)

    crime_counts = plot_df["crime_bn"].value_counts().head(10).sort_values(ascending=True)
    bars = ax2.barh(crime_counts.index, crime_counts.values, color=sns.color_palette("viridis", len(crime_counts)))
    for bar in bars:
        w = bar.get_width()
        ax2.text(w + 3, bar.get_y() + bar.get_height() / 2, f"{int(w)}", va="center", fontsize=9)
    ax2.set_title("অপরাধের ধরন অনুযায়ী বিভাজন (খুলনা মহানগর)", fontsize=13, fontweight="bold")
    ax2.set_xlabel("সংবাদের সংখ্যা")
    ax2.set_xlim(0, crime_counts.max() * 1.15)

    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "4_monthly_trend_and_share.png"), dpi=300)
    plt.close(fig)

    # 5) Geographic Spatial Crime Density Heatmap (Lat/Lon KDE + Hotspot Bubbles)
    geo = spec.copy()
    fig, ax = plt.subplots(figsize=(10, 8.5))
    sns.kdeplot(
        data=geo,
        x="lon",
        y="lat",
        fill=True,
        cmap="YlOrRd",
        levels=20,
        thresh=0.05,
        alpha=0.82,
        cbar=True,
        cbar_kws={"label": "ভৌগোলিক অপরাধ ঘনত্ব"},
        ax=ax,
    )

    hotspot_stats = (
        geo.groupby(["primary_location", "loc_bn", "lon", "lat"])
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )
    ax.scatter(
        hotspot_stats["lon"],
        hotspot_stats["lat"],
        s=hotspot_stats["count"] * 12 + 30,
        color="#1e293b",
        edgecolors="white",
        linewidth=1.2,
        alpha=0.85,
        zorder=4,
    )

    label_offsets = {
        "Khulna University": (-65, 8),
        "Nirala": (-4, -14),
        "Tutpara": (6, 2),
    }
    for _, row in hotspot_stats.head(12).iterrows():
        dx, dy = label_offsets.get(row["primary_location"], (6, 4))
        ax.annotate(
            f"{row['loc_bn']} ({int(row['count'])})",
            xy=(row["lon"], row["lat"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.5,
            fontweight="bold",
            color="#0f172a",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#cbd5e1", alpha=0.85),
            zorder=5,
        )

    ax.set_title("খুলনা মহানগর ভৌগোলিক অপরাধ ঘনত্ব হিটম্যাপ (অক্ষাংশ / দ্রাঘিমাংশ KDE)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("দ্রাঘিমাংশ (°পূর্ব)", fontsize=11)
    ax.set_ylabel("অক্ষাংশ (°উত্তর)", fontsize=11)
    ax.set_xlim(89.48, 89.60)
    ax.set_ylim(22.775, 22.94)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "5_khulna_city_geo_kde_heatmap.png"), dpi=300)
    plt.close(fig)

    print("Generated 5 high-DPI PNG charts with Bangla labels in visuals/")


def main() -> int:
    if not os.path.exists(INPUT_CSV):
        print(f"Missing {INPUT_CSV}")
        return 1
    os.makedirs(OUT_DIR, exist_ok=True)
    df = build_clean_dataset()
    generate_png_charts(df)
    return 0


if __name__ == "__main__":
    sys.exit(main())
