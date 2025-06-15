import streamlit as st
import pandas as pd
import json
import os
from pathlib import Path
import matplotlib.pyplot as plt
from streamlit.components.v1 import html as st_html


# ==== Custom CSS ====
st.markdown("""
<style>
/* Sidebar styling for modern nav buttons */
section[data-testid="stSidebar"] {
    background-color: #111827;
    color: white;
}
.sidebar-button {
    display: block;
    padding: 12px 18px;
    margin: 8px 0;
    font-weight: 500;
    background-color: #1f2937;
    color: #fff;
    border-radius: 8px;
    transition: all 0.2s ease-in-out;
    border: none;
}
.sidebar-button:hover {
    background-color: #2563eb;
    transform: scale(1.02);
    cursor: pointer;
}
.sidebar-button-selected {
    background-color: #2563eb;
    box-shadow: 0 0 12px rgba(37,99,235,0.5);
}
</style>

""", unsafe_allow_html=True)

# ==== Sidebar Navigation with Custom-Styled Radio Buttons ====
# ==== Sidebar Navigation with Styled Radio ====
tabs = [
    "Overview", "Load Comparison", "Preferences Editor", "Scheduling Logs",
    "Manual Overrides", "Monitoring & Insights", "Export Data", "Live Simulation"
]

st.markdown("""
<style>
/* Modern sidebar navigation */
div[data-baseweb="select"] > div {
    background-color: #f0f0f0;
    border-radius: 10px;
}
.css-1wa3eu0-placeholder {
    color: #888 !important;
}
.css-1uccc91-singleValue {
    font-weight: 600;
    color: #333;
}
.css-1okebmr-indicatorSeparator {
    display: none;
}
.css-tlfecz-indicatorContainer {
    color: #888;
}
.fade-container {
    animation: fadeSlideIn 0.5s ease-in-out;
}
@keyframes fadeSlideIn {
    0% { opacity: 0; transform: translateY(20px); }
    100% { opacity: 1; transform: translateY(0); }
}
</style>
""", unsafe_allow_html=True)


if "active_tab" not in st.session_state:
    st.session_state.active_tab = tabs[0]

# Render vertical buttons as navigation with visual feedback
st.sidebar.markdown("### 🔧 Navigation")

for tab in tabs:
    if st.sidebar.button(tab, key=f"nav_{tab}"):
        st.session_state.active_tab = tab

# Apply fade animation on content switch
st.markdown('<div class="fade-container">', unsafe_allow_html=True)
section = st.session_state.active_tab


# ==== Load data ====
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

    # 1️⃣ Original vs Scheduled Load
    st.subheader("📉 Original vs Scheduled Load")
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

    # 2️⃣ Appliance-wise Scheduled Contribution
    st.subheader("📦 Appliance-wise Scheduled Contribution")
    stacked = scheduled.groupby(["time", "appliance"])["power"].sum().unstack().fillna(0)
    fig2, ax2 = plt.subplots(figsize=(10, 4))
    stacked.plot.area(ax=ax2)
    ax2.set_title("Scheduled Appliance Contributions by Hour")
    ax2.set_ylabel("Power (W)")
    ax2.set_xlabel("Time")
    ax2.grid(True)
    st.pyplot(fig2)

    # 3️⃣ ML Forecasted Load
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

    # 4️⃣ Energy Summary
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
    profile_path = Path("src/appliance_profile.json")
    prefs = json.load(open(prefs_path)) if prefs_path.exists() else {}
    profiles = json.load(open(profile_path)) if profile_path.exists() else {}

    edited_prefs = {}
    edited_profiles = {}

    for device in sorted(prefs.keys()):
        with st.expander(f"{device}"):
            delay = st.checkbox("Can be delayed", value=prefs[device].get("can_be_delayed", True), key=f"{device}_delay")
            allowed = st.multiselect("Allowed Hours", options=list(range(24)),
                                     default=prefs[device].get("allowed_hours", list(range(24))),
                                     key=f"{device}_hours")
            priority = st.slider("Priority Level (1 = High, 5 = Low)", 1, 5,
                                 value=profiles.get(device, {}).get("priority_level", 3),
                                 key=f"{device}_priority")

            edited_prefs[device] = {
                "can_be_delayed": delay,
                "allowed_hours": allowed
            }

            edited_profiles[device] = profiles.get(device, {})
            edited_profiles[device]["priority_level"] = priority

    if st.button("💾 Save Preferences"):
        with open(prefs_path, "w") as f:
            json.dump(edited_prefs, f, indent=4)
        with open(profile_path, "w") as f:
            json.dump(edited_profiles, f, indent=4)
        st.success("Preferences and priorities saved successfully.")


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

    import streamlit.components.v1 as components
    preferences = json.load(open("src/user_preferences.json"))
    profile = json.load(open("src/appliance_profile.json"))

    cards_html = ""
    for _, row in hourly_data.iterrows():
        name = row["appliance"]
        power = row["power"]
        is_on = row["status"] == 1
        emoji = "🟢" if is_on else "🔴"
        priority = profile.get(name, {}).get("priority", "N/A")
        delayable = "Yes" if preferences.get(name, {}).get("can_be_delayed", True) else "No"

        cards_html += f"""
        <div class="flip-card">
            <div class="flip-card-inner">
                <div class="flip-card-front">
                    <h4>{name}</h4>
                    <p>Status: {emoji} {'ON' if is_on else 'OFF'}</p>
                </div>
                <div class="flip-card-back">
                    <p>Power: {power:.1f} W</p>
                    <p>Priority: {priority}</p>
                    <p>Delayable: {delayable}</p>
                </div>
            </div>
        </div>
        """

    final_html = f"""
    <style>
    .flip-container {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
        gap: 30px;
        padding: 30px 20px;
        justify-items: center;
    }}

    .flip-card {{
        background-color: transparent;
        width: 180px;
        height: 160px;
        perspective: 1000px;
        border-radius: 12px;
    }}

    .flip-card-inner {{
        position: relative;
        width: 100%;
        height: 100%;
        transition: transform 0.6s;
        transform-style: preserve-3d;
        border-radius: 12px;
    }}

    .flip-card:hover .flip-card-inner {{
        transform: rotateY(180deg);
    }}

    .flip-card-front, .flip-card-back {{
        position: absolute;
        width: 100%;
        height: 100%;
        backface-visibility: hidden;
        -webkit-backface-visibility: hidden;
        border-radius: 12px;
        padding: 12px;
        box-sizing: border-box;
        background-color: #ffffff;
        box-shadow: 0 2px 6px rgba(0,0,0,0.1);
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }}

    .flip-card-back {{
        background-color: #f2f2f2;
        transform: rotateY(180deg);
    }}

    h4 {{
        margin-bottom: 8px;
    }}
    </style>

    <div class="flip-container">
        {cards_html}
    </div>
    """

    components.html(final_html, height=700, scrolling=True)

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
# === End of fade container ===
st.markdown('</div>', unsafe_allow_html=True)
