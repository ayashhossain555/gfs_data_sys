# GFS Data Download System - Linux Server Installation Guide

## 📋 Overview

This guide provides step-by-step instructions for installing and running the GFS (Global Forecast System) data download system on a Linux server. The system downloads weather forecast data from NOAA servers and can process it into time series for specific locations.

---

## 🎯 What This System Does

The system has **two main components**:

1. **GFS Data Downloader** (`main.py`, `gfs_downloader_v1.py`)
   - Downloads GFS weather forecast data from NOAA servers
   - Supports automatic selection of the best available forecast cycle
   - Downloads data for a specific geographic region
   - Uses parallel downloading for speed

2. **Hourly GFS to Time Series Converter** (`One-hrly-gfs-TS.sh`)
   - Downloads hourly GFS data
   - Extracts weather variables for specific locations
   - Converts GRIB (binary weather data) files to time series (TSV format)

---

## 📦 Prerequisites

Before installation, ensure your Linux server has:

- **Python 3.7+** (check with `python3 --version`)
- **pip3** (Python package manager)
- **Internet connection** (for downloading GFS data from NOAA servers)
- **At least 1 GB free disk space** (for downloaded data)
- **CDO (Climate Data Operators)** - Required only for time series conversion

### Check Prerequisites

```bash
# Check Python version
python3 --version

# Check pip
pip3 --version

# Check if CDO is installed (optional, only needed for time series)
cdo --version
```

---

## 🚀 Installation Steps

### Step 1: Clone the Repository

```bash
# Navigate to your desired installation directory
cd /home/your_username

# Clone the repository (replace with your actual repo URL)
git clone https://github.com/your-username/gfs_data_sys.git

# Navigate into the project directory
cd gfs_data_sys
```

### Step 2: Install System Dependencies

#### Install CDO (Required for time series conversion)

**For Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y cdo
```

**For CentOS/RHEL:**
```bash
sudo yum install -y cdo
# or for newer versions:
sudo dnf install -y cdo
```

**For other distributions:**
- Visit [CDO Installation Guide](https://code.mpimet.mpg.de/projects/cdo/wiki/Cdo#Documentation-Installation)

#### Install GNU Parallel (Optional, improves download speed for time series script)

**For Ubuntu/Debian:**
```bash
sudo apt-get install -y parallel
```

**For CentOS/RHEL:**
```bash
sudo yum install -y parallel
```

### Step 3: Set Up Python Virtual Environment

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
pip install -r requirements.txt
```

**Note:** The virtual environment must be activated each time you run the scripts. You'll see `(venv)` in your terminal prompt when it's active.

### Step 4: Make Scripts Executable

```bash
# Make shell scripts executable
chmod +x gfs_downloader_v2.sh
chmod +x One-hrly-gfs-TS.sh
chmod +x setup.sh
```

### Step 5: Verify Installation

```bash
# Test Python imports
python3 -c "import requests, pandas, openpyxl; print('All dependencies installed successfully!')"

# Test CDO (if installed)
cdo --version
```

---

## 📝 Configuration

### For Basic GFS Download (`main.py` or `gfs_downloader_v1.py`)

The download parameters are configured in the Python files. You can modify these values:

**In `main.py` (lines 13-21):**
```python
gfs_num_workers         = 7     # Number of parallel downloads
gfs_download_increment  = 3     # Hours between downloads (1 = hourly, 3 = 3-hourly)
gfs_left_lon            = 68    # Western longitude boundary
gfs_right_lon           = 105   # Eastern longitude boundary
gfs_top_lat             = 33    # Northern latitude boundary
gfs_bottom_lat          = 4     # Southern latitude boundary
duration                = 3     # Forecast length in days
auto_select_gfs_cycle   = True  # Auto-select best available cycle
```

**In `gfs_downloader_v1.py` (lines 18-31):**
Similar configuration in the `config` dictionary.

### For Time Series Conversion (`One-hrly-gfs-TS.sh`)

**Environment Variables** (can be modified in the script, lines 5-7):
```bash
export HOME=/home/msa/GFS_DATA          # Base directory
export GRIBDIR="${HOME}/gfs_grib"       # GRIB files storage
export TSDIR="${HOME}/time_series"      # Time series output
```

**Geographic Region** (line 82):
The script downloads data for a specific region. Modify the URL parameters:
- `toplat=27` - Northern boundary
- `leftlon=86.5` - Western boundary
- `rightlon=94` - Eastern boundary
- `bottomlat=20` - Southern boundary

**Forecast Length** (line 18):
```bash
DEFAULT_FC_LENGTH=48  # Forecast length in hours
```

**Locations File** (`locations.xlsx`):
- Create an Excel file with columns: `name`, `lat`, `lon`
- Place it in the project root directory
- If not provided, the script will use default locations

---

## 🏃 Running the System

### Option 1: Basic GFS Download (3-hourly data)

**Using main.py:**
```bash
# Activate virtual environment
source venv/bin/activate

# Run the downloader
python3 main.py
```

**Using gfs_downloader_v1.py (Enhanced version with progress tracking):**
```bash
# Activate virtual environment
source venv/bin/activate

# Run the enhanced downloader
python3 gfs_downloader_v1.py
```

**Using bash wrapper:**
```bash
# Activate virtual environment
source venv/bin/activate

# Run via bash script
./gfs_downloader_v2.sh
```

### Option 2: Hourly GFS Data with Time Series Conversion

```bash
# Activate virtual environment
source venv/bin/activate

# Run the hourly time series script
./One-hrly-gfs-TS.sh
```

**Note:** This script requires CDO to be installed.

---

## 📥 Input Parameters

### For Basic GFS Download

**No command-line arguments required** - all parameters are configured in the Python files:

- **Geographic Region**: Longitude and latitude boundaries (default: South Asia region)
- **Forecast Duration**: Number of days (default: 3 days)
- **Download Increment**: Hours between downloads (default: 3 hours)
- **Number of Workers**: Parallel download threads (default: 7)
- **Auto Cycle Selection**: Automatically finds the best available GFS cycle (default: True)

### For Time Series Conversion

**Required:**
- `locations.xlsx` (optional): Excel file with columns `name`, `lat`, `lon`
  - If not provided, default locations will be used
  - Place in project root directory

**Optional Environment Variables:**
- `HOME`: Base directory (default: `/home/msa/GFS_DATA`)
- `GRIBDIR`: GRIB files storage location
- `TSDIR`: Time series output location

---

## 📤 Expected Output

### From Basic GFS Download (`main.py` or `gfs_downloader_v1.py`)

**Directory Structure:**
```
gfs_dataset/
└── gfs_YYYY-MM-DD_CYCLE/
    ├── gfs_4_YYYYMMDD_CYCLE_000.grb2  (forecast hour 0)
    ├── gfs_4_YYYYMMDD_CYCLE_003.grb2  (forecast hour 3)
    ├── gfs_4_YYYYMMDD_CYCLE_006.grb2  (forecast hour 6)
    └── ... (one file per forecast hour)
```

**File Details:**
- **Format**: GRIB2 (`.grb2`) - binary weather data format
- **Size**: ~15-20 MB per file (region-filtered)
- **Total**: ~375-500 MB for 3-day forecast (25 files with 3-hour increment)
- **Example**: `gfs_dataset/gfs_2024-01-15_00/` contains 25 files

**Console Output:**
```
🚀 WRF-ARW Model & GFS Automation System
==================================================
📅 Initial period: 2024-01-14 to 2024-01-17
⏰ Forecast hours: 72
📍 Region: Lon 68-105°, Lat 4-33°
--------------------------------------------------
🔍 Searching for available GFS cycles...
✅ Found available cycle: 00Z for 2024-01-14
📁 GFS files will be saved in gfs_dataset/gfs_2024-01-14_00
📦 Total files to download: 25
✅ gfs_4_20240114_00_000.grb2 downloaded (18.5 MB) in 12 seconds
...
✅ All GFS files with cycle 00Z have been downloaded
⏱️  Process completed in 8.5 minutes
```

### From Time Series Conversion (`One-hrly-gfs-TS.sh`)

**Directory Structure:**
```
gfs_grib/
└── YYYYMMDD_CYCLE/
    ├── YYYYMMDD.gfs.tCYCLEz.pgrb2.0p25.f000
    ├── YYYYMMDD.gfs.tCYCLEz.pgrb2.0p25.f001
    └── ... (hourly files)

time_series/
└── YYYYMMDD_CYCLE/
    ├── all_locations_ts.tsv          (combined data for all locations)
    ├── Dhaka_ts.tsv                  (location-specific)
    ├── Chittagong_ts.tsv
    └── ... (one file per location)
```

**Time Series File Format (TSV):**
- **Columns**: `name`, `latitude`, `longitude`, `forecast_hour`, `temperature_2m_c`, `pressure_msl_hpa`, `humidity_2m_percent`, `wind_speed_10m`, `wind_direction_10m`, `wind_gust_surface`, `u_wind_10m`, `v_wind_10m`, `dewpoint_2m_c`, `pressure_surface_hpa`, `precip_rate_mmh`
- **Format**: Tab-separated values (TSV)
- **One row per location per forecast hour**

**Example Output:**
```
Using latest available GFS: 20240115 00Z for 48 hours.
Start: 2024-01-15_00:00:00, End: 2024-01-17_00:00:00
Data Download...
Download complete.
Processing for 9 locations:
  - Dhaka: (23.8103, 90.4125)
  - Chittagong: (22.3569, 91.7832)
  ...
Found 49 GRIB files in /home/msa/GFS_DATA/gfs_grib/20240115_00
Starting parallel processing with 6 cores...
✓ Saved combined data: 441 records to all_locations_ts.tsv
✓ Saved Dhaka_ts.tsv: 49 records
...
```

---

## 🔄 GFS Cycle Explanation

**GFS Cycles**: 00Z, 06Z, 12Z, 18Z
- **00Z**: Run at midnight UTC (00:00 UTC)
- **06Z**: Run at 6 AM UTC (06:00 UTC)
- **12Z**: Run at noon UTC (12:00 UTC)
- **18Z**: Run at 6 PM UTC (18:00 UTC)

**Availability:**
- Each cycle takes ~4 hours to process
- 00Z available after 04Z
- 06Z available after 10Z
- 12Z available after 16Z
- 18Z available after 22Z

**Auto-Selection:**
- The system automatically finds the most recent available cycle
- If the requested cycle isn't ready, it searches previous days
- Ensures you always get the latest available data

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

**To Change Region:**
Modify the longitude/latitude parameters in the Python files or bash script.

---

## ⚠️ Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'requests'"

**Solution:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall requirements
pip install -r requirements.txt
```

### Issue: "cdo: command not found"

**Solution:**
```bash
# Install CDO (see Step 2 in Installation)
sudo apt-get install -y cdo  # Ubuntu/Debian
# or
sudo yum install -y cdo       # CentOS/RHEL
```

### Issue: "Permission denied" when running scripts

**Solution:**
```bash
# Make scripts executable
chmod +x gfs_downloader_v2.sh
chmod +x One-hrly-gfs-TS.sh
```

### Issue: Download fails or times out

**Possible Causes:**
- Network connectivity issues
- NOAA server temporarily unavailable
- Firewall blocking connections

**Solutions:**
- Check internet connection: `ping nomads.ncep.noaa.gov`
- Try again later (NOAA servers may be under maintenance)
- Check firewall settings
- Increase timeout values in the code if needed

### Issue: "No cycles available"

**Solution:**
- This is normal if you're running the script during GFS processing times
- The system will automatically search previous days
- Wait a few hours and try again

### Issue: Locations file not found

**Solution:**
- Create `locations.xlsx` with columns: `name`, `lat`, `lon`
- Place it in the project root directory
- Or the script will use default locations if file is missing

---

## 📊 Data Variables

**Weather Variables Downloaded:**
- **Temperature**: 2-meter air temperature (°C)
- **Pressure**: Mean sea level pressure (hPa)
- **Humidity**: 2-meter relative humidity (%)
- **Wind**: 10-meter U/V components, speed (m/s), direction (°)
- **Precipitation**: Precipitation rate (mm/h)
- **Wind Gust**: Surface wind gust (m/s)
- **Dewpoint**: 2-meter dewpoint temperature (°C)

---

## 🔧 Automation (Optional)

### Set Up Cron Job for Automated Downloads

To run the downloader automatically at scheduled times:

```bash
# Edit crontab
crontab -e

# Add line to run daily at 2 AM UTC (adjust time as needed)
# Make sure to use full paths and activate virtual environment
0 2 * * * cd /home/your_username/gfs_data_sys && /home/your_username/gfs_data_sys/venv/bin/python3 /home/your_username/gfs_data_sys/main.py >> /home/your_username/gfs_data_sys/logs/download.log 2>&1
```

### Create a Systemd Service (Advanced)

Create `/etc/systemd/system/gfs-downloader.service`:

```ini
[Unit]
Description=GFS Data Downloader
After=network.target

[Service]
Type=oneshot
User=your_username
WorkingDirectory=/home/your_username/gfs_data_sys
ExecStart=/home/your_username/gfs_data_sys/venv/bin/python3 /home/your_username/gfs_data_sys/main.py
StandardOutput=append:/home/your_username/gfs_data_sys/logs/download.log
StandardError=append:/home/your_username/gfs_data_sys/logs/error.log

[Install]
WantedBy=multi-user.target
```

---

## 📚 Additional Resources

- **NOAA NOMADS Server**: https://nomads.ncep.noaa.gov/
- **GFS Documentation**: https://www.ncep.noaa.gov/products/gfs/
- **CDO Documentation**: https://code.mpimet.mpg.de/projects/cdo/
- **GRIB Format**: https://www.wmo.int/pages/prog/www/WDM/Guides/Guide-binary-2.html

---

## 🆘 Support

If you encounter issues not covered in this guide:

1. Check the console output for error messages
2. Verify all prerequisites are installed
3. Ensure virtual environment is activated
4. Check network connectivity to NOAA servers
5. Review the code comments in the Python files for additional details

---

## 📝 Summary

**Quick Start:**
```bash
# 1. Clone repository
git clone <your-repo-url>
cd gfs_data_sys

# 2. Install dependencies
sudo apt-get install -y cdo parallel  # Ubuntu/Debian
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Make scripts executable
chmod +x *.sh

# 4. Run
python3 main.py                    # Basic download
# or
./One-hrly-gfs-TS.sh              # Hourly with time series
```

**Output Locations:**
- Basic download: `gfs_dataset/`
- Time series: `time_series/` (if using One-hrly-gfs-TS.sh)
- GRIB files: `gfs_grib/` (if using One-hrly-gfs-TS.sh)

---

**Last Updated**: 2024
**Version**: 1.0

