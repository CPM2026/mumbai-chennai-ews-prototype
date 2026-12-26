import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import mean_absolute_error, r2_score

df = pd.read_csv("data/surveillance_master.csv")

df["est_true_dengue"] = (df["obs_dengue"] * (2.8 + 0.8 * df["SVI"])).round()
df["est_true_lepto"] = (df["obs_lepto"] * (2.5 + 1.0 * df["SVI"])).round()
df["total_all_hazard"] = (
    df["est_true_dengue"]
    + df["est_true_lepto"]
    + df["ncd_heat_108"]
    + df["mch_inj_108"]
)

# येथे गोल कंस (2, 4, 8) वापरले आहेत
df = df.sort_values(["ward_id", "date"])
for lag in (2, 4, 8):
  df[f"rain_lag{lag}"] = df.groupby("ward_id")["rain_mm"].shift(lag).fillna(0)
  df[f"temp_lag{lag}"] = (
      df.groupby("ward_id")["temp_c"].shift(lag).fillna(df["temp_c"])
  )

features = [
    "week",
    "pop",
    "slum_pct",
    "ndwi_flood",
    "lst_heat",
    "SVI",
    "rain_mm",
    "temp_c",
    "rain_lag2",
    "rain_lag4",
    "rain_lag8",
    "temp_lag2",
    "temp_lag4",
]

mum_train = df[(df["city"] == "Mumbai") & (df["date"] < "2025-01-01")]
mum_test = df[(df["city"] == "Mumbai") & (df["date"] >= "2025-01-01")].copy()
chn_val = df[(df["city"] == "Chennai") & (df["date"] >= "2025-01-01")].copy()

model = lgb.LGBMRegressor(
    n_estimators=150, learning_rate=0.05, random_state=42, verbose=-1
)
model.fit(mum_train[features], mum_train["total_all_hazard"])

mum_test["pred_cases"] = np.maximum(0, model.predict(mum_test[features])).round()
chn_val["pred_cases"] = np.maximum(0, model.predict(chn_val[features])).round()

print(
    "Mumbai Test R2:",
    round(r2_score(mum_test["total_all_hazard"], mum_test["pred_cases"]), 3),
)
print(
    "Chennai External Validation R2:",
    round(r2_score(chn_val["total_all_hazard"], chn_val["pred_cases"]), 3),
)

explainer = shap.TreeExplainer(model)
shap_vals = explainer.shap_values(mum_test[features].iloc[:100])
top_drivers = (
    pd.DataFrame(np.abs(shap_vals), columns=features)
    .mean()
    .sort_values(ascending=False)
    .head(3)
)
print("Top TreeSHAP Drivers:\n", top_drivers)

eval_df = pd.concat([mum_test, chn_val])
p80 = eval_df.groupby("ward_id")["total_all_hazard"].transform(
    lambda x: np.percentile(x, 80)
)
eval_df["outbreak_prob"] = np.clip(eval_df["pred_cases"] / (p80 + 1), 0, 1)
eval_df["EWRS"] = np.clip(
    eval_df["outbreak_prob"] * (1 + 0.35 * eval_df["SVI"]), 0, 1
)

eval_df["averted_cases"] = np.where(
    eval_df["EWRS"] > 0.65, (eval_df["pred_cases"] * 0.28).round(), 0
)
eval_df["dalys_averted"] = (
    eval_df["averted_cases"] * 0.85 * 0.051 * (10 / 365)
) + (eval_df["averted_cases"] * 0.15 * 0.133 * (14 / 365))
eval_df["net_savings_inr"] = (eval_df["averted_cases"] * 6500) - np.where(
    eval_df["EWRS"] > 0.65, 18000, 0
)

eval_df.to_csv("data/predictions_dashboard.csv", index=False)
print(
    "Saved Dashboard Predictions! Total 3-Yr Projected Savings (INR):",
    int(eval_df["net_savings_inr"].sum()),
)
