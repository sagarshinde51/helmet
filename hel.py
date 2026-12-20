import streamlit as st
import pandas as pd
import requests
import mysql.connector
import folium
from streamlit_folium import st_folium
from streamlit_geolocation import streamlit_geolocation

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="VoltPath Live | Field Hazard Monitor",
    page_icon="⚡",
    layout="wide"
)

# --- CONFIGURATION (Update PHP_BASE_URL to your actual domain/folder) ---
PHP_BASE_URL = "http://yourdomain.com"  # e.g., https://yoursite.com/iot
INSERT_ENDPOINT = f"{PHP_BASE_URL}/insert_and_reset.php"
READ_ENDPOINT = f"{PHP_BASE_URL}/get_locations.php"

DB_CONFIG = {
    "host": "82.180.143.66",
    "user": "u263681140_students",
    "password": "testStudents@123",
    "database": "u263681140_students",
    "connect_timeout": 5
}

# --- HEADER ---
st.title("⚡ VoltPath Live: Non-Contact Voltage & Path Hazard Monitor")
st.caption("Real-Time IoT Safety & GPS Hazard Mapping Dashboard for Field Workers")

# Sidebar Controls
with st.sidebar:
    st.header("⚙️ System Controls")
    data_source = st.radio(
        "Database Fetch Method",
        ["Direct MySQL Connection", "PHP JSON Endpoint (Fallback)"],
        help="Use PHP JSON Endpoint if your hosting provider blocks external MySQL connections."
    )
    auto_refresh = st.checkbox("Auto-Refresh Map (every 10s)", value=False)
    if st.button("🔄 Refresh Now", use_container_width=True):
        st.rerun()

    st.divider()
    st.markdown("**Legend:**")
    st.markdown("🔴 **Red Pin:** Latest Active Hazard Alert")
    st.markdown("🟠 **Orange Pin:** Previous Logged Hazards")
    st.markdown("🟢 **Green Pin:** Current Field Worker Position")

# --- HELPER: FETCH HAZARD LOGS FROM DB ---
def load_hazard_logs(method: str) -> pd.DataFrame:
    if method == "Direct MySQL Connection":
        conn = mysql.connector.connect(**DB_CONFIG)
        query = "SELECT id, dateTime, lat, lon, flag FROM MobileAlert ORDER BY id DESC"
        df = pd.read_sql(query, conn)
        conn.close()
    else:
        res = requests.get(READ_ENDPOINT, timeout=10)
        res.raise_for_status()
        df = pd.DataFrame(res.json())

    if df.empty:
        return df

    # Clean VARCHAR lat/lon into valid floats and filter out '0' placeholders
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df = df.dropna(subset=["lat", "lon"])
    df = df[(df["lat"] != 0) & (df["lon"] != 0
