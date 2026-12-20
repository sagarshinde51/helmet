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
    df = df[(df["lat"] != 0) & (df["lon"] != 0)].copy()
    return df

# --- TABS FOR FIELD WORKER & CONTROL ROOM ---
tab_map, tab_worker = st.tabs(["🗺️ Live Hazard Map (Control Room)", "📍 Field Worker GPS & Alert"])

# ==========================================
# TAB 1: LIVE HAZARD MAP FROM DATABASE
# ==========================================
with tab_map:
    try:
        df_alerts = load_hazard_logs(data_source)

        if df_alerts.empty:
            st.info("No active hazard coordinates found in `MobileAlert` yet. Waiting for IoT sensor or mobile trigger...")
        else:
            latest = df_alerts.iloc[0]

            # Top KPI Metrics
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Logged Hazards", len(df_alerts))
            m2.metric("Latest Alert ID", f"#{latest['id']}")
            m3.metric("Last Detection (IST)", str(latest["dateTime"]))
            m4.metric("Trigger Flag Status", str(latest["flag"]))

            # Build Interactive Folium Map centered on the latest alert
            hazard_map = folium.Map(location=[latest["lat"], latest["lon"]], zoom_start=16)

            for idx, row in df_alerts.iterrows():
                is_latest = (row["id"] == latest["id"])
                gmaps_url = f"https://www.google.com/maps?q={row['lat']},{row['lon']}"
                popup_html = f"""
                <div style="font-family: Arial; width: 200px;">
                    <b>{'🚨 LATEST HAZARD' if is_latest else '⚠️ Logged Hazard'} (#{row['id']})</b><br>
                    <b>Time (IST):</b> {row['dateTime']}<br>
                    <b>Lat:</b> {row['lat']:.6f}<br>
                    <b>Lon:</b> {row['lon']:.6f}<br>
                    <b>Flag:</b> {row['flag']}<br>
                    <a href="{gmaps_url}" target="_blank">Open in Google Maps ↗</a>
                </div>
                """
                folium.Marker(
                    location=[row["lat"], row["lon"]],
                    popup=folium.Popup(popup_html, max_width=250),
                    tooltip=f"Hazard #{row['id']} — {row['dateTime']}",
                    icon=folium.Icon(
                        color="red" if is_latest else "orange",
                        icon="bolt" if is_latest else "exclamation-sign",
                        prefix="fa" if is_latest else "glyphicon"
                    )
                ).add_to(hazard_map)

            st_folium(hazard_map, width=1200, height=500)

            # Data Table with Direct Google Maps Links
            st.subheader("📋 Recorded Voltage & Path Hazard Logs")
            display_df = df_alerts.copy()
            display_df["Google Maps"] = display_df.apply(
                lambda r: f"https://www.google.com/maps?q={r['lat']},{r['lon']}", axis=1
            )
            st.dataframe(
                display_df,
                column_config={
                    "Google Maps": st.column_config.LinkColumn("Navigation Link")
                },
                use_container_width=True,
                hide_index=True
            )

    except Exception as e:
        st.error(f"Could not fetch hazard logs: {e}")
        st.info("Tip: Switch 'Database Fetch Method' in the sidebar to **PHP JSON Endpoint (Fallback)** if remote MySQL access is restricted on your server.")

# ==========================================
# TAB 2: READ WORKER LOCATION ON PHONE/BROWSER
# ==========================================
with tab_worker:
    st.subheader("📡 Read Field Worker Device Location")
    st.write("Tap the location target button below to read your phone/laptop GPS and log a voltage or path hazard alert.")

    loc = streamlit_geolocation()

    if loc and loc.get("latitude") is not None:
        w_lat = loc["latitude"]
        w_lon = loc["longitude"]
        w_acc = loc.get("accuracy")

        c1, c2, c3 = st.columns(3)
        c1.metric("Worker Latitude", f"{w_lat:.6f}")
        c2.metric("Worker Longitude", f"{w_lon:.6f}")
        c3.metric("GPS Accuracy", f"{w_acc:.1f} m" if w_acc else "N/A")

        # Show worker's live position on a map
        worker_map = folium.Map(location=[w_lat, w_lon], zoom_start=17)
        folium.Marker(
            location=[w_lat, w_lon],
            tooltip="Your Current Position",
            icon=folium.Icon(color="green", icon="user", prefix="fa")
        ).add_to(worker_map)
        st_folium(worker_map, width=900, height=350)

        # Trigger PHP insert_and_reset.php with flag=1
        if st.button("🚨 Report Hazard at Current Location (Trigger Alert)", type="primary"):
            try:
                resp = requests.get(
                    INSERT_ENDPOINT,
                    params={"lat": w_lat, "lon": w_lon, "flag": "1"},
                    timeout=10
                )
                st.success(f"Alert Logged! Server Response: {resp.text}")
            except requests.RequestException as req_err:
                st.error(f"Failed to reach PHP server: {req_err}")
    else:
        st.warning("Click the location icon above and grant browser GPS permission to read your coordinates.")

# Optional auto-refresh loop
if auto_refresh:
    import time
    time.sleep(10)
    st.rerun()
