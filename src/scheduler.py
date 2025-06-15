import pandas as pd, json, os

# === Load Preferences ===
with open("src/user_preferences.json") as f:
    PREF = json.load(f)

# === Load Appliance Power Profiles ===
with open("src/appliance_profile.json") as f:
    PROFILE = json.load(f)

# === Load Simulated May 8 Usage ===
orig = pd.read_csv("data/simulated_usage.csv", parse_dates=["time"])
orig["hour"] = orig["time"].dt.hour
appliance_list = orig["appliance"].unique()
n_devices = len(appliance_list)

# === Load Forecast for May 9 ===
fut = pd.read_csv("data/forecasted_load.csv", parse_dates=["time"])
pred_peaks = fut[fut["predicted_load"] > 3000]["time"].dt.hour.tolist()
print("📌 ML-predicted peak hours on May 9:", pred_peaks)

# === Load Manual Overrides ===
override_file = "data/overrides.csv"
manual_overrides = []
if os.path.exists(override_file):
    df_override = pd.read_csv(override_file)
    manual_overrides = df_override.to_dict("records")
    print("📄 Manual overrides loaded.")
else:
    print("⚠️ No manual overrides found.")

# === Build Smart Schedule ===
sched_rows = []
explain_log = []

# === Sort appliances by priority (lower number = higher priority) ===
default_profile = {"nominal_power": 100, "min_power": 20, "priority_level": 5}
sorted_apps = sorted(
    appliance_list,
    key=lambda a: PROFILE.get(a, default_profile).get("priority_level", 5)
)

for _, row in fut.iterrows():
    hour = row["time"].hour
    time = row["time"]
    forecasted_load = row["predicted_load"]

    remaining_power = forecasted_load

    for name in sorted_apps:
        profile = PROFILE.get(name, default_profile)
        prefs = PREF.get(name, {})
        min_power = profile.get("min_power", 20)
        nominal = profile.get("nominal_power", 100)
        can_delay = prefs.get("can_be_delayed", True)
        allowed_hours = prefs.get("allowed_hours", list(range(24)))

        # === Check manual override ===
        override = next((o for o in manual_overrides if o["appliance"] == name and o["hour"] == hour), None)
        if override:
            if override["action"] == "Turn OFF":
                status = 0
                assigned = 0
                reason = "Manual override: OFF"
            else:
                status = 1
                assigned = max(min_power, min(nominal, remaining_power))
                remaining_power -= assigned
                reason = "Manual override: ON"
        else:
            # Scheduler logic
            if hour in pred_peaks and can_delay and hour not in allowed_hours:
                status = 0
                assigned = 0
                reason = "Deferred: peak hour + user preference"
            elif not can_delay and hour not in allowed_hours:
                status = 0
                assigned = 0
                reason = "Not allowed hour"
            elif remaining_power >= min_power:
                status = 1
                assigned = min(nominal, remaining_power)
                remaining_power -= assigned
                reason = "Scheduled"
            else:
                status = 0
                assigned = 0
                reason = f"Insufficient power (min {min_power})"

        sched_rows.append({
            "time": time,
            "appliance": name,
            "status": status,
            "power": assigned if status else 0
        })

        explain_log.append({
            "time": time,
            "appliance": name,
            "hour": hour,
            "status": "On" if status else "Off",
            "allocated_power": assigned,
            "reason": reason
        })

# === Save Outputs ===
sched = pd.DataFrame(sched_rows)
os.makedirs("data", exist_ok=True)
sched.to_csv("data/scheduled_usage.csv", index=False)

explain_df = pd.DataFrame(explain_log)
explain_df.to_csv("data/schedule_explain.csv", index=False)

print("✅ Smart scheduling complete.")
print("📂 Data written to: data/scheduled_usage.csv + schedule_explain.csv")
