import streamlit as st
import pandas as pd

st.set_page_config(layout="wide")
st.title("📡 Test Smart Home Simulation")

try:
    scheduled = pd.read_csv("data/scheduled_usage.csv", parse_dates=["time"])
    scheduled["hour"] = scheduled["time"].dt.hour
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

if "sim_hour" not in st.session_state:
    st.session_state.sim_hour = 0

col1, col2 = st.columns(2)
if col1.button("Next Hour"):
    st.session_state.sim_hour = (st.session_state.sim_hour + 1) % 24
if col2.button("Reset"):
    st.session_state.sim_hour = 0

hour = st.session_state.sim_hour
st.write(f"Current Hour: {hour}")
hour_data = scheduled[scheduled["hour"] == hour]
st.dataframe(hour_data)
