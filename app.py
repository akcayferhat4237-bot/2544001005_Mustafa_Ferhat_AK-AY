import customtkinter as ctk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from data_gen import generate_customer_data
from model import DynamicPricingModel

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

PARAM_INFO = {
    "cost": (
        "Birim Maliyet (C)",
        "Müşteriye hizmet sunmanın birim başı değişken maliyeti.",
        "Marj daralır (P - C düşer), optimal fiyat P* yukarı kayar ve net kâr baskılanır.",
        "Marj genişler, daha rekabetçi fiyatlarla bile beklenen net kâr artar."
    ),
    "elast": (
        "Fiyat Esnekliği Çarpanı",
        "Müşterilerin fiyat değişimine verdiği tepkinin şiddetini ölçekler.",
        "Müşteriler fiyata daha duyarlı hale gelir; yüksek fiyatlarda churn hızlanır ve P* genelde düşer.",
        "Müşteriler fiyata daha az tepki verir; marka gücü artar ve P* daha yüksek seviyelere çıkabilir."
    ),
    "churn": (
        "Maksimum Churn Eşiği (θ)",
        "Kabul edilebilir üst müşteri kaybı sınırı (optimizasyon kısıtı).",
        "Optimizasyon alanı genişler; daha yüksek kâr için daha agresif fiyatlara izin verilir.",
        "Kısıt sıkılaşır; müşteri kaybını tutmak için fiyat baskılanır ve kâr tavanı düşebilir."
    ),
    "pmin": (
        "Minimum Fiyat (P_min)",
        "Ticari veya yasal alt fiyat sınırı.",
        "Alt kuyruk daralır; çok düşük fiyatlı promosyon senaryoları dışlanır.",
        "Daha düşük fiyat denemelerine izin verir; kısıtlı churn senaryolarında çıkış kapısı açar."
    ),
    "pmax": (
        "Maksimum Fiyat (P_max)",
        "Piyasa tavanı / üst fiyat sınırı.",
        "Daha yüksek marjlı senaryolar taranır; ancak churn kısıtı aşılırsa otomatik elenir.",
        "Üst fiyat denemeleri kısıtlanır; P* tavan noktaya sıkışabilir."
    ),
    "pstar": (
        "Optimal Fiyat (P*)",
        "Verilen fiyat bandı ve churn kısıtı altında beklenen net kârı maksimize eden fiyat.",
        "Maliyet/esneklik dengesi yukarı kaydığında artar; ancak yüksek churn sınırını geçemez.",
        "Düşük esneklik veya sıkı churn kısıtında elde tutmayı korumak için geri çekilir."
    ),
    "profit": (
        "Beklenen Net Kâr",
        "E[Π(P*)] = (1 - P(Churn|P*)) × (P* - C) formülüyle hesaplanan müşteri başı beklenen kâr.",
        "Düşük maliyet, yüksek elde tutma veya geniş esnek fiyat bandında yükselir.",
        "Maliyet sıçraması veya sert churn kısıtı altında geriler."
    ),
    "churn_kpi": (
        "Beklenen Churn Oranı",
        "Optimal fiyat P* uygulandığında ortalama müşterinin ayrılma olasılığı.",
        "Fiyat baskısı veya esneklik artışı ile yükselir; θ üstüne çıkarsa uyarı verir.",
        "Fiyat indirimi, yüksek bağlılık veya daha sıkı θ kısıtı ile düşer."
    ),
    "gain": (
        "Baseline'a Göre Artış",
        "Mevcut ortalama fiyat (P_base) senaryosuna kıyasla beklenen kârın yüzde değişimi.",
        "Dinamik optimizasyonun sabit fiyata göre sağladığı ek katma değeri gösterir.",
        "Negatifse mevcut fiyat bandında kısıtların kârı sınırladığına işaret eder."
    ),
}


class InfoModal(ctk.CTkToplevel):
    def __init__(self, parent, key: str):
        super().__init__(parent)
        title, desc, up, down = PARAM_INFO[key]
        self.title(f"Bilgi — {title}")
        self.geometry("430x270")
        self.resizable(False, False)
        self.attributes("-topmost", True)

        pad = {"padx": 18, "anchor": "w"}
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=17, weight="bold")).pack(pady=(16, 6), **pad)
        ctk.CTkLabel(self, text=desc, wraplength=390, justify="left", text_color="#E5E7EB").pack(pady=(0, 12), **pad)

        ctk.CTkLabel(self, text="↑ Artırınca:", font=ctk.CTkFont(weight="bold"), text_color="#F59E0B").pack(**pad)
        ctk.CTkLabel(self, text=up, wraplength=390, justify="left", text_color="#D1D5DB").pack(pady=(0, 10), **pad)

        ctk.CTkLabel(self, text="↓ Azaltınca:", font=ctk.CTkFont(weight="bold"), text_color="#38BDF8").pack(**pad)
        ctk.CTkLabel(self, text=down, wraplength=390, justify="left", text_color="#D1D5DB").pack(pady=(0, 14), **pad)

        ctk.CTkButton(self, text="Kapat", width=100, command=self.destroy).pack(pady=(0, 14))


class PricingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Dinamik Fiyatlandırma & Churn Optimizasyon Terminali")
        self.geometry("1260x780")
        self.minsize(1080, 680)

        self.df = generate_customer_data(n_samples=2500, seed=42)
        self.model = DynamicPricingModel(self.df)
        self._active_modal = None

        self._build_layout()
        self.update_simulation()

    def _open_info(self, key: str):
        if self._active_modal is not None and self._active_modal.winfo_exists():
            self._active_modal.destroy()
        self._active_modal = InfoModal(self, key)
        _, desc, up, down = PARAM_INFO[key]
        self.lbl_info_box.configure(text=f"{desc}\n• ↑: {up}\n• ↓: {down}")

    def _add_slider_row(self, parent, key: str, label_text: str, from_: float, to: float, steps: int, init_val: float):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, anchor="w")
        lbl = ctk.CTkLabel(row, text=label_text)
        lbl.pack(side="left")
        btn = ctk.CTkButton(row, text="?", width=22, height=22, corner_radius=11,
                            fg_color="#374151", hover_color="#4B5563",
                            command=lambda k=key: self._open_info(k))
        btn.pack(side="right")

        slider = ctk.CTkSlider(parent, from_=from_, to=to, number_of_steps=steps, command=self._on_slider_move)
        slider.set(init_val)
        slider.pack(fill="x", padx=16, pady=(2, 12))
        return lbl, slider

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SOL KONTROL PANELİ ---
        sidebar = ctk.CTkFrame(self, width=310, corner_radius=12)
        sidebar.grid(row=0, column=0, padx=14, pady=14, sticky="ns")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(sidebar, text="Model Parametreleri", font=ctk.CTkFont(size=19, weight="bold")).pack(
            pady=(18, 12), padx=16, anchor="w"
        )

        self.lbl_cost, self.sl_cost = self._add_slider_row(sidebar, "cost", "Birim Maliyet (C): 75 TL", 20, 160, 140, 75)
        self.lbl_elast, self.sl_elast = self._add_slider_row(sidebar, "elast", "Esneklik Çarpanı: 1.00x", 0.6, 1.6, 50, 1.0)
        self.lbl_churn, self.sl_churn = self._add_slider_row(sidebar, "churn", "Maks. Churn Eşiği: %45", 15, 85, 70, 45)
        self.lbl_pmin, self.sl_pmin = self._add_slider_row(sidebar, "pmin", "Minimum Fiyat: 90 TL", 50, 150, 100, 90)
        self.lbl_pmax, self.sl_pmax = self._add_slider_row(sidebar, "pmax", "Maksimum Fiyat: 260 TL", 170, 350, 180, 260)

        self.btn_opt = ctk.CTkButton(
            sidebar, text="Optimize Et & Yenile", height=38,
            font=ctk.CTkFont(size=14, weight="bold"), command=self.update_simulation
        )
        self.btn_opt.pack(fill="x", padx=16, pady=(4, 8))

        self.lbl_status = ctk.CTkLabel(sidebar, text="", wraplength=270, justify="left",
                                       text_color="#9CA3AF", font=ctk.CTkFont(size=11))
        self.lbl_status.pack(padx=16, pady=(0, 8), anchor="w")

        info_box = ctk.CTkFrame(sidebar, corner_radius=8, fg_color="#18181B")
        info_box.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        ctk.CTkLabel(info_box, text="Parametre Rehberi (?)", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color="#38BDF8").pack(anchor="w", padx=10, pady=(8, 2))
        self.lbl_info_box = ctk.CTkLabel(
            info_box,
            text="Herhangi bir '?' butonuna basarak ne işe yaradığını ve ↑/↓ etkisini gör.",
            wraplength=255, justify="left", font=ctk.CTkFont(size=11), text_color="#D1D5DB"
        )
        self.lbl_info_box.pack(anchor="nw", padx=10, pady=(0, 8))

        # --- SAĞ ANA ALAN ---
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=0, column=1, padx=(0, 14), pady=14, sticky="nsew")
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        kpi_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        kpi_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for i in range(4):
            kpi_frame.grid_columnconfigure(i, weight=1)

        self.card_pstar = self._create_kpi_card(kpi_frame, 0, "Optimal Fiyat (P*)", "pstar")
        self.card_profit = self._create_kpi_card(kpi_frame, 1, "Beklenen Net Kâr", "profit")
        self.card_churn = self._create_kpi_card(kpi_frame, 2, "Beklenen Churn", "churn_kpi")
        self.card_gain = self._create_kpi_card(kpi_frame, 3, "Baseline'a Göre Artış", "gain")

        self.tabview = ctk.CTkTabview(main_frame, corner_radius=12)
        self.tabview.grid(row=1, column=0, sticky="nsew")

        self.tab_curve = self.tabview.add("Kâr & Churn Eğrisi")
        self.tab_pareto = self.tabview.add("Pareto Sınırı")
        self.tab_heat = self.tabview.add("Duyarlılık Isı Haritası")

        self.canvas_curve = self._create_fig_canvas(self.tab_curve)
        self.canvas_pareto = self._create_fig_canvas(self.tab_pareto)
        self.canvas_heat = self._create_fig_canvas(self.tab_heat)

    def _create_kpi_card(self, parent, col, title, key):
        card = ctk.CTkFrame(parent, corner_radius=10, height=90)
        card.grid(row=0, column=col, padx=5, sticky="ew")
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 0))
        ctk.CTkLabel(top, text=title, text_color="#9CA3AF", font=ctk.CTkFont(size=12)).pack(side="left")
        ctk.CTkButton(top, text="?", width=20, height=20, corner_radius=10,
                      fg_color="#374151", hover_color="#4B5563",
                      command=lambda k=key: self._open_info(k)).pack(side="right")

        lbl_v = ctk.CTkLabel(card, text="-", font=ctk.CTkFont(size=22, weight="bold"))
        lbl_v.pack(pady=(4, 12), padx=12, anchor="w")
        return lbl_v

    def _create_fig_canvas(self, tab):
        plt.style.use("dark_background")
        fig, _ = plt.subplots(figsize=(7.5, 4.5), dpi=100)
        fig.patch.set_facecolor("#212121")
        canvas = FigureCanvasTkAgg(fig, master=tab)
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)
        return (fig, canvas)

    def _on_slider_move(self, _=None):
        self.lbl_cost.configure(text=f"Birim Maliyet (C): {self.sl_cost.get():.0f} TL")
        self.lbl_elast.configure(text=f"Esneklik Çarpanı: {self.sl_elast.get():.2f}x")
        self.lbl_churn.configure(text=f"Maks. Churn Eşiği: %{self.sl_churn.get():.0f}")
        self.lbl_pmin.configure(text=f"Minimum Fiyat: {self.sl_pmin.get():.0f} TL")
        self.lbl_pmax.configure(text=f"Maksimum Fiyat: {self.sl_pmax.get():.0f} TL")

    def update_simulation(self):
        cost = self.sl_cost.get()
        elast = self.sl_elast.get()
        max_churn = self.sl_churn.get() / 100.0
        p_min = self.sl_pmin.get()
        p_max = self.sl_pmax.get()

        res = self.model.optimize_price(cost, p_min, p_max, max_churn, elast)

        self.card_pstar.configure(text=f"{res['p_star']:.1f} TL")
        self.card_profit.configure(text=f"{res['opt_profit']:.2f} TL")
        self.card_churn.configure(text=f"%{res['opt_churn'] * 100:.1f}")
        gain_color = "#22C55E" if res["profit_gain_pct"] >= 0 else "#EF4444"
        self.card_gain.configure(text=f"{res['profit_gain_pct']:+.1f}%", text_color=gain_color)

        if res["feasible"]:
            self.lbl_status.configure(
                text=f"Baseline ({res['base_price']:.1f} TL) kârı: {res['base_profit']:.2f} TL\nKısıt başarıyla sağlandı.",
                text_color="#9CA3AF"
            )
        else:
            self.lbl_status.configure(
                text="Uyarı: Verilen fiyat bandında churn kısıtı sağlanamadı. En düşük churn noktası seçildi.",
                text_color="#F59E0B"
            )

        self._plot_profit_churn(res, max_churn)
        self._plot_pareto(res)
        self._plot_heatmap(p_min, p_max, max_churn)

    def _plot_profit_churn(self, res, max_churn):
        fig, canvas = self.canvas_curve
        fig.clear()
        ax1 = fig.add_subplot(111)
        ax1.set_facecolor("#1E1E1E")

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

        lines = l1 + l2
        labels = [l.get_label() for l in lines]
        ax1.legend(lines, labels, loc="upper left", frameon=False, fontsize=9)
        ax1.set_title("Fiyat – Kâr – Churn Optimizasyon Eğrisi", fontsize=12, pad=10)

        fig.tight_layout()
        canvas.draw()

    def _plot_pareto(self, res):
        fig, canvas = self.canvas_pareto
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor("#1E1E1E")

        retention = (1.0 - res["churns"]) * 100
        sc = ax.scatter(retention, res["profits"], c=res["grid"], cmap="viridis", s=14, alpha=0.9)
        ax.scatter([(1.0 - res["opt_churn"]) * 100], [res["opt_profit"]],
                   color="#22C55E", s=110, edgecolors="white", zorder=5, label="Seçili Optimum (P*)")
        ax.set_xlabel("Müşteri Elde Tutma Oranı (%)")
        ax.set_ylabel("Beklenen Net Kâr (TL)")
        ax.set_title("Pareto Sınırı: Kâr vs. Müşteri Elde Tutma", fontsize=12, pad=10)
        ax.grid(alpha=0.2)
        ax.legend(frameon=False)

        cbar = fig.colorbar(sc, ax=ax)
        cbar.set_label("Fiyat (TL)")
        fig.tight_layout()
        canvas.draw()

    def _plot_heatmap(self, p_min, p_max, max_churn):
        fig, canvas = self.canvas_heat
        fig.clear()
        ax = fig.add_subplot(111)

        costs = np.linspace(30, 140, 8)
        elasts = np.linspace(0.7, 1.4, 7)
        mat = self.model.sensitivity_matrix(costs, elasts, p_min, p_max, max_churn)

        im = ax.imshow(mat, aspect="auto", origin="lower", cmap="magma")
        ax.set_xticks(range(len(costs)))
        ax.set_xticklabels([f"{c:.0f}" for c in costs])
        ax.set_yticks(range(len(elasts)))
        ax.set_yticklabels([f"{e:.2f}x" for e in elasts])
        ax.set_xlabel("Birim Maliyet C (TL)")
        ax.set_ylabel("Fiyat Esnekliği Çarpanı")
        ax.set_title("Duyarlılık Isı Haritası: Optimal Fiyat P* (TL)", fontsize=12, pad=10)

        for i in range(len(elasts)):
            for j in range(len(costs)):
                ax.text(j, i, f"{mat[i, j]:.0f}", ha="center", va="center", color="white", fontsize=8)

        cbar = fig.colorbar(im, ax=ax)
        cbar.set_label("Optimal Fiyat P* (TL)")
        fig.tight_layout()
        canvas.draw()


if __name__ == "__main__":
    app = PricingApp()
    app.mainloop()