import streamlit as st
import pandas as pd
import requests
from streamlit_geolocation import streamlit_geolocation

st.set_page_config(page_title="Live Location Reader", page_icon="📍")
st.title("📍 Read Device Location")
st.write("Click the target button below and allow browser location access.")

# Renders the geolocation button and returns a dict with coordinates
location = streamlit_geolocation()

if location and location.get("latitude") is not None:
    lat = location["latitude"]
    lon = location["longitude"]
    accuracy = location.get("accuracy")

    col1, col2, col3 = st.columns(3)
    col1.metric("Latitude", f"{lat:.6f}")
    col2.metric("Longitude", f"{lon:.6f}")
    col3.metric("Accuracy (m)", f"{accuracy:.1f}" if accuracy else "N/A")

    # Plot on built-in Streamlit map
    df = pd.DataFrame({"lat": [lat], "lon": [lon]})
    st.map(df, zoom=15)

    # Optional: Send coordinates to your PHP endpoint
    if st.button("Send Alert to Server"):
        php_url = "http://yourdomain.com/insert_and_reset.php"
        try:
            res = requests.get(php_url, params={"lat": lat, "lon": lon, "flag": "1"}, timeout=10)
            st.success(f"Server response: {res.text}")
        except requests.RequestException as e:
            st.error(f"Failed to send location: {e}")
else:
    st.info("Waiting for location permission or button click...")
