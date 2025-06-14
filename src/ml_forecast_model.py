import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
import os

# Load May 8 data
df = pd.read_csv("data/simulated_usage.csv", parse_dates=["time"])
hourly = df.groupby("time")["power"].sum().reset_index()
hourly["hour"]=hourly["time"].dt.hour
hourly["day"]=hourly["time"].dt.dayofweek

X=hourly[["hour","day"]]; y=hourly["power"]
Xtr, Xte, ytr, yte = train_test_split(X,y,test_size=0.2,random_state=42)
model=DecisionTreeRegressor(max_depth=5); model.fit(Xtr,ytr)

# Forecast May 9
import datetime
start = datetime.datetime(2025,5,9,0,0)
fut = [start + datetime.timedelta(hours=i) for i in range(24)]
fdf = pd.DataFrame({"time":fut})
fdf["hour"]=fdf["time"].dt.hour; fdf["day"]=fdf["time"].dt.dayofweek
fdf["predicted_load"]=model.predict(fdf[["hour","day"]])
fdf.to_csv("data/forecasted_load.csv",index=False)

# Plot
plt.figure(figsize=(10,4))
plt.plot(fdf["time"],fdf["predicted_load"],marker='o',label="Predicted Load")
plt.axhline(3000,linestyle='--',color='red',label="3000W Threshold")
plt.title("Forecasted May 9 Load")
plt.xlabel("Time"); plt.ylabel("W")
plt.legend(); plt.grid(True); plt.tight_layout()
os.makedirs("results",exist_ok=True)
plt.savefig("results/predicted_load.png")
plt.show()
print("✅ ml_forecast_model.py : forecasted_load.csv, predicted_load.png")
