import streamlit as st
import pandas as pd

st.set_page_config(page_title="KRL Season 3", layout="wide")

st.title("🏎️ KRL Season 3")

# =========================
# CONFIGURE YOUR SHEET LINKS HERE 👇
# =========================
SHEET_LINKS = {
    "races": "https://docs.google.com/spreadsheets/d/1aZabVsHUUB8I87j59Hc4PR6bxQ4XBC0Rewiy82ZQT3I/export?format=csv&gid=0",
    "drivers": "https://docs.google.com/spreadsheets/d/1aZabVsHUUB8I87j59Hc4PR6bxQ4XBC0Rewiy82ZQT3I/export?format=csv&gid=367519380",
    "standings": "https://docs.google.com/spreadsheets/d/1aZabVsHUUB8I87j59Hc4PR6bxQ4XBC0Rewiy82ZQT3I/export?format=csv&gid=1427163493",
    "results": "https://docs.google.com/spreadsheets/d/1aZabVsHUUB8I87j59Hc4PR6bxQ4XBC0Rewiy82ZQT3I/export?format=csv&gid=1432730187",
    "general": "https://docs.google.com/spreadsheets/d/1aZabVsHUUB8I87j59Hc4PR6bxQ4XBC0Rewiy82ZQT3I/export?format=csv&gid=1433425898",
}



# =========================
# LOAD DATA
# =========================
@st.cache_data(ttl=600)
def load_data(url):
    try:
        return pd.read_csv(url)
    except Exception as e:
        st.error(f"❌ Could not load sheet: {e}")
        return pd.DataFrame()

data = {name: load_data(url) for name, url in SHEET_LINKS.items()}

# =========================
# UI - TABS
# =========================
tabs = st.tabs(["🏁 Races", "👨‍✈️ Drivers", "🏆 Standings", "📊 Results", "ℹ️ General Info"])

with tabs[0]:
    st.subheader("Upcoming Race Schedule with Flags")

    races_df = data.get("races", pd.DataFrame()).copy()

    if races_df.empty:
        st.warning("No race schedule data found.")
    else:
        # Create a new column 'flag_img' for inline HTML image
        def make_flag_html(url):
            if pd.notna(url) and url != "":
                return f'<img src="{url}" width="30">'
            return ""

        races_df['Country'] = races_df['flag_url'].apply(make_flag_html)

        # Columns to show
        display_cols = ['name', 'date', 'circuit', 'Country', 'status']

        # Build HTML table
        html_table = "<table style='border-collapse: collapse; width: 100%;'>"
        html_table += "<tr style='text-align: left; border-bottom: 1px solid #ddd;'>"
        for col in display_cols:
            html_table += f"<th style='padding: 5px'>{col}</th>"
        html_table += "</tr>"

        for _, row in races_df.iterrows():
            html_table += "<tr style='border-bottom: 1px solid #ddd;'>"
            for col in display_cols:
                value = row[col]
                html_table += f"<td style='padding: 5px'>{value}</td>"
            html_table += "</tr>"
        html_table += "</table>"

        st.markdown(html_table, unsafe_allow_html=True)


with tabs[1]:
    st.subheader("Drivers List")
    drivers_df = data.get("drivers", pd.DataFrame()).copy()

    if drivers_df.empty:
        st.warning("No driver data found.")
    else:
        # ✅ Update this list to change columns displayed
        display_cols = [ 'name', 'team', 'nationality']
        st.dataframe(drivers_df[display_cols])


with tabs[2]:
    st.subheader("League Standings")

    standings_df = data.get("standings", pd.DataFrame()).copy()
    drivers_df = data.get("drivers", pd.DataFrame()).copy()

    if standings_df.empty:
        st.warning("No standings data found.")
    else:
        # Ensure consistent types for joins
        for df, col in [(standings_df, 'driver_id'), (drivers_df, 'driver_id')]:
            if col in df.columns:
                df[col] = df[col].astype(str)

        # Join driver name
        if 'driver_id' in drivers_df.columns and 'name' in drivers_df.columns:
            merged = standings_df.merge(
                drivers_df[['driver_id', 'name']], on='driver_id', how='left'
            ).rename(columns={'name': 'driver_name'})
        else:
            merged = standings_df.copy()
            merged['driver_name'] = merged.get('driver_id', None)

        # Reorder columns: put driver_name first
        display_cols = ['position', 'driver_name']
        for c in merged.columns:
            if c not in display_cols:
                display_cols.append(c)

        # Sort by position if column exists
        if 'position' in merged.columns:
            try:
                merged = merged.sort_values(by='position')
            except Exception:
                pass

        st.dataframe(merged[display_cols].reset_index(drop=True))


with tabs[3]:
    st.subheader("Race Results")

    results_df = data.get("results", pd.DataFrame()).copy()
    races_df = data.get("races", pd.DataFrame()).copy()
    drivers_df = data.get("drivers", pd.DataFrame()).copy()

    if results_df.empty:
        st.warning("No results data found.")
    else:
        for df, col in [(results_df, 'race_id'), (races_df, 'race_id'),
                        (results_df, 'driver_id'), (drivers_df, 'driver_id')]:
            if col in df.columns:
                df[col] = df[col].astype(str)

        if 'race_id' in races_df.columns and 'name' in races_df.columns:
            merged = results_df.merge(races_df[['race_id','name']], on='race_id', how='left').rename(columns={'name':'race_name'})
        else:
            merged = results_df.copy()
            merged['race_name'] = merged.get('race_id', None)

        if 'driver_id' in drivers_df.columns and 'name' in drivers_df.columns:
            merged = merged.merge(drivers_df[['driver_id','name']], on='driver_id', how='left').rename(columns={'name':'driver_name'})
        else:
            merged['driver_name'] = merged.get('driver_id', None)

        # Race selector
        race_map = merged[['race_id','race_name']].drop_duplicates().reset_index(drop=True)
        race_options = race_map.apply(lambda r: f"{r['race_name']} ({r['race_id']})", axis=1).tolist()
        selected = st.selectbox("Select race", race_options, index=0)
        import re
        m = re.search(r"\((.*?)\)\s*$", selected)
        selected_race_id = m.group(1) if m else selected
        filtered = merged[merged['race_id']==str(selected_race_id)].copy()

        # ✅ Update this list to change columns displayed
        display_cols = ['race_name','driver_name','position','points','time']
        st.dataframe(filtered[display_cols].reset_index(drop=True))




with tabs[4]:
    st.subheader("General League Details")
    if not data["general"].empty:
        st.dataframe(data["general"])
    else:
        st.warning("No general info found.")

st.markdown("---")

