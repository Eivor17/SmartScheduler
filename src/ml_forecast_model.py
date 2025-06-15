import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
import os
import datetime

# === Load May 8 simulated usage ===
df = pd.read_csv("data/simulated_usage.csv", parse_dates=["time"])
df["hour"] = df["time"].dt.hour
df["day"] = df["time"].dt.dayofweek

# Aggregate power by hour of day (across appliances)
hourly = df.groupby(["hour", "day"])["power"].sum().reset_index()

# === Train Decision Tree Regressor ===
X = hourly[["hour", "day"]]
y = hourly["power"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = DecisionTreeRegressor(max_depth=5, random_state=42)
model.fit(X_train, y_train)

# === Forecast for May 9 ===
forecast_time = pd.date_range(start="2025-05-09", periods=24, freq="H")
forecast_df = pd.DataFrame({
    "time": forecast_time,
    "hour": forecast_time.hour,
    "day": forecast_time.dayofweek
})

# Predict and clip very low values
forecast_df["predicted_load"] = model.predict(forecast_df[["hour", "day"]])
forecast_df["predicted_load"] = forecast_df["predicted_load"].clip(lower=300)

# === Save forecast ===
os.makedirs("data", exist_ok=True)
forecast_df.to_csv("data/forecasted_load.csv", index=False)

# === Plot ===
plt.figure(figsize=(10, 4))
plt.plot(forecast_df["time"], forecast_df["predicted_load"], marker='o', label="Predicted Load", color='blue')
plt.axhline(3000, linestyle='--', color='red', label="3000W Threshold")
plt.title("Forecasted Load for May 9")
plt.xlabel("Time")
plt.ylabel("Power (W)")
plt.grid(True)
plt.legend()
plt.tight_layout()

os.makedirs("results", exist_ok=True)
plt.savefig("results/predicted_load.png")
plt.show()

print("✅ ml_forecast_model.py: forecasted_load.csv + predicted_load.png saved")
