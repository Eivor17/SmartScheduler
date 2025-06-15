import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os
import json
from pathlib import Path

st.set_page_config(layout="wide", page_title="Smart Scheduler Dashboard")

# Sidebar navigation
st.sidebar.title("🔧 Navigation")
section = st.sidebar.radio("Go to section", [
    "Overview",
    "Load Comparison",
    "Preferences Editor",
    "Scheduling Logs",
    "Manual Overrides",
    "Monitoring & Insights",
    "Export Data",
    "Live Simulation"
])

# Load data
original = pd.read_csv("data/simulated_usage.csv", parse_dates=["time"])
scheduled = pd.read_csv("data/scheduled_usage.csv", parse_dates=["time"])
forecast = pd.read_csv("data/forecasted_load.csv", parse_dates=["time"])
original["hour"] = original["time"].dt.hour
scheduled["hour"] = scheduled["time"].dt.hour

# ========== Overview ==========
if section == "Overview":
    st.title("🏠 Smart Appliance Scheduler")
    st.markdown("""
    Welcome to the Smart Scheduler Dashboard!  
    Use the sidebar to explore appliance-level data, visualize load shifting, edit preferences, simulate performance, and export results.
    """)

# ========== Load Comparison ==========
elif section == "Load Comparison":
    st.title("📊 Power Usage Comparison")

    orig_hourly = original.groupby("time")["power"].sum()
    sched_hourly = scheduled.groupby("time")["power"].sum()

    fig1, ax1 = plt.subplots(figsize=(10, 4))
    ax1.plot(orig_hourly.index, orig_hourly.values, label="Original Load (May 8)", color="red")
    ax1.plot(sched_hourly.index, sched_hourly.values, label="Scheduled Load (May 9)", color="green")
    ax1.axhline(3000, linestyle="--", color="gray", label="Threshold (3000W)")
    ax1.set_title("Original vs Scheduled Load")
    ax1.set_xlabel("Time")
    ax1.set_ylabel("Power (W)")
    ax1.legend()
    ax1.grid(True)
    st.pyplot(fig1)

    st.subheader("📦 Appliance-wise Scheduled Contribution")
    stacked = scheduled.groupby(["time", "appliance"])["power"].sum().unstack().fillna(0)
    fig2, ax2 = plt.subplots(figsize=(10, 4))
    stacked.plot.area(ax=ax2)
    ax2.set_title("Scheduled Appliance Contributions by Hour")
    ax2.set_ylabel("Power (W)")
    ax2.set_xlabel("Time")
    ax2.grid(True)
    st.pyplot(fig2)

    st.subheader("📈 ML Forecasted Load for May 9")
    try:
        fig3, ax3 = plt.subplots(figsize=(10, 4))
        ax3.plot(forecast["time"], forecast["predicted_load"], marker="o", label="Predicted Load", color="blue")
        ax3.axhline(3000, linestyle="--", color="red", label="Threshold (3000W)")
        ax3.set_title("Forecasted Load for May 9")
        ax3.set_ylabel("Predicted Power (W)")
        ax3.set_xlabel("Time")
        ax3.legend()
        ax3.grid(True)
        st.pyplot(fig3)
    except Exception as e:
        st.warning(f"Could not plot forecasted load: {e}")

    # Energy savings summary
    st.subheader("🔍 Energy Summary")
    energy_orig = orig_hourly.sum()
    energy_sched = sched_hourly.sum()
    percent_saved = ((energy_orig - energy_sched) / energy_orig) * 100 if energy_orig else 0
    st.metric("Energy Before Scheduling", f"{energy_orig:.2f} Wh")
    st.metric("Energy After Scheduling", f"{energy_sched:.2f} Wh")
    st.metric("Energy Reduction", f"{energy_orig - energy_sched:.2f} Wh", delta=f"{percent_saved:.2f}%")

# ========== Preferences Editor ==========
elif section == "Preferences Editor":
    st.title("⚙️ User Preferences Editor")
    prefs_path = Path("src/user_preferences.json")
    prefs = json.load(open(prefs_path)) if prefs_path.exists() else {}

    edited = {}
    for device, settings in prefs.items():
        with st.expander(f"{device}"):
            delay = st.checkbox("Can be delayed", value=settings.get("can_be_delayed", True), key=f"{device}_delay")
            allowed = st.multiselect("Allowed Hours", options=list(range(24)),
                                     default=settings.get("allowed_hours", list(range(24))),
                                     key=f"{device}_hours")
            edited[device] = {"can_be_delayed": delay, "allowed_hours": allowed}

    if st.button("💾 Save Preferences"):
        with open(prefs_path, "w") as f:
            json.dump(edited, f, indent=4)
        st.success("Preferences saved successfully.")

# ========== Scheduling Logs ==========
elif section == "Scheduling Logs":
    st.title("🧠 Scheduling Reason Log")
    try:
        explain_df = pd.read_csv("data/schedule_explain.csv", parse_dates=["time"])
        st.dataframe(explain_df.sort_values(by="time"))
    except:
        st.warning("Explanation log not found. Run scheduler to generate.")

# ========== Manual Overrides ==========
elif section == "Manual Overrides":
    st.title("🖐️ Manual Appliance Overrides")
    override_file = "data/overrides.csv"
    col1, col2 = st.columns(2)

    with col1:
        override_appliance = st.selectbox("Appliance", options=scheduled["appliance"].unique())
        override_hour = st.selectbox("Hour", options=scheduled["hour"].unique())
    with col2:
        override_action = st.radio("Action", ["Turn ON", "Turn OFF"])

    if st.button("✅ Apply Override"):
        log = {"appliance": override_appliance, "hour": override_hour, "action": override_action, "reason": "User override"}
        if os.path.exists(override_file):
            df = pd.read_csv(override_file)
            df = df[~((df["appliance"] == override_appliance) & (df["hour"] == override_hour))]
            df = pd.concat([df, pd.DataFrame([log])], ignore_index=True)
        else:
            df = pd.DataFrame([log])
        df.to_csv(override_file, index=False)
        st.success(f"Override for {override_appliance} at hour {override_hour} saved.")

    st.subheader("📄 Logged Overrides")
    if os.path.exists(override_file):
        st.dataframe(pd.read_csv(override_file))
        if st.button("🧹 Clear Overrides"):
            os.remove(override_file)
            st.success("All overrides cleared.")
    else:
        st.info("No overrides logged yet.")

# ========== Monitoring & Insights ==========
elif section == "Monitoring & Insights":
    st.title("📈 Monitoring & Efficiency Insights")

    st.subheader("💡 Comfort vs Efficiency Score")
    flexible = scheduled[scheduled["appliance"].isin(
        [k for k, v in json.load(open("src/user_preferences.json")).items() if v.get("can_be_delayed", True)]
    )]
    delayed_count = (flexible["status"] == 0).sum()
    total_flexible = flexible.shape[0]
    comfort_score = 100 - (delayed_count / total_flexible * 100) if total_flexible else 100
    efficiency_score = (delayed_count / total_flexible * 100) if total_flexible else 0

    colA, colB = st.columns(2)
    colA.metric("Comfort Score", f"{comfort_score:.2f} %")
    colB.metric("Efficiency Score", f"{efficiency_score:.2f} %")

    st.subheader("📊 Peak Load Reduction")
    forecast["hour"] = forecast["time"].dt.hour
    predicted_peaks = forecast[forecast["predicted_load"] > 3000]["hour"].tolist()
    original_peak = original[original["hour"].isin(predicted_peaks)]["power"].sum()
    scheduled_peak = scheduled[scheduled["hour"].isin(predicted_peaks)]["power"].sum()
    reduction = original_peak - scheduled_peak
    percent = (reduction / original_peak * 100) if original_peak else 0
    st.metric("Total Peak Load Reduction", f"{reduction:.2f} W", delta=f"{percent:.2f}%")

    st.subheader("🕒 Real-Time Load Monitoring Log")
    if os.path.exists("data/monitor_log.csv"):
        mlog = pd.read_csv("data/monitor_log.csv", parse_dates=["time"])
        st.dataframe(mlog)
    else:
        st.info("Real-time monitoring log not found.")

# ========== Export ==========
elif section == "Export Data":
    st.title("📦 Export & Raw Data")

    st.subheader("📥 Download CSV Files")
    for fname in ["simulated_usage.csv", "forecasted_load.csv", "scheduled_usage.csv", "overrides.csv", "schedule_explain.csv"]:
        fpath = f"data/{fname}"
        if os.path.exists(fpath):
            with open(fpath, "rb") as file:
                st.download_button(f"⬇ Download {fname}", file, file_name=fname)

    st.subheader("📄 View Raw Data Tables")
    st.write("🔹 Simulated Usage", original.head())
    st.write("🔹 Forecasted Load", forecast.head())
    st.write("🔹 Scheduled Usage", scheduled.head())
    try:
        overrides = pd.read_csv("data/overrides.csv")
        st.write("🔹 Overrides", overrides.head())
    except:
        st.write("🔹 Overrides: Not Available")
    try:
        explain = pd.read_csv("data/schedule_explain.csv")
        st.write("🔹 Explanation Log", explain.head())
    except:
        st.write("🔹 Explanation Log: Not Available")

# ========== Live Simulation ==========
elif section == "Live Simulation":
    st.title("📡 Live Smart Home Simulation")
    st.markdown("Step through each hour to simulate scheduled appliance usage in real-time.")

    try:
        scheduled["hour"] = scheduled["time"].dt.hour
    except Exception as e:
        st.error(f"❌ Error loading scheduled data: {e}")
        st.stop()

    if "sim_hour" not in st.session_state:
        st.session_state.sim_hour = 0

    st.markdown(f"### ⏰ Current Hour: `{st.session_state.sim_hour}:00`")

    col1, col2 = st.columns([1, 1])
    if col1.button("▶ Next Hour"):
        st.session_state.sim_hour = (st.session_state.sim_hour + 1) % 24
    if col2.button("🔄 Reset"):
        st.session_state.sim_hour = 0

    hour = st.session_state.sim_hour
    hourly_data = scheduled[scheduled["hour"] == hour]
    total_power = hourly_data["power"].sum()
    running = hourly_data[hourly_data["status"] == 1][["appliance", "power"]]

    st.metric("⚡ Total Power", f"{total_power:.2f} W")

    if total_power <= 3000:
        st.success("✅ Load within safe limit")
    else:
        st.error("🚨 Peak Load Exceeded!")

    st.subheader("🏠 Appliance Status")
    cols = st.columns(min(len(hourly_data), 4))
    for i, (_, row) in enumerate(hourly_data.iterrows()):
        name = row["appliance"]
        status = "🟢 ON" if row["status"] == 1 else "🔴 OFF"
        power = row["power"]
        cols[i % 4].markdown(f"**{name}**  \n{status}  \n🔋 {power:.0f} W")

    st.subheader("📊 Appliance Load This Hour")
    bar_df = running.set_index("appliance")
    if not bar_df.empty:
        fig, ax = plt.subplots(figsize=(8, 3))
        bar_df.plot(kind="bar", legend=False, ax=ax, color="skyblue")
        ax.axhline(3000 / len(bar_df), linestyle="--", color="red", linewidth=1)
        ax.set_ylabel("Power (W)")
        ax.set_title("Appliance Load This Hour")
        st.pyplot(fig)
    else:
        st.info("No appliances ON during this hour.")

    st.markdown("---")
    st.dataframe(hourly_data)
