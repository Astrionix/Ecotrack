"""Streamlit dashboard for the LLM Carbon Emission Calculator."""
import os
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from llm_carbon_emissions.calculator import CarbonCalculator, EmissionResult, format_emissions
from llm_carbon_emissions.api_client import ElectricityMapsClient, ZONE_CODES

# Page configuration
st.set_page_config(
    page_title="LLM Carbon Emission Calculator",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load environment variables
load_dotenv()

# Constants
HISTORY_FILE = "emission_history.json"
DEFAULT_ZONE = "IN-WE"
DEFAULT_ENERGY_PER_QUERY = 0.001  # kWh per query

# Initialize session state
if "calculator" not in st.session_state:
    st.session_state.calculator = CarbonCalculator(
        api_client=ElectricityMapsClient()
    )
    st.session_state.history_loaded = False
    st.session_state.show_historical = False

# Helper functions
def load_history() -> None:
    """Load calculation history from file if it exists."""
    if not os.path.exists(HISTORY_FILE) or st.session_state.history_loaded:
        return
    
    try:
        with open(HISTORY_FILE, "r") as f:
            history_data = json.load(f)
        
        for item in history_data:
            result = EmissionResult(**item)
            st.session_state.calculator.history.append(result)
        
        st.session_state.history_loaded = True
        st.sidebar.success(f"Loaded {len(history_data)} history entries")
    except Exception as e:
        st.sidebar.warning(f"Could not load history: {e}")

def save_history() -> None:
    """Save calculation history to file."""
    if not st.session_state.calculator.history:
        return
    
    try:
        history_data = [r.to_dict() for r in st.session_state.calculator.history]
        with open(HISTORY_FILE, "w") as f:
            json.dump(history_data, f, indent=2)
    except Exception as e:
        st.sidebar.error(f"Failed to save history: {e}")

def display_emission_result(result: EmissionResult) -> None:
    """Display the emission calculation result."""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "Total CO₂ Emissions",
            format_emissions(result.total_emissions_kg),
            help="Total carbon dioxide equivalent emissions",
        )
    
    with col2:
        st.metric(
            "Carbon Intensity",
            f"{result.carbon_intensity:.0f} gCO₂/kWh",
            help="Carbon intensity of the electricity grid in the selected region",
        )
    
    with col3:
        st.metric(
            "Energy Consumption",
            f"{result.energy_consumption_kwh:.6f} kWh",
            help="Total energy consumed by the LLM queries",
        )
    
    # Show equivalents
    with st.expander("What does this mean?"):
        st.markdown(result.format_equivalents())

def plot_emissions_by_zone(history_df: pd.DataFrame) -> None:
    """Create a pie chart of emissions by zone."""
    if history_df.empty:
        return
    
    zone_emissions = history_df.groupby("zone")["total_emissions_kg"].sum().reset_index()
    zone_emissions["zone_name"] = zone_emissions["zone"].map(
        lambda x: ZONE_CODES.get(x, x)
    )
    
    fig = px.pie(
        zone_emissions,
        values="total_emissions_kg",
        names="zone_name",
        title="Total Emissions by Region",
        hole=0.4,
    )
    
    st.plotly_chart(fig, use_container_width=True)

def plot_emissions_over_time(history_df: pd.DataFrame) -> None:
    """Create a line chart of emissions over time."""
    if history_df.empty:
        return
    
    # Ensure timestamp is datetime
    history_df["timestamp"] = pd.to_datetime(history_df["timestamp"])
    
    # Group by day and zone
    daily_emissions = history_df.copy()
    daily_emissions["date"] = daily_emissions["timestamp"].dt.date
    daily_emissions = (
        daily_emissions.groupby(["date", "zone"])["total_emissions_kg"]
        .sum()
        .reset_index()
    )
    daily_emissions["zone_name"] = daily_emissions["zone"].map(
        lambda x: ZONE_CODES.get(x, x)
    )
    
    fig = px.line(
        daily_emissions,
        x="date",
        y="total_emissions_kg",
        color="zone_name",
        title="Daily CO₂ Emissions Over Time",
        labels={
            "total_emissions_kg": "CO₂ Emissions (kg)",
            "date": "Date",
            "zone_name": "Region",
        },
    )
    
    st.plotly_chart(fig, use_container_width=True)

def export_to_csv() -> None:
    """Export history to CSV."""
    if not st.session_state.calculator.history:
        st.warning("No history to export")
        return
    
    df = st.session_state.calculator.get_history_df()
    if df.empty:
        return
    
    # Format the data for export
    export_df = df.copy()
    export_df["date"] = pd.to_datetime(export_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    export_df["zone_name"] = export_df["zone"].map(lambda x: ZONE_CODES.get(x, x))
    export_df = export_df[[
        "date", "zone", "zone_name", "num_queries", "energy_consumption_kwh",
        "carbon_intensity", "total_emissions_kg"
    ]]
    
    # Create CSV
    csv = export_df.to_csv(index=False)
    
    # Create download button
    st.download_button(
        label="Download CSV",
        data=csv,
        file_name="llm_emissions_history.csv",
        mime="text/csv",
    )

# Main app
def main():
    """Main Streamlit app function."""
    st.title("🌱 LLM Carbon Emission Calculator")
    
    # Load history from file
    load_history()
    
    # Sidebar
    with st.sidebar:
        st.header("Settings")
        
        # API key input
        api_key = st.text_input(
            "ElectricityMaps API Key (optional)",
            type="password",
            help="Get an API key from https://www.electricitymaps.com/",
        )
        
        if api_key:
            os.environ["ELECTRICITY_MAP_API_KEY"] = api_key
            st.session_state.calculator.api_client = ElectricityMapsClient(api_key)
        
        # Zone selection
        zone_options = list(ZONE_CODES.keys())
        zone_names = [ZONE_CODES[z] for z in zone_options]
        selected_zone = st.selectbox(
            "Region",
            options=zone_options,
            format_func=lambda x: f"{x} ({ZONE_CODES.get(x, 'Unknown')})",
            index=zone_options.index(DEFAULT_ZONE),
        )
        
        # Energy per query
        energy_per_query = st.number_input(
            "Energy per Query (kWh)",
            min_value=0.0001,
            max_value=10.0,
            value=DEFAULT_ENERGY_PER_QUERY,
            step=0.0001,
            format="%.6f",
            help="Average energy consumption per LLM query in kilowatt-hours",
        )
        
        # Number of queries
        num_queries = st.number_input(
            "Number of Queries",
            min_value=1,
            max_value=10_000_000,
            value=1000,
            step=100,
            help="Total number of LLM queries to calculate emissions for",
        )
        
        # Calculate button
        if st.button("Calculate Emissions"):
            with st.spinner("Calculating..."):
                result = st.session_state.calculator.calculate_emissions(
                    num_queries=num_queries,
                    energy_per_query_kwh=energy_per_query,
                    zone=selected_zone,
                )
                save_history()
                st.experimental_rerun()
        
        # Clear history button
        if st.button("Clear History"):
            st.session_state.calculator.clear_history()
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)
            st.experimental_rerun()
        
        # Show historical data toggle
        show_historical = st.checkbox(
            "Show Historical Data",
            value=st.session_state.get("show_historical", False),
            key="show_historical",
        )
    
    # Main content
    if st.session_state.calculator.history:
        latest_result = st.session_state.calculator.history[-1]
        display_emission_result(latest_result)
        
        # Show charts
        st.subheader("Emissions Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            plot_emissions_by_zone(st.session_state.calculator.get_history_df())
        
        with col2:
            if show_historical:
                plot_emissions_over_time(st.session_state.calculator.get_history_df())
            else:
                st.info("Enable 'Show Historical Data' to view trends over time")
        
        # Export button
        st.subheader("Export Data")
        export_to_csv()
        
        # Show history table
        st.subheader("Calculation History")
        history_df = st.session_state.calculator.get_history_df()
        
        if not history_df.empty:
            # Format the display
            display_df = history_df.copy()
            display_df["timestamp"] = pd.to_datetime(display_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
            display_df["zone_name"] = display_df["zone"].map(lambda x: ZONE_CODES.get(x, x))
            display_df["emissions"] = display_df["total_emissions_kg"].apply(format_emissions)
            
            # Reorder and select columns
            display_df = display_df[[
                "timestamp", "zone_name", "num_queries", 
                "energy_consumption_kwh", "carbon_intensity", "emissions"
            ]]
            
            # Display the table
            st.dataframe(
                display_df.rename(columns={
                    "timestamp": "Time",
                    "zone_name": "Region",
                    "num_queries": "Queries",
                    "energy_consumption_kwh": "Energy (kWh)",
                    "carbon_intensity": "Intensity (gCO₂/kWh)",
                    "emissions": "Emissions",
                }),
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("Enter your API key and click 'Calculate Emissions' to get started")
        
        # Show example calculation
        with st.expander("Example Calculation"):
            st.markdown("""
            **Example:**
            - 1,000 LLM queries
            - 0.001 kWh per query
            - Region: Western India (IN-WE)
            - Carbon intensity: ~650 gCO₂/kWh
            
            **Calculation:**
            ```
            Total Energy = 1,000 queries × 0.001 kWh/query = 1 kWh
            Total Emissions = 1 kWh × 0.65 kgCO₂/kWh = 0.65 kgCO₂
            ```
            
            *Note: Actual values may vary based on current grid conditions.*
            """)

if __name__ == "__main__":
    main()
