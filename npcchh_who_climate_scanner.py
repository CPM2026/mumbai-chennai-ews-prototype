# Part 1 of 5: Imports, Header & Official NPCCHH / WHO Case Definitions
from datetime import date, timedelta
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="NPCCHH & WHO Climate-Health Surveillance", layout="wide"
)
st.title(
    "🛰️ NPCCHH & WHO Climate-Sensitive Public Health Media & Trend Scanner"
)
st.caption(
    "3-Year Historical & Live Event-Based Surveillance | Official NPCCHH Case"
    " Definitions | Geographic Ward Mapping & Full CSV Export"
)

NPCCHH_DEFINITIONS = dict((
    (
        "1. Heat-Related Illness (NPCCHH)",
        dict((
            (
                "definition",
                "**NPCCHH Heatstroke:** Core body temp >= 40.0°C (104°F) + CNS"
                " dysfunction (delirium, seizures, coma). **Heat Exhaustion:**"
                " Temp 37–40°C with profuse sweating, dizziness, syncope, or"
                " dehydration.",
            ),
            (
                "en_q",
                '("heat wave" OR "heatwave" OR "heatstroke" OR "heat stroke" OR'
                ' "sunstroke" OR "heat exhaustion" OR "extreme heat")',
            ),
            (
                "ta_q",
                '("வெப்ப அலை" OR "வெயில் தாக்கம்" OR "சூரிய தாக்கம்" OR "அனல்'
                ' காற்று" OR "நீர்ச்சத்து குறைபாடு")',
            ),
            (
                "mr_q",
                '("उष्णतेची लाट" OR "उष्माघात" OR "कडक ऊन" OR "निर्जलीकरण")',
            ),
        )),
    ),
    (
        "2. Vector-Borne Diseases (NPCCHH / NVBDCP)",
        dict((
            (
                "definition",
                "**ICMR AUFI Priority 1A / NVBDCP:** Acute fever >= 38.0°C (<="
                " 14 days) without localization; NS1/IgM positive Dengue,"
                " Chikungunya, or Malaria driven by rainfall & temperature lags.",
            ),
            (
                "en_q",
                '("dengue" OR "chikungunya" OR "malaria" OR "mosquito breeding"'
                ' OR "vector borne")',
            ),
            (
                "ta_q",
                '("டெங்கு" OR "சிக்குன்குனியா" OR "மலேரியா" OR "கொசு ஒழிப்பு")',
            ),
            (
                "mr_q",
                '("डेंग्यू" OR "चिकनगुनिया" OR "मलेरिया" OR "डास उत्पत्ती")',
            ),
        )),
    ),
    (
        "3. Water-Borne & Flood Infections (NPCCHH / IDSP)",
        dict((
            (
                "definition",
                "**NPCCHH / IDSP:** Leptospirosis (fever + calf"
                " myalgia/jaundice post-floodwater exposure) & Acute Diarrheal"
                " Disease (>= 3 loose stools/day) / Cholera from water"
                " contamination.",
            ),
            (
                "en_q",
                '("leptospirosis" OR "cholera" OR "diarrhoea" OR'
                ' "gastroenteritis" OR "contaminated water")',
            ),
            (
                "ta_q",
                '("எலிக்காய்ச்சல்" OR "காலரா" OR "வயிற்றுப்போக்கு" OR "குடிநீர்'
                ' மாசு")',
            ),
            (
                "mr_q",
                '("लेप्टोस्पायरोसिस" OR "कॉलरा" OR "अतिसार" OR "दूषित पाणी")',
            ),
        )),
    ),
    (
        "4. Air Pollution & Respiratory Illness (NPCCHH Sentinel)",
        dict((
            (
                "definition",
                "**NPCCHH Air Pollution Sentinel:** Acute ER/OPD surge in"
                " Asthma, COPD, or Acute Respiratory Illness (ARI) triggered by"
                " AQI > 200 (Poor–Severe) or post-flood mold.",
            ),
            (
                "en_q",
                '("air quality" OR "AQI" OR "smog" OR "asthma" OR "respiratory'
                ' illness" OR "air pollution")',
            ),
            ("ta_q", '("காற்று மாசு" OR "ஆஸ்துமா" OR "சுவாச கோளாறு")'),
            ("mr_q", '("हवा प्रदूषण" OR "दमा" OR "श्वसन विकार")'),
        )),
    ),
    (
        "5. Extreme Weather Injuries & Trauma (NPCCHH / NDMA)",
        dict((
            (
                "definition",
                "**NPCCHH Disaster Morbidity:** Flood drowning, electrocution,"
                " cyclone structural collapse, and extreme-weather road traffic"
                " accidents (RTAs).",
            ),
            (
                "en_q",
                '("waterlogging" OR "urban flood" OR "drowning" OR'
                ' "electrocution" OR "cyclone")',
            ),
            (
                "ta_q",
                '("மழை நீர் தேக்கம்" OR "வெள்ளம்" OR "புயல்" OR "மின்சாரம்'
                ' தாக்கி")',
            ),
            ("mr_q", '("पाणी साचले" OR "पूर" OR "चक्रीवादळ" OR "वीज पडून")'),
        )),
    ),
))

# Part 2 of 5: Chennai & Mumbai Ward Coordinates + Sidebar Controls
GEO_LOCATIONS = dict((
    (
        "Chennai",
        dict((
            ("Manali", (13.1667, 80.2583)),
            ("Ambattur", (13.1143, 80.1548)),
            ("Tondiarpet", (13.1261, 80.2896)),
            ("Royapuram", (13.1137, 80.2954)),
            ("Tiruvottiyur", (13.1601, 80.3005)),
            ("Madhavaram", (13.1488, 80.2306)),
            ("Anna Nagar", (13.0850, 80.2101)),
            ("Teynampet", (13.0405, 80.2503)),
            ("Kodambakkam", (13.0521, 80.2255)),
            ("Guindy", (13.0067, 80.2206)),
            ("Adyar", (13.0012, 80.2565)),
            ("Perungudi", (12.9654, 80.2461)),
            ("Sholinganallur", (12.9010, 80.2279)),
            ("Tambaram", (12.9249, 80.1000)),
            ("Velachery", (12.9815, 80.2180)),
            ("North Chennai", (13.1350, 80.2750)),
            ("Chennai (Citywide)", (13.0827, 80.2707)),
        )),
    ),
    (
        "Mumbai",
        dict((
            ("Colaba (Ward A)", (18.9067, 72.8147)),
            ("Byculla (Ward E)", (18.9750, 72.8333)),
            ("Matunga (Ward F/N)", (19.0269, 72.8553)),
            ("Dadar (Ward G/N)", (19.0178, 72.8478)),
            ("Worli (Ward G/S)", (19.0166, 72.8172)),
            ("Bandra (Ward H/W)", (19.0596, 72.8295)),
            ("Andheri (Ward K/E)", (19.1136, 72.8697)),
            ("Kurla (Ward L)", (19.0726, 72.8845)),
            ("Chembur (Ward M/W)", (19.0522, 72.9005)),
            ("Govandi (Ward M/E)", (19.0558, 72.9150)),
            ("Ghatkopar (Ward N)", (19.0860, 72.9080)),
            ("Malad (Ward P/N)", (19.1874, 72.8484)),
            ("Borivali (Ward R/C)", (19.2307, 72.8567)),
            ("Bhandup (Ward S)", (19.1511, 72.9372)),
            ("Mulund (Ward T)", (19.1726, 72.9565)),
            ("Mumbai (Citywide)", (19.0760, 72.8777)),
        )),
    ),
))

st.sidebar.header("⚙️ Surveillance Controls")
city = st.sidebar.selectbox("Select City (MSU):", ("Chennai", "Mumbai"))
category = st.sidebar.selectbox(
    "Select NPCCHH / WHO Category:", tuple(NPCCHH_DEFINITIONS.keys())
)
scan_all_mode = st.sidebar.checkbox(
    "Scan ALL 5 NPCCHH Categories Together (Master Export)", value=False
)

st.sidebar.subheader("📅 3-Year Calendar Range (2024–2026)")
min_date = date(2024, 1, 1)
max_date = date.today()
default_start = date(2024, 1, 1)

date_range = st.sidebar.date_input(
    "Select Start & End Date:",
    value=(default_start, max_date),
    min_value=min_date,
    max_value=max_date,
)

if len(date_range) == 2:
  start_dt, end_dt = date_range
else:
  start_dt, end_dt = default_start, max_date

cat_meta = NPCCHH_DEFINITIONS.get(category)
st.info(
    f"**Official Case Definition — {category}:**\n\n"
    + cat_meta.get("definition", "")
)

# Part 3 of 5: Safe Geolocation & Severity Classification (Zero Indexing Brackets)
def classify_severity(text):
  t = text.lower()
  if any(
      k in t
      for k in (
          "death",
          "died",
          "dies",
          "fatal",
          "collapse",
          "icu",
          "உயிரிழப்பு",
          "மரணம்",
          "मृत्यू",
          "बळी",
      )
  ):
    return "🔴 Critical / Fatality"
  elif any(
      k in t
      for k in (
          "hospital",
          "opd",
          "admitted",
          "cases",
          "surge",
          "outbreak",
          "108",
          "மருத்துவமனை",
          "रुग्ण",
      )
  ):
    return "🟠 Clinical / Morbidity Surge"
  else:
    return "🟡 Advisory / Meteorological"


def match_geo(text, city_name):
  locs = GEO_LOCATIONS.get(city_name)
  t_low = text.lower()
  for name, coords in locs.items():
    short_name, _, _ = name.partition(" (")
    short_key = short_name.strip().lower()
    lat, lon = coords
    if short_key != city_name.lower() and short_key in t_low:
      return name, lat, lon
  default_key = f"{city_name} (Citywide)"
  def_lat, def_lon = locs.get(default_key)
  return default_key, def_lat, def_lon


# Part 4 of 5: Multi-Year RSS Fetcher Engine (collect_3yr_data)
def fetch_rss_feed(q_str, hl, ceid, lang_name, city_name, cat_label):
  q_enc = urllib.parse.quote(q_str)
  url = (
      "https://"
      + "news.google."
      + f"com/rss/search?q={q_enc}&hl={hl}&gl=IN&ceid={ceid}"
  )
  req = urllib.request.Request(
      url, headers=dict((("User-Agent", "Mozilla/5.0"),))
  )
  xml_bytes = urllib.request.urlopen(req, timeout=12).read()
  root = ET.fromstring(xml_bytes)
  rows = list()
  for item in root.findall(".//item"):
    raw_title = (
        item.find("title").text if item.find("title") is not None else ""
    )
    link = item.find("link").text if item.find("link") is not None else ""
    pub_raw = (
        item.find("pubDate").text if item.find("pubDate") is not None else ""
    )
    src_tag = item.find("source")

    # Separate clean Headline from Source name
    if " - " in raw_title:
      clean_title, _, parsed_src = raw_title.rpartition(" - ")
    else:
      clean_title, parsed_src = raw_title, "News Outlet"
    source_name = (
        src_tag.text
        if (src_tag is not None and src_tag.text)
        else parsed_src
    )

    try:
      pub_dt = pd.to_datetime(pub_raw, utc=True).tz_localize(None)
    except Exception:
      pub_dt = pd.Timestamp.now()
    place, lat, lon = match_geo(clean_title, city_name)

    # Combine URL + '#' + Headline so LinkColumn renders Headline text as a clickable link
    safe_label = clean_title.replace("#", " ")
    clickable_link = f"{link}#{safe_label}"

    rows.append(
        dict((
            ("Date", pub_dt),
            ("Year_Month", pub_dt.strftime("%Y-%m")),
            ("City", city_name),
            ("NPCCHH_Category", cat_label),
            ("Language", lang_name),
            ("Severity", classify_severity(clean_title)),
            ("Geographic_Place", place),
            ("Latitude", lat),
            ("Longitude", lon),
            ("Headline", clean_title),
            ("Clickable_Headline", clickable_link),
            ("Source", source_name),
            ("URL", link),
        ))
    )
  return rows


@st.cache_data(ttl=600)
def collect_3yr_data(city_name, target_cats):
  year_slices = list(("", " 2026", " 2025", " 2024"))
  collected = list()
  for cat_key in target_cats:
    cfg = NPCCHH_DEFINITIONS.get(cat_key)
    base_en = f"{cfg.get('en_q')} {city_name}"
    if city_name == "Chennai":
      base_loc, loc_hl, loc_ceid, loc_label = (
          f"{cfg.get('ta_q')} சென்னை",
          "ta",
          "IN:ta",
          "Tamil",
      )
    else:
      base_loc, loc_hl, loc_ceid, loc_label = (
          f"{cfg.get('mr_q')} मुंबई",
          "mr",
          "IN:mr",
          "Marathi",
      )

    for yr_tag in year_slices:
      try:
        collected.extend(
            fetch_rss_feed(
                base_en + yr_tag,
                "en-IN",
                "IN:en",
                "English",
                city_name,
                cat_key,
            )
        )
      except Exception:
        pass
      try:
        collected.extend(
            fetch_rss_feed(
                base_loc + yr_tag,
                loc_hl,
                loc_ceid,
                loc_label,
                city_name,
                cat_key,
            )
        )
      except Exception:
        pass

  out_df = pd.DataFrame(collected)
  if not out_df.empty:
    out_df = out_df.drop_duplicates(
        subset=list(("Headline", "NPCCHH_Category"))
    ).sort_values("Date", ascending=False)
  return out_df


# Part 5 of 5: Calendar Filtering, KPIs, 3-Year Chart, Geo Map & CSV Export
target_categories = (
    tuple(NPCCHH_DEFINITIONS.keys()) if scan_all_mode else (category,)
)

with st.spinner(
    f"Scanning 3-year & live bilingual archives for {city} ({start_dt} to"
    f" {end_dt})..."
):
  df_raw = collect_3yr_data(city, target_categories)

if not df_raw.empty:
  s_ts = pd.to_datetime(start_dt)
  e_ts = pd.to_datetime(end_dt) + pd.Timedelta(days=1)
  df_res = df_raw.loc[
      (df_raw.Date >= s_ts) & (df_raw.Date <= e_ts)
  ].copy()
else:
  df_res = pd.DataFrame()

if not df_res.empty:
  k1, k2, k3, k4 = st.columns(4)
  k1.metric("Total Signals Extracted", len(df_res))
  k2.metric(
      "🔴 Critical / Fatality Signals",
      int((df_res.Severity == "🔴 Critical / Fatality").sum()),
  )
  k3.metric(
      "🟠 Clinical / Hospital Surges",
      int((df_res.Severity == "🟠 Clinical / Morbidity Surge").sum()),
  )
  k4.metric(
      "Distinct Wards / Zones Flagged",
      int(df_res.Geographic_Place.nunique()),
  )

  csv_all = df_res.to_csv(index=False).encode("utf-8")
  st.download_button(
      label=(
          f"⬇️ Download Complete Dataset ({len(df_res)} Records — {city} |"
          f" {start_dt} to {end_dt}) [CSV]"
      ),
      data=csv_all,
      file_name=f"NPCCHH_WHO_Media_Scan_{city}_{start_dt}*to*{end_dt}.csv",
      mime="text/csv",
  )

  st.divider()
  col_trend, col_geo = st.columns((1.2, 1))

  with col_trend:
    st.subheader(f"📈 3-Year Temporal Trend ({start_dt} to {end_dt})")
    group_col = "NPCCHH_Category" if scan_all_mode else "Severity"
    trend_df = (
        df_res.groupby(list(("Year_Month", group_col)))
        .size()
        .reset_index(name="Signal_Count")
    )
    fig_t = px.bar(
        trend_df,
        x="Year_Month",
        y="Signal_Count",
        color=group_col,
        labels=dict(
            (("Year_Month", "Month"), ("Signal_Count", "Media Signals"))
        ),
    )
    fig_t.update_xaxes(tickangle=-35)
    st.plotly_chart(fig_t, width="stretch")

  with col_geo:
    st.subheader(f"🗺️ Geographic Hotspot Map ({city} Wards / Zones)")
    geo_agg = (
        df_res.groupby(list(("Geographic_Place", "Latitude", "Longitude")))
        .size()
        .reset_index(name="Alert_Count")
    )
    fig_map = px.scatter_map(
        geo_agg,
        lat="Latitude",
        lon="Longitude",
        size="Alert_Count",
        color="Alert_Count",
        hover_name="Geographic_Place",
        color_continuous_scale="YlOrRd",
        size_max=28,
        zoom=10,
        map_style="carto-positron",
    )
    fig_map.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=380)
    st.plotly_chart(fig_map, width="stretch")

  st.divider()
  st.subheader("📋 Complete Extracted Surveillance Records (Live & Historical)")
  all_places = sorted(df_res.Geographic_Place.unique())
  place_filter = st.multiselect(
      "Filter by Geographic Place / Zone:",
      options=all_places,
      default=all_places,
  )
  view_df = df_res.loc[df_res.Geographic_Place.isin(place_filter)]
  display_cols = list((
      "Date",
      "NPCCHH_Category",
      "Language",
      "Severity",
      "Geographic_Place",
      "Headline",
      "URL",
  ))
  st.divider()
  st.subheader("📋 Complete Extracted Surveillance Records (Live & Historical)")
  all_places = sorted(df_res.Geographic_Place.unique())
  place_filter = st.multiselect(
      "Filter by Geographic Place / Zone:",
      options=all_places,
      default=all_places,
  )
  view_df = df_res.loc[df_res.Geographic_Place.isin(place_filter)]

  display_cols = list((
      "Date",
      "NPCCHH_Category",
      "Language",
      "Severity",
      "Geographic_Place",
      "Clickable_Headline",
      "Source",
  ))
  st.dataframe(
      view_df.loc[:, display_cols],
      width="stretch",
      hide_index=True,
      column_config=dict((
          (
              "Clickable_Headline",
              st.column_config.LinkColumn(
                  "Headline (Click to Open)",
                  display_text=r"https?://[^#]+#(.*)",
              ),
          ),
          ("Source", st.column_config.TextColumn("Source")),
      )),
  )
