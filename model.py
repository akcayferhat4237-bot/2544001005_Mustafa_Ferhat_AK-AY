import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.optimize import minimize_scalar

class DynamicPricingModel:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.features = ["price", "tenure", "engagement"]
        self.clf = LogisticRegression()
        self.clf.fit(df[self.features], df["churn"])

        # Portföy ortalama müşteri profili
        self.avg_tenure = float(df["tenure"].mean())
        self.avg_engagement = float(df["engagement"].mean())

    def churn_probability(self, price: np.ndarray | float,
                          price_elasticity_mult: float = 1.0) -> np.ndarray | float:
        """Verilen fiyat için beklenen churn olasılığını hesaplar."""
        b0 = self.clf.intercept_[0]
        b_price, b_tenure, b_eng = self.clf.coef_[0]

        # Kullanıcı duyarlılık sürgüsüyle fiyat esnekliğini ölçekleyebilir
        logit = (
            b0
            + (b_price * price_elasticity_mult) * price
            + b_tenure * self.avg_tenure
            + b_eng * self.avg_engagement
        )
        return 1.0 / (1.0 + np.exp(-logit))

    def expected_profit(self, price: np.ndarray | float, unit_cost: float,
                        price_elasticity_mult: float = 1.0) -> np.ndarray | float:
        """E[Pi(P)] = (1 - P(churn|P)) * (P - C)"""
        p_churn = self.churn_probability(price, price_elasticity_mult)
        return (1.0 - p_churn) * (price - unit_cost)

    def optimize_price(self, unit_cost: float, p_min: float, p_max: float,
                       max_churn: float, price_elasticity_mult: float = 1.0) -> dict:
        """Maksimum churn kısıtı altında beklenen kârı maksimize eden P* fiyatını bulur."""
        grid = np.linspace(p_min, p_max, 500)
        churns = self.churn_probability(grid, price_elasticity_mult)
        profits = (1.0 - churns) * (grid - unit_cost)

        feasible_mask = churns <= max_churn
        if np.any(feasible_mask):
            f_grid = grid[feasible_mask]
            f_profits = profits[feasible_mask]
            idx = int(np.argmax(f_profits))
            p_star = float(f_grid[idx])
            feasible = True
        else:
            # Kısıt hiçbir fiyatta sağlanmıyorsa en düşük churn veren fiyatı döndür
            idx = int(np.argmin(churns))
            p_star = float(grid[idx])
            feasible = False

        # Sabit (mevcut) fiyat baseline karşılaştırması
        base_price = float(self.df["price"].mean())
        base_churn = float(self.churn_probability(base_price, price_elasticity_mult))
        base_profit = float(self.expected_profit(base_price, unit_cost, price_elasticity_mult))

        opt_churn = float(self.churn_probability(p_star, price_elasticity_mult))
        opt_profit = float(self.expected_profit(p_star, unit_cost, price_elasticity_mult))

        return {
            "feasible": feasible,
            "p_star": p_star,
            "opt_churn": opt_churn,
            "opt_profit": opt_profit,
            "base_price": base_price,
            "base_churn": base_churn,
            "base_profit": base_profit,
            "profit_gain_pct": ((opt_profit - base_profit) / abs(base_profit) * 100) if base_profit != 0 else 0.0,
            "grid": grid,
            "churns": churns,
            "profits": profits
        }

    def sensitivity_matrix(self, cost_range: np.ndarray,
                           elasticity_range: np.ndarray,
                           p_min: float, p_max: float, max_churn: float) -> np.ndarray:
        """Maliyet ve esneklik değiştikçe optimal fiyatın (P*) nasıl kaydığını hesaplar."""
        matrix = np.zeros((len(elasticity_range), len(cost_range)))
        for i, el in enumerate(elasticity_range):
            for j, c in enumerate(cost_range):
                res = self.optimize_price(c, p_min, p_max, max_churn, el)
                matrix[i, j] = res["p_star"]
        return matrix