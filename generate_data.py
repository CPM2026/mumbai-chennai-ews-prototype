import numpy as np
import pandas as pd

np.random.seed(42)
weeks = pd.date_range("2018-01-01", "2026-12-31", freq="W")
mumbai_wards = [f"MUM_W{i:02d}_{w}" for i, w in enumerate(["A","B","C","D","E","FN","FS","GN","GS","HE","HW","KE","KW","L","ME","MW","N","PN","PS","RC","RN","RS","S","T"], 1)]
chennai_zones = [f"CHN_Z{i:02d}" for i in range(1, 16)]

records = []
for city, units in [("Mumbai", mumbai_wards), ("Chennai", chennai_zones)]:
    for u in units:
        pop = np.random.randint(150000, 650000)
        slum_pct = np.random.uniform(0.10, 0.75)
        ndwi_flood = np.random.uniform(0.1, 0.9)
        lst_heat = np.random.uniform(31.0, 41.5)
        svi = round(0.4*slum_pct + 0.35*ndwi_flood + 0.25*((lst_heat-31)/10.5), 3)
        
        for idx, dt in enumerate(weeks):
            wk = dt.isocalendar().week
            # Mumbai peak: June-Sept (wk 23-39), Chennai peak: Oct-Dec (wk 40-51)
            monsoon = np.sin(2 * np.pi * (wk - (20 if city=="Mumbai" else 36)) / 52)
            rain_mm = max(0, np.random.gamma(2, 35) * max(0, monsoon + 0.3))
            temp_c = lst_heat + 3 * np.cos(2 * np.pi * (wk - 20) / 52) + np.random.normal(0, 1)
            
            # True underlying incidence driven by lagged rain & heat + SVI
            true_dengue = np.random.poisson(max(2, (pop/100000) * (4 + 0.08*rain_mm + 12*svi)))
            true_lepto = np.random.poisson(max(1, (pop/100000) * (1.5 + 0.06*rain_mm*ndwi_flood + 6*svi)))
            true_ncd_heat = np.random.poisson(max(3, (pop/100000) * (5 + 0.6*max(0, temp_c-35) + 4*svi)))
            true_mch_inj = np.random.poisson(max(2, (pop/100000) * (3 + 0.03*rain_mm + 0.3*max(0, temp_c-35))))
            
            # Observed public reporting (~30% capture rate, 70% private underreporting)
            rep_rate = np.random.uniform(0.25, 0.38)
            obs_dengue = int(true_dengue * rep_rate)
            obs_lepto = int(true_lepto * rep_rate)
            
            records.append([city, u, dt, wk, pop, slum_pct, ndwi_flood, lst_heat, svi,
                            round(rain_mm,1), round(temp_c,1), obs_dengue, obs_lepto,
                            true_dengue, true_lepto, true_ncd_heat, true_mch_inj])

cols = ["city","ward_id","date","week","pop","slum_pct","ndwi_flood","lst_heat","SVI",
        "rain_mm","temp_c","obs_dengue","obs_lepto","true_dengue","true_lepto","ncd_heat_108","mch_inj_108"]
df = pd.DataFrame(records, columns=cols)
df.to_csv("data/surveillance_master.csv", index=False)
print("Synthetic Dataset Ready! Shape:", df.shape)