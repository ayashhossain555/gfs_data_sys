# GFS Data Download System

A Python-based automation system for downloading and processing GFS (Global Forecast System) weather forecast data from NOAA servers. This system enables automatic downloading of GFS data for specific geographic regions and can convert it into time series format for point locations.

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 📋 Overview

The GFS Data Download System is a comprehensive tool for:
- **Automated GFS Data Download**: Downloads weather forecast data from NOAA NOMADS servers
- **Automatic Cycle Selection**: Intelligently selects the best available GFS forecast cycle
- **Regional Data Filtering**: Downloads data for specific geographic regions (reduces file size significantly)
- **Time Series Conversion**: Extracts weather variables for specific locations and converts to TSV format
- **Parallel Processing**: Uses multi-threading for fast downloads

## ✨ Features

- 🔄 **Automatic Cycle Selection**: Automatically finds and uses the most recent available GFS cycle (00Z, 06Z, 12Z, 18Z)
- 🌍 **Regional Filtering**: Downloads only data for your specified region (reduces file size from ~500MB to ~15-20MB per file)
- ⚡ **Parallel Downloads**: Concurrent downloading with configurable worker threads
- 📊 **Time Series Extraction**: Converts GRIB files to time series (TSV) for specific locations
- ✅ **File Validation**: Validates downloaded files to ensure data integrity
- 🔁 **Retry Logic**: Automatic retry for failed downloads
- 📈 **Progress Tracking**: Real-time progress indicators and download statistics

## 🎯 What This System Does

### Component 1: GFS Data Downloader
Downloads GFS weather forecast data from NOAA servers:
- Supports 3-hourly or hourly forecast data
- Automatic selection of best available forecast cycle
- Downloads data for configurable geographic regions
- Parallel downloading for speed
- Output: GRIB2 format files (`.grb2`)

### Component 2: Hourly Time Series Converter
Downloads hourly GFS data and converts to time series:
- Downloads hourly forecast data
- Extracts weather variables for specific locations
- Converts GRIB files to TSV (tab-separated values) format
- Supports custom location lists via Excel file
- Output: Time series files (`.tsv`) per location

## 📁 Project Structure

```
python-gfs/
├── main.py                    # Main orchestrator (basic downloader)
├── gfs_downloader_v1.py       # Enhanced downloader with progress tracking
├── utils.py                   # Core utility functions
├── One-hrly-gfs-TS.sh         # Hourly data + time series converter
├── gfs_downloader_v2.sh       # Bash wrapper for main.py
├── setup.sh                   # Setup script for virtual environment
├── requirements.txt           # Python dependencies
├── locations.xlsx             # Example locations file (optional)
├── CODE_EXPLANATION.md        # Detailed code documentation
├── LINUX_SERVER_INSTALLATION.md # Installation and usage guide
└── README.md                  # This file
```

## 🚀 Quick Start

### Prerequisites
- Python 3.7+
- Internet connection
- CDO (Climate Data Operators) - Required only for time series conversion

### Installation

For detailed installation instructions, see: **[LINUX_SERVER_INSTALLATION.md](LINUX_SERVER_INSTALLATION.md)**

Quick setup:
```bash
# Clone the repository
git clone <your-repo-url>
cd python-gfs

# Run setup script
chmod +x setup.sh
./setup.sh

# Activate virtual environment
source venv/bin/activate
```

### Usage

**Option 1: Basic GFS Download (3-hourly)**
```bash
python3 main.py
# or
python3 gfs_downloader_v1.py
# or
./gfs_downloader_v2.sh
```

**Option 2: Hourly Data with Time Series Conversion**
```bash
./One-hrly-gfs-TS.sh
```

## 📥 Input Parameters

### For Basic GFS Download

All parameters are configured in the Python files (no command-line arguments needed):

- **Geographic Region**: Longitude and latitude boundaries
  - Default: South Asia (Lon: 68-105°, Lat: 4-33°)
- **Forecast Duration**: Number of days (default: 3 days)
- **Download Increment**: Hours between downloads (default: 3 hours)
- **Number of Workers**: Parallel download threads (default: 7-10)
- **Auto Cycle Selection**: Automatically finds best available cycle (default: True)

### For Time Series Conversion

- **locations.xlsx** (optional): Excel file with columns `name`, `lat`, `lon`
  - If not provided, default locations will be used
  - Place in project root directory

## 📤 Output

### Basic GFS Download Output

**Directory Structure:**
```
gfs_dataset/
└── gfs_YYYY-MM-DD_CYCLE/
    ├── gfs_4_YYYYMMDD_CYCLE_000.grb2
    ├── gfs_4_YYYYMMDD_CYCLE_003.grb2
    └── ... (one file per forecast hour)
```

**File Details:**
- Format: GRIB2 (`.grb2`)
- Size: ~15-20 MB per file (region-filtered)
- Total: ~375-500 MB for 3-day forecast

### Time Series Output

**Directory Structure:**
```
time_series/
└── YYYYMMDD_CYCLE/
    ├── all_locations_ts.tsv    # Combined data
    ├── Dhaka_ts.tsv            # Location-specific
    └── ... (one file per location)
```

**File Format (TSV):**
- Columns: `name`, `latitude`, `longitude`, `forecast_hour`, `temperature_2m_c`, `pressure_msl_hpa`, `humidity_2m_percent`, `wind_speed_10m`, `wind_direction_10m`, etc.
- One row per location per forecast hour

## 📊 Weather Variables

The system downloads and processes the following weather variables:

- **Temperature**: 2-meter air temperature (°C)
- **Pressure**: Mean sea level pressure (hPa)
- **Humidity**: 2-meter relative humidity (%)
- **Wind**: 10-meter U/V components, speed (m/s), direction (°)
- **Precipitation**: Precipitation rate (mm/h)
- **Wind Gust**: Surface wind gust (m/s)
- **Dewpoint**: 2-meter dewpoint temperature (°C)

## 🔧 Configuration

### Changing Geographic Region

Edit the parameters in `main.py` or `gfs_downloader_v1.py`:

```python
gfs_left_lon = 68    # Western boundary
gfs_right_lon = 105  # Eastern boundary
gfs_top_lat = 33     # Northern boundary
gfs_bottom_lat = 4   # Southern boundary
```

### Changing Forecast Duration

```python
duration = 3  # days
```

### Changing Download Increment

```python
gfs_download_increment = 3  # hours (1 = hourly, 3 = 3-hourly)
```

## 🔄 GFS Cycle Information

GFS runs 4 times per day:
- **00Z**: Midnight UTC
- **06Z**: 6 AM UTC
- **12Z**: Noon UTC
- **18Z**: 6 PM UTC

Each cycle takes ~4 hours to process and become available. The system automatically selects the most recent available cycle.

## 📚 Documentation

- **[LINUX_SERVER_INSTALLATION.md](LINUX_SERVER_INSTALLATION.md)** - Complete installation and usage guide
- **[CODE_EXPLANATION.md](CODE_EXPLANATION.md)** - Detailed code documentation and architecture
- **[How-to-run.txt](How-to-run.txt)** - Quick start guide

## 🛠️ Technologies Used

- **Python 3.7+**: Main programming language
- **requests**: HTTP library for downloading
- **pandas**: Data processing and Excel file reading
- **numpy**: Mathematical calculations
- **openpyxl**: Excel file reading
- **CDO**: Climate Data Operators (for time series extraction)
- **ThreadPoolExecutor**: Parallel downloading

## 📦 Dependencies

See [requirements.txt](requirements.txt) for complete list:

- `requests>=2.31.0`
- `pandas>=2.0.0`
- `openpyxl>=3.1.0`
- `numpy>=1.24.0`

## 🌍 Data Source

- **NOAA NOMADS**: https://nomads.ncep.noaa.gov/
- **GFS Model**: 0.25° resolution (GFS 0p25)
- **Data Format**: GRIB2 (Gridded Binary Format 2)

## 💡 Use Cases

1. **Weather Forecasting**: Download GFS data for weather prediction models
2. **Climate Research**: Analyze historical and forecast weather patterns
3. **Agricultural Planning**: Get weather forecasts for crop planning
4. **Disaster Management**: Monitor extreme weather events
5. **Renewable Energy**: Forecast wind/solar conditions

## ⚠️ Important Notes

- **Internet Required**: Downloads from NOAA servers (requires stable connection)
- **Storage Space**: Each 3-day forecast needs ~400-500 MB
- **Time Dependency**: GFS cycles have specific availability windows
- **Geographic Region**: Currently configured for South Asia (can be modified)
- **File Format**: GRIB2 files require specialized tools (CDO, wgrib2) to read

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- NOAA/NCEP for providing GFS data through NOMADS
- CDO (Climate Data Operators) project

## 📧 Support

For issues, questions, or contributions, please open an issue on GitHub.

---

**For detailed installation and usage instructions, please refer to [LINUX_SERVER_INSTALLATION.md](LINUX_SERVER_INSTALLATION.md)**

