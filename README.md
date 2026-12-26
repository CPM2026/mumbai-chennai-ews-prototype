# Equity-Weighted All-Hazard Early Warning System (Mumbai & Chennai MSUs)
**AcSIR PhD Research Prototype | ICMR-National Institute of Epidemiology (ICMR-NIE), Chennai**

## Overview
This repository provides a plug-and-play prototype for an **Equity-Weighted Hybrid (Indicator + Event-Based) Early Warning System** operationalizing Metropolitan Surveillance Units (MSUs) in **Mumbai (24 Wards)** and **Chennai (15 Zones)**.

## Modules
1. `generate_data.py`: Generates realistic synthetic surveillance, climate, and 108 EMRI datasets (2018–2026) ready to be swapped with real municipal data.
2. `train_models.py`: Runs underreporting adjustment, LightGBM + TreeSHAP explainable forecasting (`Mumbai R² = 0.927`, `Chennai Validation R² = 0.804`), Equity-Weighted Risk Scoring (`EWRS`), and IHME GBD DALY Budget Impact Analysis.
3. `app.py`: Interactive Streamlit MSU Action-Map Dashboard with Floating Ward Action Cards and live RSS media surveillance.
