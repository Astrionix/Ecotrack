"""LLM Carbon Emission Calculator - Command Line Interface.

This module provides a command-line interface for calculating carbon emissions
from LLM queries based on regional electricity carbon intensity.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from typing import Dict, Optional

from dotenv import load_dotenv

from .calculator import CarbonCalculator, format_emissions
from .api_client import ElectricityMapsClient, ZONE_CODES

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Calculate carbon emissions from LLM queries.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    
    # Required arguments
    parser.add_argument(
        "--queries",
        "-q",
        type=int,
        required=True,
        help="Number of LLM queries",
    )
    
    # Optional arguments
    parser.add_argument(
        "--energy",
        "-e",
        type=float,
        default=0.001,
        help="Energy per query in kWh",
    )
    
    parser.add_argument(
        "--zone",
        "-z",
        type=str.upper,
        default="IN-WE",
        help=f"Region code (e.g., IN-WE, US-CAL-CISO). Available zones: {', '.join(ZONE_CODES.keys())}",
    )
    
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="ElectricityMaps API key. Can also be set via ELECTRICITY_MAP_API_KEY environment variable.",
    )
    
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        choices=["text", "json"],
        default="text",
        help="Output format",
    )
    
    parser.add_argument(
        "--list-zones",
        action="store_true",
        help="List available zone codes and exit",
    )
    
    return parser.parse_args()

def list_zones():
    """List available zone codes and their descriptions."""
    print("Available zone codes:")
    max_zone_len = max(len(zone) for zone in ZONE_CODES)
    for zone, description in sorted(ZONE_CODES.items()):
        print(f"  {zone.ljust(max_zone_len)}  {description}")

def format_result(result, output_format: str = "text") -> str:
    """Format the emission result based on the output format."""
    if output_format == "json":
        return json.dumps({
            "emissions_kg": result.total_emissions_kg,
            "carbon_intensity": result.carbon_intensity,
            "energy_consumption_kwh": result.energy_consumption_kwh,
            "num_queries": result.num_queries,
            "zone": result.zone,
            "timestamp": result.timestamp,
            "equivalents": {
                "km_by_car": result.get_equivalents()["km_by_car"],
                "trees_year": result.get_equivalents()["trees_year"],
            },
        }, indent=2)
    
    # Text output
    output = [
        "=" * 50,
        "LLM CARBON EMISSION CALCULATOR",
        "=" * 50,
        f"\nResults for {result.num_queries:,} LLM queries in {ZONE_CODES.get(result.zone, result.zone)}:",
        "-" * 50,
        f"Total CO₂ Emissions: {format_emissions(result.total_emissions_kg)}",
        f"Energy Consumption: {result.energy_consumption_kwh:.6f} kWh",
        f"Carbon Intensity: {result.carbon_intensity:.0f} gCO₂/kWh",
        "\nEquivalents:",
        f"- {result.get_equivalents()['km_by_car']:.1f} km driven by an average car",
        f"- {result.get_equivalents()['trees_year']:.2f} trees needed to absorb this CO₂ in a year",
        "\n" + "=" * 50,
    ]
    
    return "\n".join(output)

def main():
    """Main entry point for the CLI tool."""
    # Load environment variables from .env file if it exists
    load_dotenv()
    
    # Parse command line arguments
    args = parse_arguments()
    
    # Handle list-zones flag
    if args.list_zones:
        list_zones()
        sys.exit(0)
    
    # Validate zone
    if args.zone not in ZONE_CODES and args.zone != "IN-WE":  # IN-WE is hardcoded as default
        print(f"Error: Unknown zone '{args.zone}'. Use --list-zones to see available zones.")
        sys.exit(1)
    
    try:
        # Initialize API client
        api_key = args.api_key or os.getenv("ELECTRICITY_MAP_API_KEY")
        client = ElectricityMapsClient(api_key)
        
        # Initialize calculator
        calculator = CarbonCalculator(api_client=client)
        
        # Calculate emissions
        result = calculator.calculate_emissions(
            num_queries=args.queries,
            energy_per_query_kwh=args.energy,
            zone=args.zone,
        )
        
        # Output results
        print(format_result(result, args.output))
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
