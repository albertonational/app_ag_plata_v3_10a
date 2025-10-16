import streamlit as st
import pandas as pd
import numpy as np

# Carga tus datos aquí. Adapta rutas según tu estructura.
df_view = pd.read_csv("view_signals.csv")       # Señales del día
df_hist = pd.read_csv("historical_signals.csv") # Históricos
import pickle
with open("all_sig_map.pkl", "rb") as f:
    all_sig_map = pickle.load(f)

# 1️⃣ Calcular los bins rsi_bin y bb_bin si no existen
def calc_bins(df):
    if 'rsi_bin' not in df.columns:
        bins_rsi = [0, 30, 40, 50, 60, np.inf]
        df['rsi_bin'] = pd.cut(df['RSI'], bins=bins_rsi, labels=[0,1,2,3,4]).astype(int)
    if 'bb_bin' not in df.columns:
        bins_bb = [0, 0.2, 0.4, 0.6, 0.8, np.inf]
        df['bb_bin'] = pd.cut(df['BB_%b'], bins=bins_bb, labels=[0,1,2,3,4]).astype(int)
    return df

df_view = calc_bins(df_view)
df_hist = calc_bins(df_hist)

# 2️⃣ Definir cohortes históricas para cada señal actual
def get_cohort(signal, df_hist):
    levels = [
        (lambda s, h: (h['ticker'] == s['ticker']) & (h['side'] == s['side']) &
                      (h['rsi_bin'] == s['rsi_bin']) & (h['bb_bin'] == s['bb_bin'])),
        (lambda s, h: (h['side'] == s['side']) &
                      (h['rsi_bin'] == s['rsi_bin']) & (h['bb_bin'] == s['bb_bin'])),
        (lambda s, h: (h['ticker'] == s['ticker']) & (h['side'] == s['side'])),
        (lambda s, h: (h['side'] == s['side'])),
    ]
    for level in levels:
        mask = level(signal, df_hist)
        cohort = df_hist[mask]
        if len(cohort) >= 5:
            return cohort
    return pd.DataFrame()

# 3️⃣ Calcular MFE intradía
def calc_mfe(signal, cohort, all_sig_map):
    mfe_list = []
    for _, row in cohort.iterrows():
        ticker = row['ticker']
        entry_date = row['date']
        entry_price = row['entry_price']
        side = row['side']
        try:
            day_prices = all_sig_map[ticker].loc[all_sig_map[ticker]['date'] == entry_date]
            if day_prices.empty:
                continue
            max_high = day_prices['high'].max()
            min_low = day_prices['low'].min()
            if side == "CALL":
                mfe = (max_high - entry_price) / entry_price * 100
            elif side == "PUT":
                mfe = (entry_price - min_low) / entry_price * 100
            else:
                mfe = np.nan
            mfe_list.append(mfe)
        except Exception:
            continue
    return mfe_list

# 4️⃣ Calcular percentil 10
def percentil_10(mfe_list):
    if len(mfe_list) < 5:
        return None
    return np.percentile(mfe_list, 10)

# 5️⃣ Mostrar resultados en la tabla
def hist_90_display(side, pct10):
    if pct10 is None:
        return "—"
    if side == "CALL":
        return f"🟩 90% ≥ ↑{pct10:.2f}%"
    if side == "PUT":
        return f"🟥 90% ≥ ↓{pct10:.2f}%"
    return "—"

st.title("AG Plata V3.10a Mejorado")

hist_90_col = []
for idx, signal in df_view.iterrows():
    cohort = get_cohort(signal, df_hist)
    mfe_list = calc_mfe(signal, cohort, all_sig_map)
    pct10 = percentil_10(mfe_list)
    hist_90_col.append(hist_90_display(signal['side'], pct10))

df_view['Hist_90%'] = hist_90_col

st.dataframe(df_view)
st.markdown("La columna 'Hist_90%' muestra el rendimiento intradía que el 90% de los casos históricos similares superaron, según contexto técnico.")