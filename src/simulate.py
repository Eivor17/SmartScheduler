import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# 24 hours only
start = datetime(2025,5,8,0,0)
times = [start + timedelta(hours=i) for i in range(24)]

appliances = {
    "Fridge": {"power":150, "priority":"High"},
    "Lights": {"power":100,"priority":"High"},
    "TV": {"power":200, "priority":"Medium"},
    "AC": {"power":1200,"priority":"Medium"},
    "Washer":{"power":500, "priority":"Low"},
    "Heater":{"power":1800,"priority":"Low"}
}

rows=[]
for t in times:
    h=t.hour
    for name,info in appliances.items():
        p0={"High":0.8,"Medium":0.5,"Low":0.3}[info["priority"]]
        if 18<=h<=21: p0+=0.15
        on = np.random.rand()<min(p0,1)
        rows.append({
          "time":t, "appliance":name,
          "status":int(on),
          "priority":info["priority"],
          "power":info["power"] if on else 0
        })

df=pd.DataFrame(rows)
os.makedirs("data",exist_ok=True)
df.to_csv("data/simulated_usage.csv",index=False)
print("✅ simulate.py : data/simulated_usage.csv written")
