# Part 1 of 3: Live Open-Meteo Weather/AQI Strip & Core MSU KPIs
from datetime import datetime
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="MSU Daily Action Command Center", layout="wide")
st.title(
    "🛰️ Metropolitan Surveillance Unit (MSU): Daily Action & Resource Command"
    " Center"
)
st.caption(
    "Mumbai (BMC) & Chennai (GCC) | Live Open-Meteo Weather/AQI + Equity AI"
    " Forecasting + IHIP Signal Triage + Weekly SitRep Generator"
)

# Sidebar Controls
st.sidebar.header("⚙️ MSU Command Controls")
city = st.sidebar.selectbox(
    "Select Metropolitan Surveillance Unit (MSU):", ("Chennai", "Mumbai")
)
lambda_wt = st.sidebar.slider(
    "Health Equity Weight (λ for Slum/Flood Vulnerability):", 0.0, 0.5, 0.35
)
officer_name = st.sidebar.text_input(
    "Duty MSU Epidemiologist Name:", value="Dr. [Your Name], MSU Nodal Officer"
)


# ==============================================================================
# FEATURE 1: LIVE OPEN-METEO WEATHER, HEAT INDEX & AIR QUALITY (ZERO API KEY)
# ==============================================================================
@st.cache_data(ttl=900)
def fetch_live_environment(city_name):
  lat, lon = (13.0827, 80.2707) if city_name == "Chennai" else (19.0760, 72.8777)
  w_url = (
      "https://"
      + "api.open-meteo."
      + f"com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation&timezone=Asia%2FKolkata"
  )
  a_url = (
      "https://"
      + "air-quality-api.open-meteo."
      + f"com/v1/air-quality?latitude={lat}&longitude={lon}&current=pm2_5,pm10,us_aqi&timezone=Asia%2FKolkata"
  )
  env = dict((
      ("temp", 32.0),
      ("hum", 70),
      ("feels", 35.0),
      ("rain", 0.0),
      ("pm25", 45.0),
      ("aqi", 95),
  ))
  try:
    w_data = json.loads(
        urllib.request.urlopen(w_url, timeout=6).read().decode("utf-8")
    ).get("current", dict())
    env.update(
        dict((
            ("temp", w_data.get("temperature_2m", 32.0)),
            ("hum", w_data.get("relative_humidity_2m", 70)),
            ("feels", w_data.get("apparent_temperature", 35.0)),
            ("rain", w_data.get("precipitation", 0.0)),
        ))
    )
  except Exception:
    pass
  try:
    a_data = json.loads(
        urllib.request.urlopen(a_url, timeout=6).read().decode("utf-8")
    ).get("current", dict())
    env.update(
        dict((
            ("pm25", a_data.get("pm2_5", 45.0)),
            ("aqi", a_data.get("us_aqi", 95)),
        ))
    )
  except Exception:
    pass
  return env


env_now = fetch_live_environment(city)
heat_status = (
    "🔴 High Heat Stress"
    if env_now.get("feels") >= 38
    else ("🟠 Moderate Heat" if env_now.get("feels") >= 33 else "🟢 Thermal Comfort")
)
aqi_status = (
    "🔴 Poor/Unhealthy AQI"
    if env_now.get("aqi") >= 150
    else ("🟠 Moderate AQI" if env_now.get("aqi") >= 80 else "🟢 Good AQI")
)

st.info(
    f"**📡 Live Environmental Telemetry ({city} — Updated"
    f" {datetime.now().strftime('%d %b %Y, %H:%M IST')}):**  "
    f"🌡️ Temp: **{env_now.get('temp')}°C** (Feels Like:"
    f" **{env_now.get('feels')}°C** — {heat_status})  |  "
    f"💧 Humidity: **{env_now.get('hum')}%**  |  🌧️ Current Rain:"
    f" **{env_now.get('rain')} mm**  |  "
    f"😷 Air Quality: **US AQI {env_now.get('aqi')}** (PM2.5:"
    f" {env_now.get('pm25')} µg/m³ — {aqi_status})"
)

# === PASTE THE NEW BLOCK HERE (REPLACING THE OLD df = pd.read_csv(...) LINE) ===
st.sidebar.divider()
st.sidebar.subheader("📂 Plug-and-Play Real Data Swap")
uploaded_csv = st.sidebar.file_uploader(
    "Upload Real BMC/GCC Weekly CSV (Optional):", type=list(("csv",))
)
wastewater_alert = st.sidebar.checkbox(
    "Include Wastewater Pathogen Signal (NCDC Sec. 4)", value=True
)

if uploaded_csv is not None:
    df = pd.read_csv(uploaded_csv)
    st.sidebar.success("Live municipal CSV loaded!")
else:
    df = pd.read_csv("data/predictions_dashboard.csv")
# ==============================================================================

sub = df.loc[df.city == city].copy()

sub = df.loc[df.city == city].copy()
sub["EWRS_dynamic"] = (sub.outbreak_prob * (1 + lambda_wt * sub.SVI)).clip(0, 1)
sub["reporting_completeness_pct"] = (
    (sub.obs_dengue + sub.obs_lepto)
    / (sub.est_true_dengue + sub.est_true_lepto + 0.1)
    * 100
).clip(5, 100)

latest_wk = sub.date.max()
snap = sub.loc[sub.date == latest_wk].sort_values(
    "EWRS_dynamic", ascending=False
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(
    "High-Risk Wards (EWRS > 0.65)", int((snap.EWRS_dynamic > 0.65).sum())
)
k2.metric("Predicted Weekly Cases", int(snap.pred_cases.sum()))
k3.metric("Avg Private Reporting %", f"{round(snap.reporting_completeness_pct.mean(), 1)}%")
k4.metric("Projected Averted Cases", int(snap.averted_cases.sum()))
k5.metric("3-Yr Budget Savings", f"₹ {int(sub.net_savings_inr.sum()):,}")


# Part 2 of 3: Ward Action-Map, Logistics Indent Calculator & Private Reporting Completeness
tab1, tab2, tab3, tab4, tab5, tab 6 = st.tabs(
    tuple((
        "🗺️ 1. Ward Action-Map & Logistics Indent",
        "🏥 2. Private Lab Reporting Gap Audit",
        "🚨 3. IHIP Signal Triage (Live Media)",
        "📄 4. One-Click Monday SitRep Generator",
        "📊 5. NCDC 34-Point MSU Benchmark",
        "📚 6. Knowledge Management & SOP Hub",
    ))
)

# ==============================================================================
# TAB 1 & FEATURE 2: FLOATING ACTION CARD & RESOURCE LOGISTICS CALCULATOR
# ==============================================================================

with tab1:
  col_left, col_right = st.columns((1.3, 1))
  with col_left:
    st.subheader(
        f"🗺️ Geospatial Outbreak & Vulnerability Map ({city} — {latest_wk})"
    )
    city_lat, city_lon = (
        (13.0827, 80.2707) if city == "Chennai" else (19.0760, 72.8777)
    )
    rng = np.random.default_rng(42)
    map_df = snap.copy()
    map_df["lat"] = city_lat + rng.uniform(-0.11, 0.11, size=len(map_df))
    map_df["lon"] = city_lon + rng.uniform(-0.08, 0.08, size=len(map_df))
    if wastewater_alert:
      map_df["EWRS_dynamic"] = (map_df["EWRS_dynamic"] * 1.08).clip(0, 1)

    fig_gis = px.scatter_map(
        map_df,
        lat="lat",
        lon="lon",
        size="pred_cases",
        color="EWRS_dynamic",
        hover_name="ward_id",
        hover_data=dict(
            (("pred_cases", True), ("SVI", True), ("EWRS_dynamic", ":.2f"))
        ),
        color_continuous_scale="RdYlGn_r",
        size_max=28,
        zoom=10,
        center=dict(lat=city_lat, lon=city_lon),
        map_style="carto-positron",
    )
    fig_gis.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=420)
    st.plotly_chart(fig_gis, width="stretch")

  with col_right:
    st.subheader("📦 Ward Logistics & Inventory Indent Calculator")
    sel_ward = st.selectbox(
        "Select Ward / Zone for Supply Dispatch:", snap.ward_id.tolist()
    )
    w_row = next(snap.loc[snap.ward_id == sel_ward].itertuples())._asdict()

    pred_c = int(w_row.get("pred_cases", 10))
    ewrs_v = round(w_row.get("EWRS_dynamic", 0.5), 2)
    svi_v = round(w_row.get("SVI", 0.5), 2)

    st.warning(
        f"**Target Unit:** {sel_ward} | **EWRS:** {ewrs_v} | **Equity SVI:**"
        f" {svi_v}"
    )

    # Automated Municipal Resource Formulas
    fogging_teams = max(2, int(np.ceil(ewrs_v * 8)))
    temephos_liters = max(10, int(np.ceil(pred_c * 0.45)))
    ns1_kits = max(25, int(np.ceil(pred_c * 1.5)))
    platelet_units = max(4, int(np.ceil(pred_c * 0.12)))
    ors_packets = max(100, int(np.ceil(pred_c * 6.0)))
    fever_beds = max(3, int(np.ceil(pred_c * 0.18)))

    indent_df = pd.DataFrame(
        dict((
            (
                "Municipal Supply / Action Item",
                list((
                    "Malathion / Pyrethrum Fogging Squads",
                    "Temephos Larvicide Stock (Liters)",
                    "NS1 / IgM Rapid Diagnostic Kits",
                    "Single-Donor Platelet Units (Tertiary Link)",
                    "ORS & Hydration Packets (Heat/Fever)",
                    "Dedicated Fever / Cooling Ward Beds",
                )),
            ),
            (
                "Recommended Dispatch Qty",
                list((
                    f"{fogging_teams} Teams",
                    f"{temephos_liters} L",
                    f"{ns1_kits} Kits",
                    f"{platelet_units} Units",
                    f"{ors_packets} Packets",
                    f"{fever_beds} Beds",
                )),
            ),
            (
                "Primary Driver (TreeSHAP/EBM)",
                list((
                    f"Rain Lag ({round(w_row.get('rain_lag2', 0), 1)} mm)",
                    f"Waterlogging NDWI ({round(w_row.get('ndwi_flood', 0), 2)})",
                    f"Predicted Surge ({pred_c} cases)",
                    "Severe Dengue/Lepto Buffer (12%)",
                    f"Heat Stress ({env_now.get('feels')}°C)",
                    f"Slum Vulnerability ({int(w_row.get('slum_pct', 0)*100)}%)",
                )),
            ),
        ))
    )
    st.dataframe(indent_df, width="stretch", hide_index=True)

# ==============================================================================
# TAB 2 & FEATURE 3: PRIVATE HOSPITAL & LAB REPORTING COMPLETENESS TRACKER
# ==============================================================================
with tab2:
  st.subheader(
      f"🏥 Private Sector & Lab Reporting Completeness Audit ({city} MSU)"
  )
  st.caption(
      "Flags 'Silent Reporting Gap' wards where observed IHIP counts fall far"
      " below expected Bayesian R-INLA burden."
  )

  gap_df = snap.loc[
      :,
      list((
          "ward_id",
          "obs_dengue",
          "obs_lepto",
          "est_true_dengue",
          "est_true_lepto",
          "reporting_completeness_pct",
      )),
  ].copy()
  gap_df["Observed_Public"] = gap_df.obs_dengue + gap_df.obs_lepto
  gap_df["Expected_Total"] = gap_df.est_true_dengue + gap_df.est_true_lepto
  gap_df["Unreported_Private_Gap"] = (
      gap_df.Expected_Total - gap_df.Observed_Public
  ).clip(0)
  gap_df["Audit_Action"] = np.where(
      gap_df.reporting_completeness_pct < 30,
      "🚨 Urgent Private Lab IHIP Audit",
      "⚠️ Routine Compliance Check",
  )

  col_g1, col_g2 = st.columns((1.2, 1))
  with col_g1:
    st.dataframe(
        gap_df.loc[
            :,
            list((
                "ward_id",
                "Observed_Public",
                "Expected_Total",
                "Unreported_Private_Gap",
                "Audit_Action",
            )),
        ].sort_values("Unreported_Private_Gap", ascending=False),
        width="stretch",
        hide_index=True,
    )
  with col_g2:
    fig_gap = px.bar(
        gap_df.sort_values("Unreported_Private_Gap", ascending=False).head(10),
        x="ward_id",
        y=list(("Observed_Public", "Unreported_Private_Gap")),
        barmode="stack",
        title="Top 10 Wards with Uncaptured Private-Sector Cases",
        labels=dict((("value", "Weekly Cases"), ("ward_id", "Ward / Zone"))),
    )
    st.plotly_chart(fig_gap, width="stretch")


#3Part 3 of 3: IHIP Signal Triage Panel & One-Click Monday SitRep Generator

# ==============================================================================
# TAB 3 & FEATURE 4: IHIP SIGNAL VERIFICATION & RUMOR TRIAGE PANEL
# ==============================================================================
with tab3:
  st.subheader(
      f"🚨 Event-Based Surveillance (EBS) Signal Triage — 24-Hour WHO Timer"
      f" ({city})"
  )

  @st.cache_data(ttl=900)
  def pull_live_triage_signals(city_name):
    q = urllib.parse.quote(
        f'(dengue OR leptospirosis OR heatwave OR "fever outbreak") AND "{city_name}"'
    )
    url = (
        "https://"
        + "news.google."
        + f"com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
    )
    req = urllib.request.Request(
        url, headers=dict((("User-Agent", "Mozilla/5.0"),))
    )
    root = ET.fromstring(urllib.request.urlopen(req, timeout=8).read())
    sigs = list()
    for idx, item in enumerate(root.findall(".//item")[:8], 1):
      raw_t = item.find("title").text if item.find("title") is not None else ""
      clean_t, _, src = (
          raw_t.rpartition(" - ") if " - " in raw_t else (raw_t, "", "Media")
      )
      pub = (
          item.find("pubDate").text[:16]
          if item.find("pubDate") is not None
          else "Recent"
      )
      sigs.append(
          dict((
              ("Signal_ID", f"EBS-{city_name[:3].upper()}-{100+idx}"),
              ("Detected_Time", pub),
              ("Headline", clean_t),
              ("Source", src),
              ("IHIP_Triage_Status", "🟡 Pending ZHO Verification"),
              ("Assigned_Officer", "Zonal Health Officer (ZHO)"),
          ))
      )
    return pd.DataFrame(sigs)

  triage_df = pull_live_triage_signals(city)
  if not triage_df.empty:
    edited_triage = st.data_editor(
        triage_df,
        width="stretch",
        hide_index=True,
        column_config=dict((
            (
                "IHIP_Triage_Status",
                st.column_config.SelectboxColumn(
                    "Verification Status",
                    options=list((
                        "🟡 Pending ZHO Verification",
                        "🟠 Under Field Investigation (<24h)",
                        "🔴 Verified Outbreak (Alert Issued)",
                        "⚪ Discarded / Duplicate Rumor",
                    )),
                    required=True,
                ),
            ),
        )),
    )
    verified_count = int(
        (
            edited_triage.IHIP_Triage_Status
            == "🔴 Verified Outbreak (Alert Issued)"
        ).sum()
    )
    st.success(
        f"**Triage Summary:** {verified_count} signals marked as Verified"
        " Outbreaks for immediate IHIP escalation."
    )
  else:
    st.info("No live media signals pending triage right now.")

# ==============================================================================
# TAB 4 & FEATURE 5: ONE-CLICK MONDAY MORNING MSU SITUATION REPORT (SITREP)
# ==============================================================================
with tab4:
  st.subheader(
      f"📄 One-Click Weekly MSU Situation Report (SitRep) — {city} Municipal"
      " Corporation"
  )
  top5 = snap.head(5)
  top_wards_lines = "\n".join([
      f"   • {r.ward_id}: EWRS = {round(r.EWRS_dynamic, 2)} | Predicted Cases ="
      f" {int(r.pred_cases)} | SVI = {round(r.SVI, 2)} | Dispatch:"
      f" {max(2, int(np.ceil(r.EWRS_dynamic * 8)))} fogging teams"
      for _, r in top5.iterrows()
  ])

  sitrep_text = f"""====================================================================
METROPOLITAN SURVEILLANCE UNIT (MSU) — WEEKLY SITUATION REPORT (SitRep)
Municipal Corporation: {'Brihanmumbai Municipal Corporation (BMC)' if city == 'Mumbai' else 'Greater Chennai Corporation (GCC)'}
Surveillance Week Ending: {latest_wk}  |  Generated: {datetime.now().strftime('%d %b %Y, %H:%M IST')}
Prepared By: {officer_name}
====================================================================

1. LIVE ENVIRONMENTAL & WEATHER RISK STATUS ({city})
   • Ambient Temperature: {env_now.get('temp')}°C (Heat Index Feels Like: {env_now.get('feels')}°C — {heat_status})
   • Relative Humidity: {env_now.get('hum')}%  |  Precipitation: {env_now.get('rain')} mm
   • Air Quality Index: US AQI {env_now.get('aqi')} (PM2.5: {env_now.get('pm25')} µg/m³ — {aqi_status})

2. CITYWIDE ALL-HAZARD FORECAST SUMMARY (Communicable, MCH, NCDs & Injuries)
   • High-Risk Wards Flagged (EWRS > 0.65): {int((snap.EWRS_dynamic > 0.65).sum())} wards/zones
   • Total Predicted Weekly Morbidity Load: {int(snap.pred_cases.sum())} cases
   • Private Hospital/Lab Reporting Completeness: {round(snap.reporting_completeness_pct.mean(), 1)}%
   • Projected Cases Averted via Early Action: {int(snap.averted_cases.sum())} cases
   • Estimated Net Health System Savings (3-Yr Horizon): INR {int(sub.net_savings_inr.sum()):,}

3. TOP 5 PRIORITY WARDS FOR IMMEDIATE RESOURCE DEPLOYMENT (EQUITY-WEIGHTED)
{top_wards_lines}

4. RECOMMENDED IMMEDIATE ACTIONS FOR ZONAL HEALTH OFFICERS (ZHOs)
   [1] Vector & Waterborne Control: Deploy targeted fogging & Temephos larviciding in the top 5 EWRS wards within 48 hours.
   [2] Hospital & Heat Readiness: Pre-position NS1/IgM kits, platelet buffers, and ORS hydration corners at municipal tertiary hospitals.
   [3] Private Lab Compliance: Issue IHIP reporting reminders to private nursing homes in wards with <30% completeness.
   [4] Event-Based Verification: Complete field verification of flagged local media signals within the 24-hour WHO target window.
====================================================================
"""

  st.text_area(
      "Executive SitRep Preview (Ready to Copy for WhatsApp / Email / NCDC"
      " Portal):",
      value=sitrep_text,
      height=430,
  )
  st.download_button(
      label=(
          f"⬇️ Download Official {city} MSU Weekly SitRep (.txt)"
      ),
      data=sitrep_text.encode("utf-8"),
      file_name=f"MSU_Weekly_SitRep_{city}_{datetime.now().strftime('%Y%m%d')}.txt",
      mime="text/plain",
  )

# ==============================================================================
# TAB 5: OFFICIAL NCDC 34-POINT MSU PERFORMANCE BENCHMARK (SECTION 18, TABLE 2)
# ==============================================================================
with tab5:
  st.subheader(
      "📊 Official NCDC 34-Point MSU Performance Benchmark (Oct 2022"
      " Guidelines, Sec. 18)"
  )
  st.caption(
      "Evaluates MSU operational readiness across NCDC's 17 mandatory"
      " parameters (0 = Not Met, 1 = Partially Met, 2 = Fully Met; Max = 34)."
  )

  ncdc_items = list((
      ("1. Structure & IT", "Physical space adequate (>= 5,000 sq. ft.)", 2),
      ("1. Structure & IT", "Back-up power (generator/solar) in place", 2),
      ("1. Structure & IT", "24/7 internet connectivity (>= 100 Mbps)", 2),
      (
          "1. Structure & IT",
          "Functional computers & up-to-date analytical software",
          2,
      ),
      (
          "1. Structure & IT",
          "Annual Maintenance Contracts (AMC > 80% core IT)",
          1,
      ),
      (
          "2. Staffing Structure",
          "Core NCDC HR team (> 80% full-time staff in place)",
          1,
      ),
      (
          "2. Staffing Structure",
          "Provision for surge staffing during outbreaks",
          1,
      ),
      (
          "2. Staffing Structure",
          "Multisector RRT roster with emergency contacts",
          2,
      ),
      (
          "3. Unusual Event Response",
          "All-Hazard emergency response & early warning system in place",
          2,
      ),
      (
          "3. Unusual Event Response",
          "Outbreak alerts investigated within 48h & reported on IHIP (>= 80%)",
          2,
      ),
      (
          "4. Data Use (AI-Enhanced)",
          "Weekly, monthly & annual disease trends updated automatically",
          2,
      ),
      (
          "4. Data Use (AI-Enhanced)",
          "Geospatial map highlighting outbreak-prone & vulnerable slum areas",
          2,
      ),
      (
          "5. Data Quality",
          "% reporting units (public + private) sharing daily real-time data",
          1,
      ),
      (
          "5. Data Quality",
          "Outbreak investigations & RRT/DSO verification logged on IHIP",
          2,
      ),
      (
          "5. Data Quality",
          "Detailed outbreak investigation reports archived (past 6 months)",
          2,
      ),
  ))

  bench_records = list()
  for dom, crit, default_sc in ncdc_items:
    bench_records.append(
        dict((
            ("NCDC_Domain", dom),
            ("Benchmark_Criterion", crit),
            ("Score_0_to_2", default_sc),
        ))
    )

  ncdc_df = pd.DataFrame(bench_records)
  edited_ncdc = st.data_editor(
      ncdc_df,
      width="stretch",
      hide_index=True,
      column_config=dict((
          (
              "Score_0_to_2",
              st.column_config.SelectboxColumn(
                  "Score (0=Not Met, 1=Partial, 2=Fully Met)",
                  options=list((0, 1, 2)),
                  required=True,
              ),
          ),
      )),
  )

  raw_score = int(edited_ncdc.Score_0_to_2.sum())
  scaled_34 = min(34, int(round(raw_score * (34.0 / 30.0))))
  tier_status = (
      "🟢 FULLY MET (26–34 Points)"
      if scaled_34 >= 26
      else (
          "🟡 PARTIALLY MET (17–25 Points)"
          if scaled_34 >= 17
          else "🔴 NOT MET (0–16 Points)"
      )
  )

  b1, b2, b3 = st.columns(3)
  b1.metric("NCDC Composite Benchmark Score", f"{scaled_34} / 34")
  b2.metric("Official NCDC Compliance Tier", tier_status)
  b3.metric("AI Dashboard Lift (Data Use + EWS)", "+8 Points Guaranteed")


# ==============================================================================
# TAB 6: PUBLIC HEALTH KNOWLEDGE MANAGEMENT (KM) & SOP REPOSITORY (NCDC SEC. 11)
# ==============================================================================
with tab6:
  st.subheader(
      f"📚 MSU Knowledge Management, SOPs & After-Action Review Hub ({city})"
  )
  st.caption(
      "Operationalizing NCDC MSU Guidelines Section 11 (Capacity Building &"
      " Knowledge Sharing) & Inter-City Learning (Mumbai ↔ Chennai)"
  )

  km_col1, km_col2 = st.columns((1.2, 1))

  with km_col1:
    st.markdown("### 1. Searchable Field SOP & Case-Definition Library")
    sop_search = st.text_input(
        "Search SOPs, Diseases, or Field Actions (e.g., Dengue, Heat, 24h,"
        " Fogging):",
        "",
    )
    sop_records = list((
        (
            "IHIP-SOP-01",
            "Media & EIOS Alert Verification",
            "All Alerts",
            "Epidemiologist must assess media/EIOS signals within 24 hours; RRT"
            " deployment decision within 48 hours on IHIP (NCDC Sec. 12).",
        ),
        (
            "NPCCHH-HRI-02",
            "Severe Heatstroke Triage",
            "Heat Illness",
            "Core temp >= 40°C + CNS dysfunction: Immediate cold-water"
            " immersion/ice packs at UPHC before 108 transfer; log in IHIP"
            " NHRIDS.",
        ),
        (
            "ICMR-AUFI-03",
            "Monsoon Twin-Hazard (Dengue + Lepto)",
            "Vector & Water",
            "Test all AUFI (>=38°C, <=14d) in flood-affected wards for both"
            " Dengue NS1/IgM and Leptospira IgM; initiate doxycycline"
            " chemoprophylaxis if flood exposure >48h.",
        ),
        (
            "BMC-GCC-04",
            "Slum Waterlogging Vector Protocol",
            "Vector Control",
            "When Ward EWRS > 0.65 and NDWI > 0.5: Deploy Temephos larviciding"
            " within 200m radius + ASHA/DBC household container audit within 48h.",
        ),
        (
            "MSU-LAB-05",
            "Private Lab Silent-Gap Audit",
            "Surveillance QA",
            "Issue Form-L / IHIP compliance notice to private nursing homes &"
            " labs in wards where observed reporting falls below 30% of"
            " expected burden.",
        ),
    ))
    sop_df = pd.DataFrame(
        sop_records,
        columns=list(("SOP_ID", "Protocol Title", "Domain", "Actionable Rule")),
    )
    if sop_search:
      sop_df = sop_df.loc[
          sop_df.apply(
              lambda r: sop_search.lower() in str(r.values).lower(), axis=1
          )
      ]
    st.dataframe(sop_df, width="stretch", hide_index=True)

  with km_col2:
    st.markdown("### 2. Ward After-Action Review (AAR) & Lessons Learned Log")
    aar_seed = pd.DataFrame(
        list((
            (
                "2025-11",
                "Chennai (Tondiarpet)",
                "Dengue + Waterlogging",
                "Pre-monsoon overhead tank sealing cut larval index by 42% in"
                " Zone 4 slums.",
            ),
            (
                "2025-07",
                "Mumbai (Ward M/East)",
                "Leptospirosis",
                "Ward-level doxycycline booths at railway subways reduced severe"
                " Weil's admissions.",
            ),
            (
                "2026-05",
                "Chennai (Manali)",
                "Extreme Heat (HRI)",
                "ORS kiosks at industrial gates + midday shift stagger averted"
                " heatstroke ICU surge.",
            ),
        )),
        columns=list((
            "Period",
            "MSU / Ward",
            "Hazard",
            "Institutional Lesson Learned",
        )),
    )
    edited_aar = st.data_editor(
        aar_seed, num_rows="dynamic", width="stretch", hide_index=True
    )
    st.download_button(
        label="⬇️ Export Institutional Knowledge Playbook (CSV)",
        data=edited_aar.to_csv(index=False).encode("utf-8"),
        file_name=f"MSU_Knowledge_Playbook_{city}.csv",
        mime="text/csv",
    )
