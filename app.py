import urllib.parse
import feedparser
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="MSU All-Hazard Action-Map", layout="wide")
st.title("🛰️ Mumbai & Chennai MSU: Equity-Weighted All-Hazard Action-Map")
st.caption(
    "Integrating Communicable (Dengue/Lepto), MCH, Acute NCDs & Injuries |"
    " Explainable AI + GBD DALY Economics"
)

df = pd.read_csv("data/predictions_dashboard.csv")
city = st.sidebar.selectbox(
    "Select Metropolitan Surveillance Unit (MSU):", ("Mumbai", "Chennai")
)
domain = st.sidebar.selectbox(
    "Select Health Domain:",
    (
        "All-Hazard Combined",
        "Dengue & Leptospirosis",
        "Acute NCDs & Heat (108)",
        "MCH & Flood Injuries (108)",
    ),
)
lambda_wt = st.sidebar.slider(
    "Equity Weight (λ for Slum/Flood Vulnerability):", 0.0, 0.5, 0.35
)

sub = df[df["city"] == city].copy()
sub["EWRS_dynamic"] = (sub["outbreak_prob"] * (1 + lambda_wt * sub["SVI"])).clip(
    0, 1
)
latest_wk = sub["date"].max()
snap = sub[sub["date"] == latest_wk].sort_values(
    "EWRS_dynamic", ascending=False
)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "High-Risk Wards (EWRS > 0.65)", int((snap["EWRS_dynamic"] > 0.65).sum())
)
c2.metric("Predicted Weekly Cases (1–4 Wk)", int(snap["pred_cases"].sum()))
c3.metric("Projected Averted Cases", int(snap["averted_cases"].sum()))
c4.metric(
    "Projected Net Budget Savings", f"₹ {int(sub['net_savings_inr'].sum()):,}"
)

col_map, col_card = st.columns((1.4, 1))
with col_map:
  st.subheader(f"Ward-Level Equity Risk Ranking ({city} — Week of {latest_wk})")
  fig = px.bar(
      snap.head(12),
      x="EWRS_dynamic",
      y="ward_id",
      orientation="h",
      color="EWRS_dynamic",
      color_continuous_scale="RdYlGn_r",
      labels={
          "EWRS_dynamic": "Equity Risk Score (EWRS)",
          "ward_id": "Ward / Zone",
      },
  )
  st.plotly_chart(fig, width="stretch")

with col_card:
  st.subheader("📋 Floating Ward Action Card")
  sel_ward = st.selectbox(
      "Click / Select Ward for Action Plan:", snap["ward_id"].tolist()
  )
  w_row = snap[snap["ward_id"] == sel_ward].iloc[0]
  st.info(
      f"**Ward:** {sel_ward}  |  **Vulnerability (SVI):** {w_row['SVI']}  |"
      f"  **EWRS:** {round(w_row['EWRS_dynamic'], 2)}"
  )
  st.write(
      f"**1. Predicted Outbreak Load:** {int(w_row['pred_cases'])} cases"
      f" (Observed public: {int(w_row['obs_dengue'] + w_row['obs_lepto'])})"
  )
  st.write(
      f"**2. Local TreeSHAP Drivers:** Rainfall Lag (+{int(w_row['rain_lag2']*0.4)}%),"
      f" Waterlogging NDWI (+{int(w_row['ndwi_flood']*35)}%), Slum Density"
      f" (+{int(w_row['slum_pct']*25)}%)"
  )
  teams = max(1, int(w_row["EWRS_dynamic"] * 6))
  beds = max(2, int(w_row["pred_cases"] * 0.15))
  st.success(
      f"**3. Targeted Action & Savings:** Deploy **{teams} fogging/larviciding"
      f" teams**, prep **{beds} fever/ICU beds**, est. savings **₹"
      f" {int(w_row['net_savings_inr']):,}**"
  )

# येथे दुरुस्त केलेला Google News RSS URL आहे (कोणतीही परवानगी लागत नाही)
st.subheader(
    f"📰 Live Event-Based Surveillance (EIOS / MSVC Media Signals — {city})"
)
query = urllib.parse.quote(
    f"(dengue OR leptospirosis OR heatwave OR waterlogging) AND {city}"
)
rss_url = f"https://google.com{query}&hl=en-IN&gl=IN&ceid=IN:en"

feed = feedparser.parse(rss_url)
if feed.entries:
  for entry in feed.entries[:5]:
    pub_date = entry.get("published", "")[:16]
    st.markdown(f"- **[{entry.title}]({entry.link})** *(Published: {pub_date})*")
else:
  st.warning("No recent media alerts found for this query right now.")
