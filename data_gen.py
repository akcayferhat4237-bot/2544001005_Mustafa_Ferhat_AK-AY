import numpy as np
import pandas as pd

def generate_customer_data(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Fiyat esnekliğine sahip sentetik abonelik / müşteri verisi üretir."""
    rng = np.random.default_rng(seed)

    tenure = rng.integers(1, 48, size=n_samples)           # Abonelik süresi (ay)
    engagement = rng.normal(loc=50, scale=15, size=n_samples).clip(10, 100)
    price = rng.uniform(80, 260, size=n_samples)           # Sunulan fiyat (TL)

    # Gerçek veri üreten lojistik denklem (hidden truth)
    logit = (
        -3.2
        + 0.028 * price          # Fiyat arttıkça churn artar
        - 0.035 * tenure         # Kıdem arttıkça churn azalır
        - 0.040 * engagement     # Bağlılık arttıkça churn azalır
    )
    prob_churn = 1 / (1 + np.exp(-logit))
    churn = rng.binomial(1, prob_churn)

    return pd.DataFrame({
        "tenure": tenure,
        "engagement": engagement,
        "price": np.round(price, 2),
        "churn": churn
    })

if __name__ == "__main__":
    df = generate_customer_data()
    print(df.head())
    print(f"Ortalama Churn Oranı: %{df['churn'].mean() * 100:.2f}")