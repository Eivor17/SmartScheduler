import pandas as pd
import time
import json
import os

# Load original data
df = pd.read_csv("data/simulated_usage.csv", parse_dates=["time"])
df["hour"] = df["time"].dt.hour

# Load preferences
with open("src/user_preferences.json") as f:
    prefs = json.load(f)

# Parameters
threshold = 3000
delay_seconds = 0.25  # simulate time delay (0.25s = ~6 hours per minute)

# Prepare logging
log = []

print("🚦 Starting Real-Time Load Monitor...")
for t in df["time"].unique():
    current = df[df["time"] == t].copy()
    hour = current["hour"].iloc[0]
    total = current["power"].sum()

    actions = []
    if total > threshold:
        # Too much load — try to shed low-priority or allowed devices
        for i, row in current.iterrows():
            name = row["appliance"]
            p = prefs.get(name, {})
            if not p.get("can_be_delayed", True):
                continue  # don't touch

            allowed = p.get("allowed_hours", list(range(24)))
            if hour not in allowed:
                # Delay this appliance
                current.at[i, "status"] = 0
                current.at[i, "power"] = 0
                actions.append(f"⚠️ Delayed {name} (not in allowed_hours)")
            else:
                actions.append(f"✅ Allowed {name} (within allowed_hours)")
        current_total = current["power"].sum()
    else:
        actions.append("✅ All within threshold")

    log.append({
        "time": t,
        "original_load": total,
        "adjusted_load": current["power"].sum(),
        "actions": " | ".join(actions)
    })

    # Simulate real-time
    print(f"[{t}] Load: {total}W → Adjusted: {current['power'].sum()}W | Actions: {len(actions)}")
    time.sleep(delay_seconds)

# Save log
os.makedirs("data", exist_ok=True)
pd.DataFrame(log).to_csv("data/monitor_log.csv", index=False)
print("✅ Real-time monitoring complete. Log saved to data/monitor_log.csv")
