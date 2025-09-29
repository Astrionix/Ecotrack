"""API client for fetching carbon intensity data from ElectricityMaps.

This module provides functionality to retrieve live and historical carbon intensity data
for different electricity grid regions.
"""
import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Union

import requests
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Constants
BASE_URL = "https://api.electricitymap.org/v3"
CACHE_DURATION = 300  # 5 minutes in seconds

# Common zone codes for easy reference
ZONE_CODES = {
    "IN-WE": "Western India",
    "US-CAL-CISO": "California, USA",
    "FR": "France",
    "DE": "Germany",
    "GB": "Great Britain",
    "SE": "Sweden",
    "NO": "Norway",
    "DK": "Denmark",
    "FI": "Finland",
    "ES": "Spain",
    "PT": "Portugal",
}

# Emission factors (gCO2/kWh) as fallback when API is unavailable
FALLBACK_EMISSION_FACTORS = {
    "IN-WE": 650,  # Western India
    "US-CAL-CISO": 250,  # California
    "FR": 50,  # France (nuclear-heavy)
    "DE": 350,  # Germany
    "GB": 200,  # Great Britain
    "SE": 20,  # Sweden (hydro/nuclear)
    "NO": 15,  # Norway (hydro)
    "DK": 150,  # Denmark (wind-heavy)
    "FI": 100,  # Finland
    "ES": 200,  # Spain
    "PT": 150,  # Portugal
}

class ElectricityMapsClient:
    """Client for interacting with the ElectricityMaps API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the ElectricityMaps client.
        
        Args:
            api_key: Your ElectricityMaps API key. If not provided, will try to load from
                    ELECTRICITY_MAP_API_KEY environment variable.
        """
        self.api_key = api_key or os.getenv("ELECTRICITY_MAP_API_KEY")
        self.session = requests.Session()
        self._cache = {}
        
        if not self.api_key:
            logger.warning(
                "No API key provided. Using fallback emission factors. "
                "For accurate data, please set the ELECTRICITY_MAP_API_KEY environment variable."
            )
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make a request to the ElectricityMaps API.
        
        Args:
            endpoint: API endpoint (e.g., '/carbon-intensity/latest')
            params: Query parameters
            
        Returns:
            JSON response as a dictionary
            
        Raises:
            requests.RequestException: If the request fails
        """
        if not self.api_key:
            raise ValueError("API key is required for making requests")
            
        url = f"{BASE_URL}{endpoint}"
        headers = {"auth-token": self.api_key}
        
        try:
            response = self.session.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def get_carbon_intensity(self, zone: str, use_cache: bool = True) -> float:
        """Get the current carbon intensity for a given zone.
        
        Args:
            zone: The zone code (e.g., 'IN-WE', 'US-CAL-CISO')
            use_cache: Whether to use cached results if available
            
        Returns:
            Carbon intensity in gCO2/kWh
        """
        # Check cache first
        cache_key = f"intensity_{zone}"
        if use_cache and cache_key in self._cache:
            cached_time, cached_value = self._cache[cache_key]
            if (datetime.now() - cached_time).total_seconds() < CACHE_DURATION:
                return cached_value
        
        # If no API key, use fallback values
        if not self.api_key:
            logger.warning(f"Using fallback emission factor for zone {zone}")
            return FALLBACK_EMISSION_FACTORS.get(zone.upper(), 300)  # Default to 300 if zone not found
        
        try:
            data = self._make_request(f"/carbon-intensity/latest?zone={zone}")
            intensity = data["carbonIntensity"]
            
            # Update cache
            self._cache[cache_key] = (datetime.now(), intensity)
            
            return intensity
        except Exception as e:
            logger.warning(f"Failed to get carbon intensity for {zone}: {e}")
            return FALLBACK_EMISSION_FACTORS.get(zone.upper(), 300)
    
    def get_historical_intensity(
        self, 
        zone: str, 
        start_date: Union[str, datetime], 
        end_date: Optional[Union[str, datetime]] = None,
        resolution: str = "1h"
    ) -> Dict:
        """Get historical carbon intensity data for a zone.
        
        Args:
            zone: The zone code
            start_date: Start date (ISO format or datetime object)
            end_date: End date (defaults to now if not provided)
            resolution: Time resolution ('1h' or '1d')
            
        Returns:
            Dictionary with historical data
        """
        if not self.api_key:
            logger.warning("Cannot fetch historical data without API key")
            return {}
            
        if isinstance(start_date, datetime):
            start_date = start_date.isoformat()
            
        if end_date is None:
            end_date = datetime.now()
        if isinstance(end_date, datetime):
            end_date = end_date.isoformat()
            
        endpoint = f"/carbon-intensity/history?zone={zone}&start={start_date}&end={end_date}&resolution={resolution}"
        
        try:
            return self._make_request(endpoint)
        except Exception as e:
            logger.warning(f"Failed to get historical data for {zone}: {e}")
            return {}
    
    def get_zone_name(self, zone_code: str) -> str:
        """Get the display name for a zone code."""
        return ZONE_CODES.get(zone_code, zone_code)
