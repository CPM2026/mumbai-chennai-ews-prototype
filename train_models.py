import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm
import statsmodels.formula.api as smf
import torch
import torch.nn as nn
import xgboost as xgb
from interpret.glassbox import ExplainableBoostingRegressor

df = pd.read_csv("data/surveillance_master.csv")
df["est_true_dengue"] = (df["obs_dengue"] * (2.8 + 0.8 * df["SVI"])).round()
df["est_true_lepto"] = (df["obs_lepto"] * (2.5 + 1.0 * df["SVI"])).round()
df["total_all_hazard"] = (
    df["est_true_dengue"]
    + df["est_true_lepto"]
    + df["ncd_heat_108"]
    + df["mch_inj_108"]
)

# येथे दुरुस्ती केली आहे: list(("ward_id", "date"))
df = df.sort_values(by=list(("ward_id", "date")))
for lag in (2, 4, 8):
  df[f"rain_lag{lag}"] = df.groupby("ward_id")["rain_mm"].shift(lag).fillna(0)
  df[f"temp_lag{lag}"] = (
      df.groupby("ward_id")["temp_c"].shift(lag).fillna(df["temp_c"])
  )

features = list((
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
))

mum_train = df[(df["city"] == "Mumbai") & (df["date"] < "2025-01-01")].copy()
mum_test = df[(df["city"] == "Mumbai") & (df["date"] >= "2025-01-01")].copy()
chn_val = df[(df["city"] == "Chennai") & (df["date"] >= "2025-01-01")].copy()

X_tr, y_tr = mum_train[features], mum_train["total_all_hazard"]
X_te, y_te = mum_test[features], mum_test["total_all_hazard"]
X_ch, y_ch = chn_val[features], chn_val["total_all_hazard"]

benchmark_rows = list()


def log_metrics(name, family, p_mum, p_chn):
  p_mum = np.maximum(0, p_mum)
  p_chn = np.maximum(0, p_chn)
  benchmark_rows.append({
      "Model": name,
      "Model Family": family,
      "Mumbai Test R2": round(r2_score(y_te, p_mum), 3),
      "Mumbai MAE": round(mean_absolute_error(y_te, p_mum), 2),
      "Chennai Val R2": round(r2_score(y_ch, p_chn), 3),
      "Chennai MAE": round(mean_absolute_error(y_ch, p_chn), 2),
  })
  return p_mum, p_chn


# 1. Statistical Baseline: GLM / Climate-Lag Negative Binomial Model
glm_formula = (
    "total_all_hazard ~ pop + SVI + rain_mm + rain_lag2 + rain_lag4 + temp_c +"
    " temp_lag2 + I(rain_lag2**2)"
)
glm_fit = smf.glm(
    formula=glm_formula, data=mum_train, family=sm.families.NegativeBinomial()
).fit()
p_glm_m, p_glm_c = log_metrics(
    "1. Statistical GLM (Climate-Lag)",
    "Statistical Baseline",
    glm_fit.predict(mum_test),
    glm_fit.predict(chn_val),
)

# 2A. Tabular ML: XGBoost
xgb_model = xgb.XGBRegressor(
    n_estimators=150, learning_rate=0.05, max_depth=5, random_state=42
)
xgb_model.fit(X_tr, y_tr)
p_xgb_m, p_xgb_c = log_metrics(
    "2A. XGBoost Regressor",
    "Tabular Gradient Boosting",
    xgb_model.predict(X_te),
    xgb_model.predict(X_ch),
)

# 2B. Tabular ML: LightGBM
lgb_model = lgb.LGBMRegressor(
    n_estimators=150, learning_rate=0.05, random_state=42, verbose=-1
)
lgb_model.fit(X_tr, y_tr)
p_lgb_m, p_lgb_c = log_metrics(
    "2B. LightGBM Regressor",
    "Tabular Gradient Boosting",
    lgb_model.predict(X_te),
    lgb_model.predict(X_ch),
)

# 3. Deep Learning Sequence Model: PyTorch LSTM
scaler_X = StandardScaler()
scaler_y = StandardScaler()
X_tr_s = torch.tensor(
    scaler_X.fit_transform(X_tr), dtype=torch.float32
).unsqueeze(1)
y_tr_s = torch.tensor(
    scaler_y.fit_transform(y_tr.values.reshape(-1, 1)), dtype=torch.float32
)
X_te_s = torch.tensor(scaler_X.transform(X_te), dtype=torch.float32).unsqueeze(
    1
)
X_ch_s = torch.tensor(scaler_X.transform(X_ch), dtype=torch.float32).unsqueeze(
    1
)


class EpiLSTM(nn.Module):

  def __init__(self, in_dim):
    super().__init__()
    self.lstm = nn.LSTM(in_dim, 32, batch_first=True)
    self.fc = nn.Linear(32, 1)

  def forward(self, x):
    out, _ = self.lstm(x)
    return self.fc(out[:, -1, :])


torch.manual_seed(42)
lstm_net = EpiLSTM(len(features))
opt = torch.optim.Adam(lstm_net.parameters(), lr=0.01)
loss_fn = nn.MSELoss()
for epoch in range(25):
  opt.zero_grad()
  loss = loss_fn(lstm_net(X_tr_s), y_tr_s)
  loss.backward()
  opt.step()

with torch.no_grad():
  p_lstm_m = scaler_y.inverse_transform(lstm_net(X_te_s).numpy()).flatten()
  p_lstm_c = scaler_y.inverse_transform(lstm_net(X_ch_s).numpy()).flatten()
p_lstm_m, p_lstm_c = log_metrics(
    "3. Deep Learning LSTM", "Deep Sequence Model", p_lstm_m, p_lstm_c
)

# 4. Glass-Box Benchmark: Explainable Boosting Machine (EBM)
ebm_model = ExplainableBoostingRegressor(
    random_state=42, max_bins=64, interactions=3
)
ebm_model.fit(X_tr, y_tr)
p_ebm_m, p_ebm_c = log_metrics(
    "4. Explainable Boosting (EBM)",
    "Glass-Box Interpretable",
    ebm_model.predict(X_te),
    ebm_model.predict(X_ch),
)

bench_df = pd.DataFrame(benchmark_rows)
bench_df.to_csv("data/model_benchmark.csv", index=False)
print("\n=== 4-FAMILY MODEL BENCHMARK RESULTS ===")
print(bench_df.to_string(index=False))

# Save LightGBM + EBM Ensemble predictions for Dashboard
mum_test["pred_cases"] = np.round(0.5 * p_lgb_m + 0.5 * p_ebm_m)
chn_val["pred_cases"] = np.round(0.5 * p_lgb_c + 0.5 * p_ebm_c)
eval_df = pd.concat(list((mum_test, chn_val)))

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
    "\nSaved both data/model_benchmark.csv and data/predictions_dashboard.csv!"
)
