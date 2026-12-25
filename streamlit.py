import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from data_gen import generate_customer_data
from model import DynamicPricingModel

st.set_page_config(
    page_title="Dinamik Fiyatlandırma & Churn Terminali",
    layout="wide",
)

PARAM_INFO = {
    "cost": ("Birim Maliyet (C)", "Hizmetin birim değişken maliyeti.", "↑ Marj daralır, P* yukarı kayar.", "↓ Marj genişler, net kâr artar."),
    "elast": ("Esneklik Çarpanı (k)", "Fiyat değişimine tepki şiddeti.", "↑ Churn hızlanır, P* genelde düşer.", "↓ Marka gücü artar, P* yükselebilir."),
    "churn": ("Maks. Churn Eşiği (θ)", "Kabul edilebilir üst kayıp sınırı.", "↑ Daha agresif fiyatlara izin verir.", "↓ Kısıt sıkılaşır, kâr tavanı düşer."),
    "pmin": ("Minimum Fiyat", "Ticari/yasal alt fiyat sınırı.", "↑ Düşük fiyatlı denemeler elenir.", "↓ Kısıtlı senaryolarda çıkış açar."),
    "pmax": ("Maksimum Fiyat", "Piyasa tavanı / üst sınır.", "↑ Yüksek marj taranır; θ aşılırsa elenir.", "↓ P* tavana sıkışabilir."),
}


@st.cache_data
def load_data():
    return generate_customer_data(n_samples=2500, seed=42)


df = load_data()
model = DynamicPricingModel(df)

st.title("Dinamik Fiyatlandırma & Churn Optimizasyon Terminali")
st.caption("Lojistik churn tahmini + kısıtlı beklenen kâr maksimizasyonu ($E[\\Pi(P)] = (1 - P(\\text{Churn}\\mid P,k))(P - C)$)")

with st.sidebar:
    st.header("Model Parametreleri")
    cost = st.slider("Birim Maliyet (C, TL)", 20.0, 160.0, 75.0, 1.0, help=f"{PARAM_INFO['cost'][1]} {PARAM_INFO['cost'][2]} {PARAM_INFO['cost'][3]}")
    elast = st.slider("Esneklik Çarpanı (k)", 0.60, 1.60, 1.00, 0.02, help=f"{PARAM_INFO['elast'][1]} {PARAM_INFO['elast'][2]} {PARAM_INFO['elast'][3]}")
    max_churn = st.slider("Maks. Churn Eşiği (θ, %)", 15, 85, 45, 1, help=f"{PARAM_INFO['churn'][1]} {PARAM_INFO['churn'][2]} {PARAM_INFO['churn'][3]}") / 100.0
    p_min = st.slider("Minimum Fiyat (TL)", 50.0, 150.0, 90.0, 1.0, help=f"{PARAM_INFO['pmin'][1]} {PARAM_INFO['pmin'][2]} {PARAM_INFO['pmin'][3]}")
    p_max = st.slider("Maksimum Fiyat (TL)", 170.0, 350.0, 260.0, 1.0, help=f"{PARAM_INFO['pmax'][1]} {PARAM_INFO['pmax'][2]} {PARAM_INFO['pmax'][3]}")

    with st.expander("Parametre Rehberi (↑ / ↓)"):
        for _, (title, desc, up, down) in PARAM_INFO.items():
            st.markdown(f"**{title}:** {desc}  \n{up} | {down}")

res = model.optimize_price(cost, p_min, p_max, max_churn, elast)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Optimal Fiyat (P*)", f"{res['p_star']:.1f} TL", help="Kısıtlar altında beklenen kârı maksimize eden fiyat.")
c2.metric("Beklenen Net Kâr", f"{res['opt_profit']:.2f} TL", help="E[Π(P*)] müşteri başı beklenen net kâr.")
c3.metric("Beklenen Churn", f"%{res['opt_churn'] * 100:.1f}", help="P* noktasında tahmini ayrılma olasılığı.")
c4.metric("Baseline'a Göre Artış", f"{res['profit_gain_pct']:+.1f}%", help=f"Sabit ortalama fiyat ({res['base_price']:.1f} TL) kârı: {res['base_profit']:.2f} TL.")

if not res["feasible"]:
    st.warning("Seçili fiyat bandında churn kısıtı sağlanamadı; en düşük churn veren fiyat seçildi.")

tab1, tab2, tab3 = st.tabs(["Kâr & Churn Eğrisi", "Pareto Sınırı", "Duyarlılık Isı Haritası"])
plt.style.use("dark_background")

with tab1:
    st.info("Bu grafik ne anlatır: Fiyat arttıkça kârın zirve yaptığı P* noktasını ve θ eşiğiyle kısıt kontrolünü gösterir.")
    fig, ax1 = plt.subplots(figsize=(9, 4.2))
    grid = res["grid"]
    l1 = ax1.plot(grid, res["profits"], color="#38BDF8", lw=2.4, label="Beklenen Kâr (TL)")
    ax1.axvline(res["p_star"], color="#22C55E", ls="--", lw=1.8, label=f"P* = {res['p_star']:.1f} TL")
    ax1.scatter([res["p_star"]], [res["opt_profit"]], color="#22C55E", s=70, zorder=5)
    ax1.set_xlabel("Fiyat (TL)")
    ax1.set_ylabel("Beklenen Net Kâr (TL)", color="#38BDF8")
    ax1.grid(alpha=0.2)

    ax2 = ax1.twinx()
    l2 = ax2.plot(grid, res["churns"] * 100, color="#FB7185", lw=2.0, label="Churn Olasılığı (%)")
    ax2.axhline(max_churn * 100, color="#F59E0B", ls=":", lw=1.5, label=f"Maks. Churn (%{max_churn*100:.0f})")
    ax2.set_ylabel("Churn Olasılığı (%)", color="#FB7185")
    ax1.legend(l1 + l2, [l.get_label() for l in l1 + l2], loc="upper left", frameon=False)
    st.pyplot(fig, use_container_width=True)

with tab2:
    st.info("Bu grafik ne anlatır: Müşteri elde tutma oranı ile beklenen kâr arasındaki ödünleşimi gösterir.")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    retention = (1.0 - res["churns"]) * 100
    sc = ax.scatter(retention, res["profits"], c=res["grid"], cmap="viridis", s=18)
    ax.scatter([(1.0 - res["opt_churn"]) * 100], [res["opt_profit"]], color="#22C55E", s=110, edgecolors="white", zorder=5, label="Seçili P*")
    ax.set_xlabel("Müşteri Elde Tutma Oranı (%)")
    ax.set_ylabel("Beklenen Net Kâr (TL)")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False)
    fig.colorbar(sc, ax=ax, label="Fiyat (TL)")
    st.pyplot(fig, use_container_width=True)

with tab3:
    st.info("Bu grafik ne anlatır: Birim maliyet (C) ve esneklik (k) aynı anda değiştiğinde P*'nin hangi rejimlere kaydığını gösterir.")
    costs = np.linspace(30, 140, 8)
    elasts = np.linspace(0.7, 1.4, 7)
    mat = model.sensitivity_matrix(costs, elasts, p_min, p_max, max_churn)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    im = ax.imshow(mat, aspect="auto", origin="lower", cmap="magma")
    ax.set_xticks(range(len(costs)))
    ax.set_xticklabels([f"{c:.0f}" for c in costs])
    ax.set_yticks(range(len(elasts)))
    ax.set_yticklabels([f"{e:.2f}x" for e in elasts])
    ax.set_xlabel("Birim Maliyet C (TL)")
    ax.set_ylabel("Esneklik Çarpanı (k)")
    for i in range(len(elasts)):
        for j in range(len(costs)):
            ax.text(j, i, f"{mat[i, j]:.0f}", ha="center", va="center", color="white", fontsize=8)
    fig.colorbar(im, ax=ax, label="Optimal Fiyat P* (TL)")
    st.pyplot(fig, use_container_width=True)