import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

start = datetime(2025,5,8,0,0)
times = [start + timedelta(hours=i) for i in range(24)]

appliances = {
    "Fridge": {"power": 150, "priority": "High"},
    "Lights": {"power": 100, "priority": "High"},
    "Fan": {"power": 80, "priority": "High"},
    "TV": {"power": 200, "priority": "Medium"},
    "AC": {"power": 1200, "priority": "Medium"},
    "Computer": {"power": 300, "priority": "Medium"},
    "Washer": {"power": 500, "priority": "Low"},
    "Heater": {"power": 1800, "priority": "Low"},
    "Microwave": {"power": 1000, "priority": "Low"},
    "Iron": {"power": 1100, "priority": "Low"}
}

rows = []

for t in times:
    h = t.hour
    for name, info in appliances.items():
        base_prob = {"High": 0.7, "Medium": 0.5, "Low": 0.3}[info["priority"]]

        # Higher usage 18–22 (peak hours)
        if 18 <= h <= 22:
            base_prob += 0.2
        elif 6 <= h <= 9:
            base_prob += 0.1

        on = np.random.rand() < min(base_prob, 1)
        jitter = np.random.uniform(0.95, 1.1)
        power = round(info["power"] * jitter) if on else 0

        rows.append({
            "time": t,
            "appliance": name,
            "status": int(on),
            "priority": info["priority"],
            "power": power
        })

df = pd.DataFrame(rows)
os.makedirs("data", exist_ok=True)
df.to_csv("data/simulated_usage.csv", index=False)
print("✅ simulate.py : more balanced and realistic load profile written")
