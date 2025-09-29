"""Emission calculator for LLM queries.

This module provides functionality to calculate the carbon emissions associated
with running Large Language Model (LLM) queries based on regional electricity
carbon intensity.
"""
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, Union

import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants for emission equivalencies (sources: various environmental agencies)
# Values represent kgCO2 equivalent
EMISSION_EQUIVALENCIES = {
    "km_by_car": 0.12,  # kg CO2 per km for an average gasoline car
    "km_by_plane": 0.25,  # kg CO2 per passenger km (short-haul flight)
    "trees_year": 21.77,  # kg CO2 absorbed by one tree in a year
    "smartphones_charged": 0.05,  # kg CO2 equivalent per smartphone charge
}

@dataclass
class EmissionResult:
    """Container for emission calculation results."""
    total_emissions_kg: float
    carbon_intensity: float
    energy_consumption_kwh: float
    num_queries: int
    zone: str
    timestamp: str
    
    def to_dict(self) -> Dict:
        """Convert the result to a dictionary."""
        return {
            "total_emissions_kg": self.total_emissions_kg,
            "carbon_intensity": self.carbon_intensity,
            "energy_consumption_kwh": self.energy_consumption_kwh,
            "num_queries": self.num_queries,
            "zone": self.zone,
            "timestamp": self.timestamp,
        }
    
    def get_equivalents(self) -> Dict[str, float]:
        """Get emission equivalents in various units."""
        return {
            "km_by_car": self.total_emissions_kg / EMISSION_EQUIVALENCIES["km_by_car"],
            "km_by_plane": self.total_emissions_kg / EMISSION_EQUIVALENCIES["km_by_plane"],
            "trees_year": self.total_emissions_kg / EMISSION_EQUIVALENCIES["trees_year"],
            "smartphones_charged": self.total_emissions_kg / EMISSION_EQUIVALENCIES["smartphones_charged"],
        }
    
    def format_equivalents(self) -> str:
        """Format the emission equivalents as a human-readable string."""
        equivalents = self.get_equivalents()
        return (
            f"Equivalent to:\n"
            f"- {equivalents['km_by_car']:.1f} km driven by an average car\n"
            f"- {equivalents['km_by_plane']:.1f} km flown by plane\n"
            f"- {equivalents['trees_year']:.2f} trees needed to absorb this CO₂ in a year\n"
            f"- {equivalents['smartphones_charged']:.0f} smartphones charged"
        )

class CarbonCalculator:
    """Calculator for estimating carbon emissions from LLM queries."""
    
    def __init__(self, api_client=None):
        """Initialize the carbon calculator.
        
        Args:
            api_client: An instance of ElectricityMapsClient. If not provided, 
                      a default one will be created.
        """
        if api_client is None:
            from .api_client import ElectricityMapsClient
            self.api_client = ElectricityMapsClient()
        else:
            self.api_client = api_client
        
        self.history = []
    
    def calculate_emissions(
        self,
        num_queries: int,
        energy_per_query_kwh: float,
        zone: str = "IN-WE",
        timestamp: Optional[Union[str, datetime]] = None,
    ) -> EmissionResult:
        """Calculate the carbon emissions for LLM queries.
        
        Args:
            num_queries: Number of LLM queries
            energy_per_query_kwh: Energy consumption per query in kWh
            zone: Electricity grid zone code (e.g., 'IN-WE', 'US-CAL-CISO')
            timestamp: Timestamp for the calculation (defaults to now)
            
        Returns:
            An EmissionResult object with the calculation results
        """
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        elif isinstance(timestamp, datetime):
            timestamp = timestamp.isoformat()
        
        # Get carbon intensity (convert from gCO2/kWh to kgCO2/kWh)
        carbon_intensity = self.api_client.get_carbon_intensity(zone) / 1000.0
        
        # Calculate total energy consumption
        total_energy_kwh = num_queries * energy_per_query_kwh
        
        # Calculate total emissions (kgCO2)
        total_emissions_kg = total_energy_kwh * carbon_intensity
        
        # Create result object
        result = EmissionResult(
            total_emissions_kg=total_emissions_kg,
            carbon_intensity=carbon_intensity * 1000,  # Convert back to g for display
            energy_consumption_kwh=total_energy_kwh,
            num_queries=num_queries,
            zone=zone,
            timestamp=timestamp,
        )
        
        # Add to history
        self.history.append(result)
        
        return result
    
    def get_history_df(self) -> pd.DataFrame:
        """Get calculation history as a pandas DataFrame."""
        if not self.history:
            return pd.DataFrame()
            
        return pd.DataFrame([r.to_dict() for r in self.history])
    
    def get_total_emissions(self) -> float:
        """Get the total emissions across all calculations in kgCO2."""
        return sum(r.total_emissions_kg for r in self.history)
    
    def clear_history(self):
        """Clear the calculation history."""
        self.history = []

def format_emissions(emissions_kg: float) -> str:
    """Format emissions in a human-readable string."""
    if emissions_kg >= 1000:
        return f"{emissions_kg/1000:.2f} metric tons CO₂"
    elif emissions_kg >= 1:
        return f"{emissions_kg:.2f} kg CO₂"
    else:
        return f"{emissions_kg*1000:.1f} g CO₂"
