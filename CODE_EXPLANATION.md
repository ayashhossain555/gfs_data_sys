# GFS Data Download System - Code Explanation

## 📋 Overview

This is a **GFS (Global Forecast System) weather data download and processing system**. GFS is a weather forecast model run by NOAA (National Oceanic and Atmospheric Administration). This codebase downloads GFS forecast data from NOAA servers and can process it into time series for specific locations.

---

## 🎯 What This System Does

The system has **two main components**:

1. **GFS Data Downloader** (`main.py`, `utils.py`, `gfs_downloader_v1.py`)
   - Downloads GFS weather forecast data from NOAA servers
   - Supports automatic selection of the best available forecast cycle
   - Downloads data for a specific geographic region
   - Uses parallel downloading for speed

2. **Hourly GFS to Time Series Converter** (`One-hrly-gfs-TS.sh`)
   - Downloads hourly GFS data
   - Extracts weather variables for specific locations
   - Converts GRIB (binary weather data) files to time series (TSV format)

---

## 📁 File Structure & Purpose

### **main.py** - Main Orchestrator
- **Purpose**: Main entry point that coordinates the GFS download process
- **Key Features**:
  - Configures download parameters (region, duration, workers)
  - Automatically selects the best GFS cycle (00Z, 06Z, 12Z, 18Z)
  - Calls utility functions to download data
  - Tracks execution time

### **utils.py** - Core Utility Functions
- **Purpose**: Contains reusable functions for GFS operations
- **Key Functions**:
  - `download_gfs()`: Downloads GFS data with manual cycle selection
  - `download_gfs_auto()`: Downloads GFS data with automatic cycle selection
  - `auto_select_cycle()`: Finds the best available GFS cycle
  - `generate_url()`: Creates download URLs for GFS data
  - `download_worker()`: Worker function for parallel downloads
  - `calculate_execution_time()`: Calculates and displays execution time

### **gfs_downloader_v1.py** - Standalone Downloader
- **Purpose**: Alternative standalone GFS downloader with enhanced features
- **Key Features**:
  - Progress tracking with real-time counters
  - File validation (checks if files are valid GRIB files)
  - Retry logic for failed downloads
  - Better error handling
  - Can run independently without `main.py`

### **gfs_downloader_v2.sh** - Simple Bash Wrapper
- **Purpose**: Simple bash script that runs `main.py`
- **Usage**: `./gfs_downloader_v2.sh`

### **One-hrly-gfs-TS.sh** - Hourly Data Processor
- **Purpose**: Downloads hourly GFS data and converts to time series
- **Key Features**:
  - Downloads hourly forecast data (not 3-hourly)
  - Extracts weather variables for specific locations
  - Converts GRIB files to TSV (tab-separated values) format
  - Reads locations from `locations.xlsx` file
  - Uses CDO (Climate Data Operators) for data extraction

### **locations.xlsx** - Location Data
- **Purpose**: Excel file containing locations (name, latitude, longitude) for time series extraction
- **Format**: Columns: `name`, `lat`, `lon`

---

## 🔧 How It Works

### **GFS Download Process (main.py + utils.py)**

1. **Configuration**:
   ```
   - Geographic region: Longitude 68-105°, Latitude 4-33° (South Asia region)
   - Forecast duration: 3 days (72 hours)
   - Download increment: Every 3 hours (0, 3, 6, 9, ... 72)
   - Parallel workers: 7 concurrent downloads
   ```

2. **Cycle Selection**:
   - GFS runs 4 times per day: 00Z, 06Z, 12Z, 18Z (Z = UTC time)
   - Each cycle takes ~4 hours to process and become available
   - System checks which cycles are available and selects the latest one
   - If requested date has no data, it searches previous days

3. **URL Generation**:
   - Creates URLs for each forecast hour (0, 3, 6, 9, ... up to forecast_time)
   - URLs point to NOAA's NOMADS server
   - Filters data to specific geographic region (reduces file size)

4. **Parallel Download**:
   - Uses ThreadPoolExecutor for concurrent downloads
   - Each worker downloads one file at a time
   - Files are saved as `.grb2` (GRIB2 format)

5. **Output**:
   - Files saved in: `gfs_dataset/gfs_YYYY-MM-DD_CYCLE/`
   - Filename format: `gfs_4_YYYYMMDD_CYCLE_HHH.grb2`
   - Example: `gfs_4_20240115_00_000.grb2` (forecast hour 0)

### **Hourly Time Series Process (One-hrly-gfs-TS.sh)**

1. **Determine GFS Cycle**:
   - Calculates which GFS cycle is available based on current UTC time
   - Accounts for 4-hour buffer (GFS needs time to process)

2. **Download Hourly Data**:
   - Downloads GFS data for every hour (0, 1, 2, 3, ... up to forecast length)
   - Downloads specific weather variables:
     - Temperature, Pressure, Humidity
     - Wind (U/V components, speed, direction)
     - Precipitation, Wind Gust, Dewpoint

3. **Location Extraction**:
   - Reads locations from `locations.xlsx`
   - For each location, extracts weather variables at that lat/lon
   - Uses CDO (Climate Data Operators) for extraction

4. **Time Series Generation**:
   - Creates TSV files with time series data
   - One combined file: `all_locations_ts.tsv`
   - Individual files per location: `{location_name}_ts.tsv`

---

## 📥 Inputs

### **For main.py / gfs_downloader_v1.py:**

**Configuration Parameters** (in code):
- `gfs_left_lon`, `gfs_right_lon`: Longitude boundaries (68-105°)
- `gfs_top_lat`, `gfs_bottom_lat`: Latitude boundaries (4-33°)
- `duration`: Forecast length in days (3 days)
- `gfs_download_increment`: Hours between downloads (3 hours)
- `gfs_num_workers`: Number of parallel downloads (7)
- `auto_select_gfs_cycle`: Whether to auto-select cycle (True/False)

**No command-line arguments needed** - all parameters are in the code.

### **For One-hrly-gfs-TS.sh:**

**Required**:
- `locations.xlsx`: Excel file with columns: `name`, `lat`, `lon`
- CDO (Climate Data Operators) installed on system
- Python with pandas, openpyxl libraries

**Optional Environment Variables**:
- `HOME`: Base directory (default: `/home/msa/GFS_DATA`)
- `GRIBDIR`: Where GRIB files are stored
- `TSDIR`: Where time series files are stored

---

## 📤 Outputs

### **From main.py / gfs_downloader_v1.py:**

**Directory Structure**:
```
gfs_dataset/
└── gfs_YYYY-MM-DD_CYCLE/
    ├── gfs_4_YYYYMMDD_CYCLE_000.grb2  (forecast hour 0)
    ├── gfs_4_YYYYMMDD_CYCLE_003.grb2  (forecast hour 3)
    ├── gfs_4_YYYYMMDD_CYCLE_006.grb2  (forecast hour 6)
    └── ... (one file per forecast hour)
```

**File Format**: GRIB2 (`.grb2`) - binary weather data format

**Example Output**:
- Folder: `gfs_dataset/gfs_2024-01-15_00/`
- 25 files (0, 3, 6, ... 72 hours = 25 files)
- Each file ~15-20 MB (region-filtered)

### **From One-hrly-gfs-TS.sh:**

**Directory Structure**:
```
gfs_grib/
└── YYYYMMDD_CYCLE/
    ├── YYYYMMDD.gfs.tCYCLEz.pgrb2.0p25.f000
    ├── YYYYMMDD.gfs.tCYCLEz.pgrb2.0p25.f001
    └── ... (hourly files)

time_series/
└── YYYYMMDD_CYCLE/
    ├── all_locations_ts.tsv          (combined data)
    ├── Dhaka_ts.tsv                  (location-specific)
    ├── Chittagong_ts.tsv
    └── ... (one file per location)
```

**Time Series File Format** (TSV):
- Columns: `name`, `latitude`, `longitude`, `forecast_hour`, `temperature_2m_c`, `pressure_msl_hpa`, `humidity_2m_percent`, `wind_speed_10m`, `wind_direction_10m`, etc.
- One row per location per forecast hour

---

## 🔄 GFS Cycle Explanation

**GFS Cycles**: 00Z, 06Z, 12Z, 18Z
- **00Z**: Run at midnight UTC (00:00 UTC)
- **06Z**: Run at 6 AM UTC (06:00 UTC)
- **12Z**: Run at noon UTC (12:00 UTC)
- **18Z**: Run at 6 PM UTC (18:00 UTC)

**Availability**:
- Each cycle takes ~4 hours to process
- 00Z available after 04Z
- 06Z available after 10Z
- 12Z available after 16Z
- 18Z available after 22Z

**Why Auto-Select?**
- Ensures you get the most recent available data
- Handles cases where requested cycle isn't ready yet
- Falls back to previous days if needed

---

## 🌍 Geographic Region

**Default Region**: South Asia
- **Longitude**: 68° to 105° E
- **Latitude**: 4° to 33° N
- **Covers**: India, Pakistan, Bangladesh, Sri Lanka, Nepal, Bhutan

**Why Filter by Region?**
- Full GFS files are huge (~500 MB per forecast hour)
- Regional filtering reduces to ~15-20 MB per file
- Faster downloads, less storage

---

## 🚀 How to Run

### **Option 1: Using main.py**
```bash
python main.py
```

### **Option 2: Using bash wrapper**
```bash
chmod +x gfs_downloader_v2.sh
./gfs_downloader_v2.sh
```

### **Option 3: Standalone downloader**
```bash
python gfs_downloader_v1.py
```

### **Option 4: Hourly time series**
```bash
chmod +x One-hrly-gfs-TS.sh
./One-hrly-gfs-TS.sh
```

---

## 📊 Data Variables

**Weather Variables Downloaded**:
- **Temperature**: 2-meter air temperature (°C)
- **Pressure**: Mean sea level pressure (hPa)
- **Humidity**: 2-meter relative humidity (%)
- **Wind**: 10-meter U/V components, speed (m/s), direction (°)
- **Precipitation**: Precipitation rate (mm/h)
- **Wind Gust**: Surface wind gust (m/s)
- **Dewpoint**: 2-meter dewpoint temperature (°C)

---

## ⚙️ Technical Details

### **Technologies Used**:
- **Python 3**: Main programming language
- **requests**: HTTP library for downloading
- **ThreadPoolExecutor**: Parallel downloading
- **CDO**: Climate Data Operators (for time series extraction)
- **pandas**: Data processing (for time series)
- **openpyxl**: Excel file reading

### **Data Source**:
- **NOAA NOMADS**: https://nomads.ncep.noaa.gov/
- **GFS Model**: 0.25° resolution (GFS 0p25)
- **Data Format**: GRIB2 (Gridded Binary Format 2)

### **Performance**:
- **Download Speed**: ~2-5 files/minute (depends on network)
- **File Size**: ~15-20 MB per file (region-filtered)
- **Total for 3 days**: ~375-500 MB (25 files × 3-hour increment)

---

## 🔍 Key Differences Between Scripts

| Feature | main.py + utils.py | gfs_downloader_v1.py | One-hrly-gfs-TS.sh |
|---------|-------------------|---------------------|-------------------|
| **Purpose** | Basic downloader | Enhanced downloader | Hourly + time series |
| **Progress Tracking** | Basic | Advanced with counters | Basic |
| **File Validation** | No | Yes | No |
| **Retry Logic** | Basic | Advanced | Basic |
| **Forecast Increment** | 3 hours | 3 hours | 1 hour |
| **Time Series Output** | No | No | Yes |
| **Location Extraction** | No | No | Yes |

---

## 💡 Use Cases

1. **Weather Forecasting**: Download GFS data for weather prediction models
2. **Climate Research**: Analyze historical and forecast weather patterns
3. **Agricultural Planning**: Get weather forecasts for crop planning
4. **Disaster Management**: Monitor extreme weather events
5. **Renewable Energy**: Forecast wind/solar conditions

---

## ⚠️ Important Notes

1. **Internet Required**: Downloads from NOAA servers (requires stable connection)
2. **Storage Space**: Each 3-day forecast needs ~400-500 MB
3. **Time Dependency**: GFS cycles have specific availability windows
4. **Geographic Region**: Currently configured for South Asia (can be modified)
5. **File Format**: GRIB2 files require specialized tools (CDO, wgrib2) to read

---

## 🛠️ Customization

To change the geographic region, modify these parameters in `main.py`:
```python
gfs_left_lon = 68    # Western boundary
gfs_right_lon = 105  # Eastern boundary
gfs_top_lat = 33     # Northern boundary
gfs_bottom_lat = 4   # Southern boundary
```

To change forecast duration:
```python
duration = 3  # days
```

To change download increment:
```python
gfs_download_increment = 3  # hours (1 = hourly, 3 = 3-hourly)
```

---

## 📝 Summary

This system is a **weather data automation tool** that:
1. ✅ Downloads GFS weather forecast data from NOAA
2. ✅ Automatically selects the best available forecast cycle
3. ✅ Downloads data for a specific geographic region
4. ✅ Uses parallel processing for fast downloads
5. ✅ Can extract time series data for specific locations
6. ✅ Saves data in standard formats (GRIB2, TSV)

**Main Workflow**: Configure → Select Cycle → Generate URLs → Download → Save Files

