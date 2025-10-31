import streamlit as st
import pandas as pd
import geopandas as gpd
import folium
from folium import Element
from streamlit_folium import st_folium
from streamlit_folium import folium_static
import os
import matplotlib.pyplot as plt
import numpy as np
import re

# Helper for formatting values with units
def format_value_with_unit(value, unit):
    if (pd.isna(value) or 
        value is None or 
        str(value).strip() in ['', 'XX', 'N/A', 'nan', 'NaN', 'null', 'NULL', '#N/A', '-']):
        return "XX"
    
    try:
        if isinstance(value, (int, float)) and not pd.isna(value):
            return f"{value:.1f} {unit}".strip()
        else:
            str_val = str(value).strip()
            if str_val and str_val not in ['XX', 'N/A', 'nan', 'NaN', 'null', 'NULL', '#N/A', '-']:
                return f"{str_val} {unit}".strip() if unit else str_val
            else:
                return "XX"
    except:
        return "XX"

def is_valid_value(value):
    """Check if a value is valid (not N/A, blank, or other missing indicators)"""
    if pd.isna(value) or value is None:
        return False
    
    str_val = str(value).strip().lower()
    invalid_values = ['', 'xx', 'n/a', 'nan', 'null', '#n/a', '-', 'none', 'na']
    
    return str_val not in invalid_values

# Import the legend component for colors
try:
    from updated_legend_component import get_category_colors, get_ranking_color_gradient, get_ranking_order, get_combined_order
except ImportError:
    def get_category_colors(category):
        return {}
    def get_ranking_color_gradient():
        return {}
    def get_ranking_order():
        return ["Very High", "High", "Moderate", "Low", "Very Low", "No Data"]
    def get_combined_order():
        return []

# Set page configuration
st.set_page_config(
    page_title="IWMI Solar Suitability Dashboard",
    page_icon="IWMI_Logo.png",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Add professional IWMI styling
st.markdown("""
<style>
    /* Import IWMI Brand Fonts */
    @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Text:ital@0;1&family=Inter:wght@300;400;500;600;700&display=swap');

    /* IWMI Official Brand Colors */
    :root {
        --iwmi-dark-blue: #28537D;
        --iwmi-light-blue: #5088C6;
        --iwmi-sky-blue: #46BBD4;
        --iwmi-teal: #0297A6;
        --iwmi-green: #22AD7A;
        --iwmi-orange: #E86933;
        --iwmi-yellow: #DD9103;
        --iwmi-light-grey: #E8E7E7;
    }

    /* Eliminate all top gaps */
    html, body {
        margin: 0 !important;
        padding: 0 !important;
        overflow-x: hidden !important;
        max-width: 100vw !important;
    }

    /* Custom scrollbar - IWMI branded (vertical only) */
    ::-webkit-scrollbar {
        width: 12px;
        height: 0px;
    }

    ::-webkit-scrollbar-track {
        background: #E8E7E7;
    }

    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #0297A6 0%, #28537D 100%);
        border-radius: 6px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, #46BBD4 0%, #5088C6 100%);
    }

    /* Firefox scrollbar */
    * {
        scrollbar-width: thin;
        scrollbar-color: #0297A6 #E8E7E7;
    }

    /* Hide horizontal scrollbar completely */
    ::-webkit-scrollbar:horizontal {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
    }

    html, body, .stApp, [data-testid="stAppViewContainer"], .main, .block-container {
        overflow-x: hidden !important;
        max-width: 100% !important;
    }

    /* Prevent all elements from causing horizontal scroll */
    *:not(.header-image-container):not(.header-image-container img) {
        max-width: 100%;
    }

    .header-image-container {
        overflow-x: hidden !important;
        max-width: none !important;
    }

    .header-image-container img {
        max-width: 100vw !important;
    }

    /* Hide Streamlit branding and toolbar */
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    header {visibility: hidden !important;}
    .stDeployButton {display: none !important;}

    /* Remove toolbar gap */
    [data-testid="stToolbar"] {
        display: none !important;
    }

    [data-testid="stDecoration"] {
        display: none !important;
    }

    /* Force white background everywhere */
    .stApp {
        background-color: #FFFFFF !important;
        padding: 0 !important;
        margin: 0 !important;
        overflow-x: hidden !important;
        max-width: 100vw !important;
    }

    [data-testid="stAppViewContainer"] {
        background-color: #FFFFFF !important;
        padding-top: 0 !important;
        margin-top: 0 !important;
        padding-right: 0 !important;
        overflow-x: hidden !important;
    }

    [data-testid="stHeader"] {
        background-color: #FFFFFF !important;
        display: none !important;
    }

    section[data-testid="stSidebar"] {
        background-color: #F5F7FA !important;
    }

    /* Base app container */
    .main {
        background-color: #FFFFFF !important;
        padding-top: 0 !important;
        margin-top: 0 !important;
    }

    .main > div {
        padding: 0rem 2rem 2rem 2rem;
        margin-top: 0 !important;
        background-color: #FFFFFF !important;
        color: #1A202C;
        font-family: 'Inter', sans-serif;
    }

    /* Remove default Streamlit padding */
    .block-container {
        padding-top: 0rem !important;
        padding-bottom: 2rem;
        margin-top: -1rem !important;
        background-color: #FFFFFF !important;
    }

    /* Remove all gaps from first element */
    .block-container > div:first-child,
    .element-container:first-child {
        margin-top: -0.5rem !important;
        padding-top: 0 !important;
    }

    /* Header image outside container - full width edge-to-edge */
    .header-image-container {
        width: 100vw !important;
        position: relative;
        left: 50%;
        right: 50%;
        margin-left: -50vw !important;
        margin-right: -50vw !important;
        margin-top: 0 !important;
        margin-bottom: 0 !important;
        padding: 0 !important;
        overflow: hidden;
        line-height: 0 !important;
        font-size: 0 !important;
    }

    .header-image-container img {
        width: 100% !important;
        max-width: 100vw !important;
        max-height: 250px;
        object-fit: cover;
        object-position: center top;
        display: block;
        margin: 0 !important;
        padding: 0 !important;
        vertical-align: top !important;
    }

    /* Ensure parent of header has no gaps */
    .stMarkdown:has(.header-image-container) {
        margin: 0 !important;
        padding: 0 !important;
        line-height: 0 !important;
    }

    /* Dashboard title - IWMI branded */
    .dashboard-title {
        font-family: 'DM Serif Text', serif !important;
        font-size: 1.5rem !important;
        color: #28537D !important;
        text-align: center;
        margin-bottom: 0.5rem;
        font-weight: 400;
        padding: 0.75rem 1rem 0.5rem 1rem;
        border-bottom: 3px solid #46BBD4;
        line-height: 1.2 !important;
        background: transparent;
    }

    h1.dashboard-title {
        font-size: 1.5rem !important;
    }

    /* Ensure all h1 elements are visible */
    h1, .stMarkdown h1 {
        color: #28537D !important;
    }

    /* Clean up spacing after title */
    .element-container:has(.dashboard-title) {
        margin-bottom: 0 !important;
        padding-bottom: 0 !important;
    }

    .element-container:has(.dashboard-title) ~ .element-container:first-of-type {
        display: none !important;
    }

    div[data-testid="stVerticalBlock"] > div.element-container:has(.dashboard-title) + div {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
    }

    /* Filter section - IWMI branded */
    .filter-section {
        background: linear-gradient(135deg, rgba(70, 187, 212, 0.05) 0%, rgba(80, 136, 198, 0.05) 100%);
        padding: 1.5rem;
        border-radius: 12px;
        margin-top: 1rem;
        margin-bottom: 2rem;
        box-shadow: 0 2px 8px rgba(40, 83, 125, 0.1);
        border: 1px solid var(--iwmi-light-grey);
    }

    /* Section headers - IWMI branded */
    .section-header {
        color: var(--iwmi-teal);
        font-size: 1.1rem;
        font-weight: 600;
        margin-bottom: 0.75rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid var(--iwmi-teal);
        font-family: 'DM Serif Text', serif;
    }

    /* Status boxes - IWMI colors */
    .status-box {
        padding: 0.8rem;
        border-radius: 8px;
        margin-bottom: 0.5rem;
        text-align: center;
        color: white;
        font-weight: 500;
        box-shadow: 0 2px 4px rgba(0,0,0,0.15);
    }

    .status-box.very-high {
        background: linear-gradient(135deg, #0D47A1 0%, var(--iwmi-dark-blue) 100%);
    }

    .status-box.high {
        background: linear-gradient(135deg, var(--iwmi-light-blue) 0%, var(--iwmi-sky-blue) 100%);
    }

    .status-box.moderate {
        background: linear-gradient(135deg, var(--iwmi-yellow) 0%, var(--iwmi-orange) 100%);
    }

    .status-box.low {
        background: linear-gradient(135deg, var(--iwmi-orange) 0%, #FF5722 100%);
    }

    .status-box.very-low {
        background: linear-gradient(135deg, #FF5722 0%, #FF1744 100%);
    }

    .status-box.no-data {
        background-color: #9E9E9E;
    }

    /* Metric containers - IWMI branded */
    .metric-container {
        background-color: #FFFFFF;
        padding: 0.9rem;
        border-radius: 8px;
        margin-bottom: 0.6rem;
        box-shadow: 0 1px 3px rgba(40, 83, 125, 0.1);
        border: 1px solid var(--iwmi-light-grey);
        transition: all 0.3s ease;
    }

    .metric-container:hover {
        box-shadow: 0 4px 8px rgba(40, 83, 125, 0.15);
        border-color: var(--iwmi-sky-blue);
    }

    /* Metric text styling */
    .metric-name {
        color: #4A5568;
        font-size: 0.875rem;
        font-weight: 500;
        display: block;
        margin-bottom: 0.4rem;
        font-family: 'Inter', sans-serif;
    }

    .metric-value {
        color: var(--iwmi-dark-blue);
        font-weight: 600;
        font-size: 1rem;
        display: block;
        text-align: left;
    }

    /* Text boxes - IWMI branded */
    .text-box {
        background: linear-gradient(135deg, rgba(70, 187, 212, 0.05) 0%, rgba(255, 255, 255, 1) 100%);
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        border-left: 4px solid var(--iwmi-teal);
        color: #1A202C;
        box-shadow: 0 2px 4px rgba(40, 83, 125, 0.08);
        line-height: 1.6;
    }

    /* Streamlit selectbox styling */
    .stSelectbox label {
        color: #28537D !important;
        font-weight: 600;
        font-family: 'Inter', sans-serif;
    }

    .stSelectbox > div > div {
        background-color: #FFFFFF !important;
        border-color: #E8E7E7 !important;
        border-radius: 8px;
        color: #28537D !important;
    }

    .stSelectbox > div > div:focus-within,
    .stSelectbox > div > div:focus,
    .stSelectbox > div > div:active {
        border-color: #46BBD4 !important;
        box-shadow: 0 0 0 1px #46BBD4 !important;
        background-color: #FFFFFF !important;
    }

    /* Remove dark teal from dropdown button on click */
    [data-baseweb="select"],
    [data-baseweb="select"] > div,
    [data-baseweb="select"] > div:focus,
    [data-baseweb="select"] > div:active,
    [data-baseweb="select"] div[role="button"],
    [data-baseweb="select"] div[role="button"]:focus,
    [data-baseweb="select"] div[role="button"]:active,
    div[role="button"]:focus,
    div[role="button"]:active {
        background-color: #FFFFFF !important;
        border-color: #46BBD4 !important;
    }

    /* Override Streamlit's default dark background on click */
    .stSelectbox [data-baseweb="select"] [data-baseweb="input"],
    .stSelectbox [data-baseweb="select"] input {
        background-color: #FFFFFF !important;
    }

    /* Remove any dark overlay */
    [data-baseweb="select"]::before,
    [data-baseweb="select"]::after {
        display: none !important;
    }

    /* Dropdown text color and ALL inner elements */
    .stSelectbox select,
    .stSelectbox input,
    [data-baseweb="select"] > div,
    [data-baseweb="select"] * {
        color: #28537D !important;
        background-color: #FFFFFF !important;
    }

    /* Force white background on all nested divs */
    .stSelectbox div,
    .stSelectbox [data-baseweb="select"] div {
        background-color: #FFFFFF !important;
    }

    /* Dropdown menu container */
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    div[role="presentation"] {
        background-color: #FFFFFF !important;
    }

    /* All dropdown options - base state */
    [role="option"],
    li[role="option"],
    [data-baseweb="menu"] > ul > li,
    div[data-baseweb="select"] li {
        color: #28537D !important;
        background-color: #FFFFFF !important;
    }

    /* Dropdown hover states - multiple selectors for maximum coverage */
    [role="option"]:hover,
    li[role="option"]:hover,
    [data-baseweb="menu"] [role="option"]:hover,
    [data-baseweb="menu"] > ul > li:hover,
    div[data-baseweb="select"] li:hover,
    ul[role="listbox"] li:hover,
    div[role="button"] + div li:hover {
        background-color: #E6F7FA !important;
        color: #28537D !important;
    }

    /* Selected option */
    [aria-selected="true"][role="option"],
    li[aria-selected="true"] {
        background-color: rgba(70, 187, 212, 0.2) !important;
        color: #28537D !important;
    }

    /* Override any remaining default dark backgrounds */
    .stSelectbox div[data-baseweb="select"] *,
    [data-baseweb="menu"] * {
        color: #28537D !important;
    }

    [data-baseweb="menu"] ul li:hover {
        background-color: #E6F7FA !important;
    }

    /* Remove empty space around elements */
    .stMarkdown {
        margin: 0;
        padding: 0;
    }

    /* Fix map iframe gaps */
    iframe {
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        border-radius: 8px !important;
        display: block !important;
        background-color: #FFFFFF !important;
    }

    /* Remove gaps around folium maps */
    div[data-testid="stIFrame"],
    .stIFrame,
    div[data-testid="stIFrame"] > div,
    .element-container:has(iframe) {
        margin: 0 !important;
        padding: 0 !important;
        background-color: #FFFFFF !important;
        overflow: hidden !important;
    }

    /* Target the specific iframe container that shows black */
    .element-container iframe + div,
    div[style*="overflow"] {
        background-color: #FFFFFF !important;
    }

    /* Ensure no black gaps in map container */
    .element-container iframe {
        vertical-align: top !important;
    }

    /* Remove gap below Leaflet attribution */
    .leaflet-container,
    .leaflet-control-container,
    .leaflet-bottom,
    .leaflet-control-attribution {
        margin: 0 !important;
        padding: 0 !important;
        line-height: 1 !important;
    }

    /* Fix Leaflet map background */
    .leaflet-container {
        background-color: #FFFFFF !important;
    }

    /* Column styling */
    [data-testid="column"] {
        padding: 0 0.5rem;
    }

    /* Improve overall typography */
    p, div, span {
        font-family: 'Inter', sans-serif;
        color: #1A202C !important;
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: 'DM Serif Text', serif;
        color: #28537D !important;
    }

    /* Fix Streamlit default text colors */
    .stMarkdown, .stMarkdown p, .stMarkdown div {
        color: #1A202C !important;
    }

    /* Ensure labels are visible */
    label, .stSelectbox label, div[data-baseweb="select"] {
        color: #28537D !important;
    }
</style>
""", unsafe_allow_html=True)

# Cache data loading
@st.cache_data(ttl=3600)
def load_shapefile(file_path):
    if file_path is None or not os.path.exists(file_path):
        return None
        
    try:
        # Check if all required shapefile components exist
        base_path = file_path.replace('.shp', '')
        required_files = ['.shp', '.shx', '.dbf']
        missing_files = []
        
        for ext in required_files:
            if not os.path.exists(base_path + ext):
                missing_files.append(base_path + ext)
        
        if missing_files:
            st.warning(f"Missing shapefile components: {', '.join(missing_files)}")
            return None
        
        # Set GDAL environment variable to restore missing .shx files if possible
        import geopandas as gpd
        import os as gdal_os
        gdal_os.environ['SHAPE_RESTORE_SHX'] = 'YES'
        
        gdf = gpd.read_file(file_path)
        
        # Simplify geometry for better performance if dataset is large
        if len(gdf) > 100:
            gdf.geometry = gdf.geometry.simplify(0.001, preserve_topology=False)
        
        return gdf
        
    except Exception as e:
        st.error(f"Error loading shapefile {file_path}: {e}")
        return None

@st.cache_data(ttl=3600)
def load_text_data():
    try:
        return pd.read_csv('district_text_data.csv')
    except:
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def get_district_data_cached(gdf_hash, state_name, district_name):
    """Cached version of district data lookup"""
    gdf = st.session_state.get('gdf', None)
    if gdf is None:
        return None
    
    # Try exact match first
    district_data = gdf[
        (gdf["NAME_1"] == state_name) & 
        (gdf["NAME_2"] == district_name)
    ]
    
    # If no exact match, try case-insensitive match
    if len(district_data) == 0:
        district_data = gdf[
            (gdf["NAME_1"].str.lower() == state_name.lower()) & 
            (gdf["NAME_2"].str.lower() == district_name.lower())
        ]
    
    # If still no match, try partial match
    if len(district_data) == 0:
        district_data = gdf[
            (gdf["NAME_1"].str.contains(state_name, case=False, na=False)) & 
            (gdf["NAME_2"].str.contains(district_name, case=False, na=False))
        ]
    
    if len(district_data) == 0:
        return None
    
    return district_data.iloc[0]

@st.cache_data(ttl=3600)
def get_text_data_cached(text_data_hash, district_name):
    """Cached version of text data lookup"""
    text_data = st.session_state.get('text_data', pd.DataFrame())
    if text_data.empty:
        return {}
    
    district_text = text_data[text_data['District'] == district_name]
    if len(district_text) > 0:
        return district_text.iloc[0].to_dict()
    return {}

# Parameter mappings for National/State level (exact column names from shapefile)
NATIONAL_PARAMETER_MAPPING = {
    "Solar Irradiance": "2Solar_Irr",
    "Cropping Intensity(%)": "2CropInten", 
    "Irrigation Intensity (%)": "2IrriInten",
    "IWU (% of CWU)": "2IWU_CWU",
    "Elect(%)": "2Elect",
    "GW_dev_stage (%)": "2GW_dev",
    "Surface water area (km2)-%": "2SWArea",
    "Cultivated land (%)": "2Cul-Land",
    "Electricity Subsidy": "2El.Subsid",  # Fixed: exact name from shapefile
    "GW share irr (% of IWU)": "2GW_share",
    "WL (m)": "2WL_m",
    "Small& Marginal % Holdings": "2S_M_Holds"
}

# Parameter mappings for District level (exact column names from shapefile)
DISTRICT_PARAMETER_MAPPING = {
    "Cultivated land (%)": "1Cult_land",  # Fixed: was 1Cult_land1
    "Cropping Intensity(%)": "1Crop_Int",
    "Irrigation Coverage (%)": "1Irrig_Int",  # Fixed: was 1Irrig_Inte
    "Irrigation Water Requirement (% of CWU)": "1IWU",
    "GW irrigation (%)": "1GW_Irr_Sh",
    "GW development (%)": "1GW_Dev",
    "SW bodies (#)": "1no_of_SWB",
    "SW bodies (% of district area)": "1SW_body",
    "Electric pumps (%)": "1ElectPtg",
    "Diesel pumps (%)": "1DieselPtg",
    "Electricity Tariff (paisa/kWH)": "1el_Tariff",
    "Small& Marginal Holdings (%)": "1S_M_Hold",
    "Avg. farmer area (ha)": "1ALLGrps",
    "Avg. number of parcels": "1ALLGrpsNo",
    "DISCOM Name": "1DISCOMNam",
    "DISCOM Rating": "1DISCOMRat",
    "Feeder segregation": "1Feederseg"
}

categories = {
    "Adapt": "Adaptation",
    "Mitigate": "Mitigation", 
    "Replace": "GW Sustainability",
    "General_SI": "Combined"
}

def get_status_class(status):
    """Get CSS class for status based on ranking"""
    if status in ['Very High']:
        return 'very-high'
    elif status in ['High']:
        return 'high'
    elif status in ['Moderate']:
        return 'moderate'
    elif status in ['Low']:
        return 'low'
    elif status in ['Very Low']:
        return 'very-low'
    else:
        return 'no-data'

def calculate_statistics(gdf, category):
    if category not in gdf.columns:
        return None
    
    stats = {}
    # Filter out invalid values before calculating statistics
    valid_data = gdf[gdf[category].apply(is_valid_value)]
    
    if len(valid_data) == 0:
        return None
    
    if valid_data[category].dtype == 'object':
        value_counts = valid_data[category].value_counts()
        total = len(valid_data)  # Use valid data count, not all data
        
        stats['counts'] = {}
        for value, count in value_counts.items():
            if is_valid_value(value):
                percentage = (count / total) * 100
                stats['counts'][value] = {
                    'count': int(count),
                    'percentage': round(percentage, 2)
                }
    return stats

def get_district_details(gdf, state_name, district_name):
    """Get detailed information for a specific district with better matching"""
    if state_name == "All States" or district_name == "All Districts":
        return None
    
    # Try exact match first
    district_data = gdf[
        (gdf["NAME_1"] == state_name) & 
        (gdf["NAME_2"] == district_name)
    ]
    
    # If no exact match, try case-insensitive match
    if len(district_data) == 0:
        district_data = gdf[
            (gdf["NAME_1"].str.lower() == state_name.lower()) & 
            (gdf["NAME_2"].str.lower() == district_name.lower())
        ]
    
    # If still no match, try partial match
    if len(district_data) == 0:
        district_data = gdf[
            (gdf["NAME_1"].str.contains(state_name, case=False, na=False)) & 
            (gdf["NAME_2"].str.contains(district_name, case=False, na=False))
        ]
    
    if len(district_data) == 0:
        st.warning(f"No data found for {district_name}, {state_name}")
        return None
    
    return district_data.iloc[0]

def render_district_dashboard(district_data, selected_category, district_text_dict):
    """Render detailed district-level dashboard with all categories side by side"""
    
    # Get district info
    district_name = district_data.get('NAME_2', 'Unknown District')
    state_name = district_data.get('NAME_1', 'Unknown State')
    
    # Add Text-Model as a full-width horizontal box ABOVE the columns
    model_text = district_text_dict.get('Text-Model', '')
    if is_valid_value(model_text):
        st.markdown('<div class="section-header">Recommended Model</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="text-box" style="margin-bottom: 1rem;">
            <div style="font-size: 0.9rem; text-align: center; font-weight: 500;">{model_text}</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Create layout with all sections side by side
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    # COLUMN 1: District Information
    with col1:
        st.markdown('<div class="section-header">District</div>', unsafe_allow_html=True)
        
        # Simplified map rendering - only if geometry data is available
        gdf = st.session_state.get('gdf', None)
        
        if gdf is not None:
            try:
                district_gdf = gdf[(gdf['NAME_1'] == state_name) & (gdf['NAME_2'] == district_name)]
                
                if not district_gdf.empty:
                    # Use bounds for quick centering instead of complex centroid calculation
                    bounds = district_gdf.geometry.bounds.iloc[0]
                    center_lat = (bounds['miny'] + bounds['maxy']) / 2
                    center_lon = (bounds['minx'] + bounds['maxx']) / 2
                    
                    # Create simplified map
                    m = folium.Map(
                        location=[center_lat, center_lon],
                        zoom_start=11,
                        tiles="CartoDB positron",
                        width='100%',
                        height='300px',  # Increased height for better visibility
                        attr='Map data &copy; OpenStreetMap contributors'
                    )

                    # Add custom CSS to remove gaps
                    custom_css = """
                    <style>
                        html, body {
                            margin: 0 !important;
                            padding: 0 !important;
                            background: #FFFFFF !important;
                            overflow: hidden !important;
                        }
                        .leaflet-container {
                            background: #FFFFFF !important;
                        }
                        .leaflet-control-attribution {
                            margin: 0 !important;
                            padding: 2px 5px !important;
                            font-size: 10px !important;
                            line-height: 1 !important;
                            background: rgba(255,255,255,0.8) !important;
                        }
                        .leaflet-bottom {
                            margin-bottom: 0 !important;
                            padding-bottom: 0 !important;
                        }
                    </style>
                    """
                    m.get_root().html.add_child(Element(custom_css))
                    
                    # Add only district boundary - skip state boundary for speed
                    district_gdf_wgs84 = district_gdf.to_crs(epsg=4326)
                    folium.GeoJson(
                        district_gdf_wgs84,
                        style_function=lambda x: {
                            'fillColor': '#0297A6',
                            'color': '#28537D',
                            'weight': 2,
                            'fillOpacity': 0.25
                        }
                    ).add_to(m)
                    
                    # Fit bounds to show the full district
                    district_bounds = district_gdf_wgs84.geometry.bounds.iloc[0]
                    southwest = [district_bounds['miny'], district_bounds['minx']]
                    northeast = [district_bounds['maxy'], district_bounds['maxx']]
                    m.fit_bounds([southwest, northeast], padding=[10, 10])
                    
                    # Use st_folium with minimal options for speed
                    st_folium(m, height=305, width=None, returned_objects=[])
                else:
                    st.info("District map not available")
            except Exception as e:
                st.info("Map loading skipped for speed")
        else:
            st.info("Map data not loaded")
        
        # Status boxes for all three categories
        for objective, label in [
            ('Adapt', 'Adaptation'),
            ('Mitigate', 'Mitigation'),
            ('Replace', 'GW Sustainability')
        ]:
            status = district_data.get(objective, 'No Data')
            status_class = get_status_class(status)
            st.markdown(f"""
            <div class="status-box {status_class}">
                <div style="font-size: 0.8rem;">{label}: {status}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # District and state info
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-name">District</div>
            <div class="metric-value">{district_name}</div>
        </div>
        <div class="metric-container">
            <div class="metric-name">State</div>
            <div class="metric-value">{state_name}</div>
        </div>
        """, unsafe_allow_html=True)
    
    # COLUMN 2: Crop Information
    with col2:
        st.markdown('<div class="section-header">Crop</div>', unsafe_allow_html=True)
        crop_params = [
            ("1Crop_Int", "Cropping intensity", "%"),
            ("1Cult_land", "Cultivated land", "%"),
            ("1IWU", "Irrigation water req.", "% of CWU")
        ]
        for param_col, param_name, unit in crop_params:
            value = district_data.get(param_col, 'XX')
            display_value = format_value_with_unit(value, unit)
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-name">{param_name}</div>
                <div class="metric-value">{display_value}</div>
            </div>
            """, unsafe_allow_html=True)
        
        crop_text = district_text_dict.get('Text-Crop', '')
        if is_valid_value(crop_text):
            st.markdown(f"""
            <div class="text-box">
                <div style="font-size: 0.8rem;">{crop_text}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # COLUMN 3: Water Information
    with col3:
        st.markdown('<div class="section-header">Water</div>', unsafe_allow_html=True)
        water_params = [
            ("1Irrig_Int", "Irrigation coverage", "%"),
            ("1GW_Dev", "GW development", "%"),
            ("1GW_Irr_Sh", "GW irrigation", "%"),
            ("1SW_body", "SW bodies area", "% of district")
        ]
        for param_col, param_name, unit in water_params:
            value = district_data.get(param_col, 'XX')
            display_value = format_value_with_unit(value, unit)
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-name">{param_name}</div>
                <div class="metric-value">{display_value}</div>
            </div>
            """, unsafe_allow_html=True)
        
        water_text = district_text_dict.get('Text-Water', '')
        if is_valid_value(water_text):
            st.markdown(f"""
            <div class="text-box">
                <div style="font-size: 0.8rem;">{water_text}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # COLUMN 4: Energy Information
    with col4:
        st.markdown('<div class="section-header">Energy</div>', unsafe_allow_html=True)
        energy_params = [
            ("1ElectPtg", "Electric pumps", "%"),
            ("1DieselPtg", "Diesel pumps", "%"),
            ("1el_Tariff", "Electricity tariff", "paisa/kWH")
        ]
        for param_col, param_name, unit in energy_params:
            value = district_data.get(param_col, 'XX')
            display_value = format_value_with_unit(value, unit)
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-name">{param_name}</div>
                <div class="metric-value">{display_value}</div>
            </div>
            """, unsafe_allow_html=True)
        
        energy_text = district_text_dict.get('Text-Energy', '')
        if is_valid_value(energy_text):
            st.markdown(f"""
            <div class="text-box">
                <div style="font-size: 0.8rem;">{energy_text}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # COLUMN 5: Utility Information
    with col5:
        st.markdown('<div class="section-header">Utility</div>', unsafe_allow_html=True)
        utility_params = [
            ("1DISCOMNam", "DISCOM", ""),
            ("1DISCOMRat", "DISCOM rating", ""),
            ("1Feederseg", "Feeder segregation", "")
        ]
        for param_col, param_name, unit in utility_params:
            value = district_data.get(param_col, 'N/A')
            # Better handling for utility data which might have longer text values
            if is_valid_value(value):
                display_value = extract_discom_acronym(value)
            else:
                display_value = 'N/A'
            
            st.markdown(f"""
            <div class="metric-container">
                <span class="metric-name">{param_name}</span>
                <span class="metric-value">{display_value}</span>
            </div>
            """, unsafe_allow_html=True)
        
        utility_text = district_text_dict.get('Text-Utilty', '')
        if is_valid_value(utility_text):
            st.markdown(f"""
            <div class="text-box">
                <div style="font-size: 0.8rem;">{utility_text}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # COLUMN 6: Farmer Information
    with col6:
        st.markdown('<div class="section-header">Farmer</div>', unsafe_allow_html=True)
        farmer_params = [
            ("1S_M_Hold", "Small & Marginal", "%"),
            ("1ALLGrps", "Average area", "ha"),
            ("1ALLGrpsNo", "Number of parcels", "")
        ]
        for param_col, param_name, unit in farmer_params:
            value = district_data.get(param_col, 'XX')
            display_value = format_value_with_unit(value, unit)
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-name">{param_name}</div>
                <div class="metric-value">{display_value}</div>
            </div>
            """, unsafe_allow_html=True)
        
        farmer_text = district_text_dict.get('Text-Farmer', '')
        if is_valid_value(farmer_text):
            st.markdown(f"""
            <div class="text-box">
                <div style="font-size: 0.8rem;">{farmer_text}</div>
            </div>
            """, unsafe_allow_html=True)

def get_parameter_values(gdf, selected_state, selected_district, param_mapping):
    filtered_data = gdf.copy()
    
    if selected_state != "All States":
        filtered_data = filtered_data[filtered_data["NAME_1"] == selected_state]
    
    if selected_district != "All Districts":
        filtered_data = filtered_data[filtered_data["NAME_2"] == selected_district]
    
    parameter_values = {}
    for param_name, column_name in param_mapping.items():
        if column_name in filtered_data.columns:
            # Filter out invalid values first, then calculate
            valid_mask = filtered_data[column_name].apply(is_valid_value)
            valid_data = filtered_data[column_name][valid_mask]
            
            if len(valid_data) > 0:
                # Try to convert to numeric and calculate mean
                try:
                    numeric_data = pd.to_numeric(valid_data, errors='coerce')
                    numeric_data = numeric_data.dropna()  # Remove any conversion failures
                    
                    if len(numeric_data) > 0:
                        mean_val = numeric_data.mean()
                        parameter_values[param_name] = f"{mean_val:.2f}"
                    else:
                        # If no numeric data, use mode of valid categorical data
                        mode_val = valid_data.mode()
                        parameter_values[param_name] = str(mode_val.iloc[0]) if len(mode_val) > 0 else "N/A"
                except:
                    # Fallback to mode for categorical data
                    mode_val = valid_data.mode()
                    parameter_values[param_name] = str(mode_val.iloc[0]) if len(mode_val) > 0 else "N/A"
            else:
                parameter_values[param_name] = "N/A"
        else:
            parameter_values[param_name] = "N/A"
    
    return parameter_values

def render_national_state_dashboard(filtered_gdf, selected_category, selected_state, gdf_hash):
    """Render the national/state level dashboard with caching"""
    
    # Main content - 3 columns layout
    map_col, stats_col, params_col = st.columns([2, 1, 1])
    
    # MAP COLUMN
    with map_col:
        st.markdown('<div class="section-header">Solar Suitability Map</div>', unsafe_allow_html=True)
        
        if not filtered_gdf.empty:
            # Use cached map data preparation
            map_data = get_map_data_cached(gdf_hash, selected_state)
            
            if map_data:
                # Create map with cached data
                m = folium.Map(
                    location=map_data['center'],
                    zoom_start=map_data['zoom'],
                    tiles="CartoDB positron",
                    attr='Map data &copy; OpenStreetMap contributors'
                )

                # Add custom CSS to remove gaps
                custom_css = """
                <style>
                    .leaflet-container {
                        background: #FFFFFF !important;
                    }
                    .leaflet-control-attribution {
                        margin: 0 !important;
                        padding: 2px 5px !important;
                        font-size: 10px !important;
                        line-height: 1 !important;
                        background: rgba(255,255,255,0.8) !important;
                    }
                    html, body {
                        margin: 0 !important;
                        padding: 0 !important;
                        background: #FFFFFF !important;
                        overflow: hidden !important;
                    }
                    .leaflet-bottom {
                        margin-bottom: 0 !important;
                        padding-bottom: 0 !important;
                    }
                </style>
                """
                m.get_root().html.add_child(Element(custom_css))
                
                # Get colors for styling
                category_colors = get_category_colors(selected_category)
                ranking_colors = get_ranking_color_gradient()
                
                def style_function(feature):
                    if selected_category in feature['properties'] and feature['properties'][selected_category] is not None:
                        category_value = str(feature['properties'][selected_category])
                        
                        if category_value in category_colors:
                            color = category_colors[category_value]
                        elif category_value in ranking_colors:
                            color = ranking_colors[category_value]
                        else:
                            color = '#757575'  # Grey for unknown values
                        
                        return {'fillColor': color, 'color': 'black', 'weight': 1, 'fillOpacity': 0.7}
                    else:
                        return {'fillColor': '#757575', 'color': 'black', 'weight': 1, 'fillOpacity': 0.7}
                
                # Add data to map with styling FIRST (bottom layer)
                folium.GeoJson(map_data['geometry'], style_function=style_function).add_to(m)
                
                # Add cached state boundary overlay with IWMI Teal boundaries ON TOP
                state_boundary_data = get_state_boundary_cached()
                if state_boundary_data is not None:
                    folium.GeoJson(
                        state_boundary_data,
                        style_function=lambda x: {
                            'fillColor': 'transparent',
                            'color': '#0297A6',
                            'weight': 2 if selected_state == "All States" else 1,
                            'fillOpacity': 0,
                            'opacity': 0.8
                        }
                    ).add_to(m)
                
                st_folium(m, height=400, width=None, returned_objects=[])
            else:
                st.warning("Map could not be generated.")
        else:
            st.warning("No data available for selected filters.")
    
    # STATISTICS COLUMN
    with stats_col:
        st.markdown('<div class="section-header">Legend</div>', unsafe_allow_html=True)
        
        # Use cached statistics calculation
        stats = calculate_statistics_cached(gdf_hash, selected_state, "All Districts", selected_category)
        
        if stats and 'counts' in stats:
            levels = list(stats['counts'].keys())
            percentages = [stats['counts'][level]['percentage'] for level in levels]
            
            # Show distribution with updated colors and proper ordering
            category_colors = get_category_colors(selected_category)
            ranking_colors = get_ranking_color_gradient()
            
            # Sort levels based on category type
            if selected_category == "General_SI":
                # Use combined order for General_SI category
                combined_order = get_combined_order()
                ordered_levels = [level for level in combined_order if level in levels]
                # Add any levels not in the predefined order at the end
                ordered_levels.extend([level for level in levels if level not in combined_order])
            else:
                # Use ranking order for other categories (Very High to Very Low)
                ranking_order = get_ranking_order()
                ordered_levels = [level for level in ranking_order if level in levels]
                # Add any levels not in the predefined order at the end
                ordered_levels.extend([level for level in levels if level not in ranking_order])
            
            for level in ordered_levels:
                percentage = stats['counts'][level]['percentage']
                
                if level in category_colors:
                    color = category_colors[level]
                elif level in ranking_colors:
                    color = ranking_colors[level]
                else:
                    color = '#757575'  # Grey for unknown values
                
                display_name = level[:25] + "..." if len(level) > 25 else level
                
                st.markdown(f"""
                <div class="metric-container">
                    <span class="metric-name">
                        <span style="display: inline-block; width: 10px; height: 10px; background-color: {color}; margin-right: 6px; border-radius: 2px;"></span>
                        {display_name}
                    </span>
                    <span class="metric-value">{percentage:.1f}%</span>
                </div>
                """, unsafe_allow_html=True)
            
            # Compact pie chart - only create if reasonable number of categories
            if len(ordered_levels) <= 6:
                try:
                    fig, ax = plt.subplots(figsize=(3.5, 3.5))
                    pie_colors = []
                    pie_percentages = []
                    for level in ordered_levels:
                        pie_percentages.append(stats['counts'][level]['percentage'])
                        if level in category_colors:
                            pie_colors.append(category_colors[level])
                        elif level in ranking_colors:
                            pie_colors.append(ranking_colors[level])
                        else:
                            pie_colors.append('#757575')
                    
                    wedges, texts, autotexts = ax.pie(
                        pie_percentages,
                        colors=pie_colors,
                        autopct='%1.1f%%',
                        startangle=90,
                        textprops={'fontsize': 8}
                    )
                    fig.patch.set_facecolor('#FFFFFF')
                    ax.set_facecolor('#FFFFFF')
                    for autotext in autotexts:
                        autotext.set_color('white')
                        autotext.set_fontweight('bold')
                        autotext.set_fontsize(8)
                    for text in texts:
                        text.set_fontsize(0)  # Hide labels to save space
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close()
                except Exception as chart_error:
                    st.write("Chart could not be rendered")
        else:
            st.markdown('<div class="metric-container"><span class="metric-name">No statistics available</span></div>', unsafe_allow_html=True)
    
    # PARAMETERS COLUMN  
    with params_col:
        st.markdown('<div class="section-header">Key Parameters</div>', unsafe_allow_html=True)
        
        # Use cached parameter calculation
        param_mapping_str = str(NATIONAL_PARAMETER_MAPPING)
        parameter_values = get_parameter_values_cached(gdf_hash, selected_state, "All Districts", param_mapping_str)
        
        for param_name, value in parameter_values.items():
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-name">{param_name}</div>
                <div class="metric-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)

@st.cache_data(ttl=3600)
def calculate_statistics_cached(gdf_hash, selected_state, selected_district, category):
    """Cached version of statistics calculation"""
    gdf = st.session_state.get('gdf', None)
    if gdf is None or category not in gdf.columns:
        return None
    
    # Apply filters
    filtered_data = gdf.copy()
    if selected_state != "All States":
        filtered_data = filtered_data[filtered_data["NAME_1"] == selected_state]
    if selected_district != "All Districts":
        filtered_data = filtered_data[filtered_data["NAME_2"] == selected_district]
    
    stats = {}
    # Filter out invalid values before calculating statistics
    valid_data = filtered_data[filtered_data[category].apply(is_valid_value)]
    
    if len(valid_data) == 0:
        return None
    
    if valid_data[category].dtype == 'object':
        value_counts = valid_data[category].value_counts()
        total = len(valid_data)  # Use valid data count, not all data
        
        stats['counts'] = {}
        for value, count in value_counts.items():
            if is_valid_value(value):
                percentage = (count / total) * 100
                stats['counts'][value] = {
                    'count': int(count),
                    'percentage': round(percentage, 2)
                }
    return stats

@st.cache_data(ttl=3600)
def get_parameter_values_cached(gdf_hash, selected_state, selected_district, param_mapping_str):
    """Cached version of parameter values calculation"""
    gdf = st.session_state.get('gdf', None)
    if gdf is None:
        return {}
    
    # Reconstruct param_mapping from string (since dicts aren't hashable)
    param_mapping = eval(param_mapping_str)
    
    filtered_data = gdf.copy()
    if selected_state != "All States":
        filtered_data = filtered_data[filtered_data["NAME_1"] == selected_state]
    if selected_district != "All Districts":
        filtered_data = filtered_data[filtered_data["NAME_2"] == selected_district]
    
    parameter_values = {}
    for param_name, column_name in param_mapping.items():
        if column_name in filtered_data.columns:
            # Filter out invalid values first, then calculate
            valid_mask = filtered_data[column_name].apply(is_valid_value)
            valid_data = filtered_data[column_name][valid_mask]
            
            if len(valid_data) > 0:
                # Try to convert to numeric and calculate mean
                try:
                    numeric_data = pd.to_numeric(valid_data, errors='coerce')
                    numeric_data = numeric_data.dropna()  # Remove any conversion failures
                    
                    if len(numeric_data) > 0:
                        mean_val = numeric_data.mean()
                        parameter_values[param_name] = f"{mean_val:.2f}"
                    else:
                        # If no numeric data, use mode of valid categorical data
                        mode_val = valid_data.mode()
                        parameter_values[param_name] = str(mode_val.iloc[0]) if len(mode_val) > 0 else "N/A"
                except:
                    # Fallback to mode for categorical data
                    mode_val = valid_data.mode()
                    parameter_values[param_name] = str(mode_val.iloc[0]) if len(mode_val) > 0 else "N/A"
            else:
                parameter_values[param_name] = "N/A"
        else:
            parameter_values[param_name] = "N/A"
    
    return parameter_values

@st.cache_data(ttl=3600)
def get_state_boundary_cached():
    """Cache the state boundary processing"""
    state_boundary_gdf = st.session_state.get('state_boundary_gdf', None)
    if state_boundary_gdf is not None:
        try:
            # Convert to WGS84 and simplify geometry for performance
            state_boundary_wgs = state_boundary_gdf.to_crs(epsg=4326)
            # Simplify geometry for faster rendering
            state_boundary_wgs.geometry = state_boundary_wgs.geometry.simplify(0.01, preserve_topology=False)
            return state_boundary_wgs.__geo_interface__
        except:
            return None
    return None

@st.cache_data(ttl=3600)
def get_map_data_cached(gdf_hash, selected_state):
    """Cache only the map data preparation, not the folium object"""
    gdf = st.session_state.get('gdf', None)
    if gdf is None:
        return None
    
    # Apply state filter
    filtered_gdf = gdf.copy()
    if selected_state != "All States":
        filtered_gdf = filtered_gdf[filtered_gdf["NAME_1"] == selected_state]
    
    if filtered_gdf.empty:
        return None
    
    # Quick bounds calculation
    try:
        bounds = filtered_gdf.geometry.total_bounds
        center_lat = (bounds[1] + bounds[3]) / 2
        center_lon = (bounds[0] + bounds[2]) / 2

        # Adjust center for All States to show entire India including Kashmir
        if selected_state == "All States":
            center_lat = center_lat + 1.5  # Shift north to show Kashmir

        # Determine zoom level based on area
        lat_diff = bounds[3] - bounds[1]
        lon_diff = bounds[2] - bounds[0]

        if selected_state == "All States":
            zoom_level = 4
        elif lat_diff > 8 or lon_diff > 8:
            zoom_level = 6
        elif lat_diff > 3 or lon_diff > 3:
            zoom_level = 7
        else:
            zoom_level = 8
            
    except:
        center_lat, center_lon = 20.5937, 78.9629
        zoom_level = 4
    
    # Simplify geometry for faster rendering
    filtered_gdf_simplified = filtered_gdf.copy()
    filtered_gdf_simplified.geometry = filtered_gdf_simplified.geometry.simplify(0.005, preserve_topology=False)
    
    # Return map parameters and simplified geometry
    return {
        'center': [center_lat, center_lon],
        'zoom': zoom_level,
        'bounds': bounds.tolist(),
        'geometry': filtered_gdf_simplified.to_crs(epsg=4326).__geo_interface__
    }

def extract_discom_acronym(discom_name):
    """Extract acronym from DISCOM name"""
    if not is_valid_value(discom_name):
        return 'N/A'
    
    discom_str = str(discom_name).strip()
    
    # Common patterns to extract acronyms
    # Look for text in parentheses first
    parentheses_match = re.search(r'\(([^)]+)\)', discom_str)
    if parentheses_match:
        return parentheses_match.group(1)
    
    # Pattern 2: If no parentheses, look for all caps words
    caps_words = re.findall(r'\b[A-Z]{2,}\b', discom_str)
    if caps_words:
        return caps_words[0]  # Return first acronym found
    
    # Pattern 3: Create acronym from first letters of words
    words = discom_str.split()
    if len(words) > 1:
        acronym = ''.join([word[0].upper() for word in words if len(word) > 2])
        if len(acronym) >= 3:
            return acronym
    
    # Fallback: truncate long names
    if len(discom_str) > 10:
        return discom_str[:10] + "..."
    
    return discom_str

# Main app logic
def main():
    # Function to find shapefiles in current directory and subdirectories
    def find_shapefiles():
        shapefiles = []
        
        # Check current directory
        for file in os.listdir('.'):
            if file.endswith('.shp'):
                shapefiles.append(file)
        
        # Check common subdirectories
        common_dirs = ['Shapefiles', 'shapefiles', 'data', 'Data']
        for dir_name in common_dirs:
            if os.path.exists(dir_name):
                for file in os.listdir(dir_name):
                    if file.endswith('.shp'):
                        shapefiles.append(os.path.join(dir_name, file))
        
        return shapefiles
    
    # Load main shapefile
    available_shapefiles = find_shapefiles()
    
    shapefile_path = None
    
    # Priority order for main shapefile
    priority_names = [
        "true_solar_suitability_with_data.shp", 
        "true_solar_suitability.shp", 
        "Solar_Suitability_layer.shp"
    ]
    
    for priority_name in priority_names:
        for shapefile in available_shapefiles:
            if priority_name in shapefile:
                shapefile_path = shapefile
                break
        if shapefile_path:
            break
    
    # If no priority shapefile found, use the first available one
    if not shapefile_path and available_shapefiles:
        shapefile_path = available_shapefiles[0]
    
    # Load state boundary shapefile - try multiple possible locations
    state_boundary_paths = [
        "F:/GitHub/IWMI_dashboard_7.0/Shapefiles/India_State_Boundary.shp",
        "Shapefiles/India_State_Boundary.shp",
        "shapefiles/India_State_Boundary.shp",
        "India_State_Boundary.shp"
    ]
    
    state_boundary_gdf = None
    
    for path in state_boundary_paths:
        if os.path.exists(path):
            state_boundary_gdf = load_shapefile(path)
            if state_boundary_gdf is not None:
                break
    
    # Load main shapefile
    gdf = load_shapefile(shapefile_path) if shapefile_path else None
    text_data = load_text_data()

    if gdf is not None:
        # Store GeoDataFrame in session state for use in district view
        st.session_state['gdf'] = gdf
        st.session_state['state_boundary_gdf'] = state_boundary_gdf
        st.session_state['text_data'] = text_data
        
        # Create hash for caching (use a simple string hash)
        gdf_hash = str(hash(str(gdf.shape) + str(gdf.columns.tolist())))
        text_hash = str(hash(str(text_data.shape) + str(text_data.columns.tolist()))) if not text_data.empty else "empty"
        
        # Top header image - wrapped in custom container for full width
        import base64
        try:
            with open("solar-header-sept-2025.jpg", "rb") as f:
                header_data = base64.b64encode(f.read()).decode()
            header_img = f'<img src="data:image/jpeg;base64,{header_data}" alt="Solar Irrigation Header">'
        except:
            header_img = ''

        st.markdown(f'''
        <div class="header-image-container">
            {header_img}
        </div>
        ''', unsafe_allow_html=True)

        # Dashboard header - IWMI branded
        st.markdown('<h1 class="dashboard-title">Solar Suitability Dashboard</h1>', unsafe_allow_html=True)

        # Top filters - clean and simple
        st.markdown('<div class="filter-section">', unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**State**")
            states = ["All States"]
            if "NAME_1" in gdf.columns:
                valid_states = [str(s) for s in gdf["NAME_1"].unique() if s is not None and str(s) != "nan"]
                states.extend(sorted(valid_states))
            selected_state = st.selectbox("State", states, label_visibility="collapsed")
        
        with col2:
            st.markdown("**District**")
            if selected_state != "All States":
                state_filtered = gdf[gdf["NAME_1"] == selected_state]
            else:
                state_filtered = gdf
            
            districts = ["All Districts"]
            if "NAME_2" in gdf.columns:
                valid_districts = [str(d) for d in state_filtered["NAME_2"].unique() if d is not None and str(d) != "nan"]
                districts.extend(sorted(valid_districts))
            selected_district = st.selectbox("District", districts, label_visibility="collapsed")
        
        with col3:
            st.markdown("**Objective**")
            objective_options = list(categories.keys())
            selected_category = st.selectbox(
                "Objective",
                objective_options,
                format_func=lambda x: categories[x],
                label_visibility="collapsed"
            )
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Apply filters
        filtered_gdf = gdf.copy()
        if selected_state != "All States":
            filtered_gdf = filtered_gdf[filtered_gdf["NAME_1"] == selected_state]
        if selected_district != "All Districts":
            filtered_gdf = filtered_gdf[filtered_gdf["NAME_2"] == selected_district]
        
        # Check if showing district-level detail
        show_district_dashboard = (selected_state != "All States" and selected_district != "All Districts")
        
        if show_district_dashboard:
            # Show detailed district dashboard with cached data
            district_data = get_district_data_cached(gdf_hash, selected_state, selected_district)
            if district_data is not None:
                district_text_dict = get_text_data_cached(text_hash, selected_district)
                render_district_dashboard(district_data, selected_category, district_text_dict)
            else:
                st.error("District data not found")
        else:
            # Show original national/state level dashboard
            render_national_state_dashboard(filtered_gdf, selected_category, selected_state, gdf_hash)
    else:
        st.error("Could not load main shapefile. Please check file availability.")
        
        # Show helpful information
        st.markdown("### Available files in current directory:")
        current_files = [f for f in os.listdir('.') if f.endswith(('.shp', '.csv'))]
        if current_files:
            for file in current_files:
                st.write(f"- {file}")
        else:
            st.write("No .shp or .csv files found in current directory")

if __name__ == "__main__":
    main()