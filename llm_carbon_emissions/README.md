# LLM Carbon Emission Calculator

🌱 A Python tool to estimate the carbon emissions from running Large Language Model (LLM) queries based on regional electricity carbon intensity.

## Features

- **Real-time Carbon Intensity Data**: Fetches live carbon intensity data from [ElectricityMaps](https://www.electricitymaps.com/)
- **Multiple Region Support**: Works with various electricity grid regions (IN-WE, US-CAL-CISO, FR, DE, etc.)
- **Interactive Dashboard**: Built with Streamlit for easy visualization
- **Command Line Interface**: Simple CLI for quick calculations
- **Historical Tracking**: Keeps track of your calculations for analysis
- **Export Capabilities**: Export your data to CSV for further analysis

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/llm-carbon-emissions.git
   cd llm-carbon-emissions
   ```

2. Install the package in development mode:
   ```bash
   pip install -e .
   ```

   Or install directly with pip:
   ```bash
   pip install git+https://github.com/yourusername/llm-carbon-emissions.git
   ```

## Getting Started

### Prerequisites

- Python 3.8+
- An API key from [ElectricityMaps](https://www.electricitymaps.com/) (optional but recommended for accurate data)

### Using the CLI

Basic usage:
```bash
llm-carbon-calc --queries 1000 --energy 0.001 --zone IN-WE
```

Example output:
```
==================================================
LLM CARBON EMISSION CALCULATOR
==================================================

Results for 1,000 LLM queries in Western India:
--------------------------------------------------
Total CO₂ Emissions: 0.65 kg CO₂
Energy Consumption: 1.000000 kWh
Carbon Intensity: 650 gCO₂/kWh

Equivalents:
- 5.4 km driven by an average car
- 0.03 trees needed to absorb this CO₂ in a year

==================================================
```

List available zones:
```bash
llm-carbon-calc --list-zones
```

### Using the Streamlit Dashboard

1. Install the required dependencies:
   ```bash
   pip install streamlit pandas plotly python-dotenv
   ```

2. Run the dashboard:
   ```bash
   streamlit run llm_carbon_emissions/dashboard.py
   ```

3. Open your browser to the URL shown in the terminal (usually http://localhost:8501)

## Configuration

### Environment Variables

Create a `.env` file in the project root to store your API key:

```
ELECTRICITY_MAP_API_KEY=your_api_key_here
```

### Default Values

- **Energy per query**: 0.001 kWh (configurable)
- **Default region**: IN-WE (Western India)

## How It Works

The calculator uses the following formula to estimate emissions:

```
Total Emissions (kgCO₂) = Number of Queries × Energy per Query (kWh) × Carbon Intensity (kgCO₂/kWh)
```

Where:
- **Energy per Query**: The average energy consumed by a single LLM query (default: 0.001 kWh)
- **Carbon Intensity**: The amount of CO₂ emitted per kWh of electricity generated in the specified region

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [ElectricityMaps](https://www.electricitymaps.com/) for providing carbon intensity data
- [ML CO2 Impact](https://mlco2.github.io/impact/) for research on ML model carbon emissions

## Future Enhancements

- [ ] Add support for more LLM providers (OpenAI, Anthropic, etc.)
- [ ] Implement cost estimation based on electricity prices
- [ ] Add more detailed emission breakdowns
- [ ] Create a web API version
- [ ] Add support for batch processing of multiple calculations

## Support

For support, please open an issue in the GitHub repository.
