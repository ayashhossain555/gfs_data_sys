#!/bin/bash 
# Description: Automated WRF simulation script - fully automatic

# --- Configuration ---
export HOME=/home/msa/GFS_DATA
export GRIBDIR="${HOME}/gfs_grib"  
export TSDIR="${HOME}/time_series"  
export SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # Get script directory
PARALLEL_DOWNLOADS=4

#set -euo pipefail

# --- GFS Configuration ---
GFS_CYCLES=(18 12 06 00)
# A buffer of 5 hours is standard to allow GFS to be processed.
GFS_BUFFER_HOURS=4
# Default forecast length if not specified elsewhere.
DEFAULT_FC_LENGTH=48

# Function to determine the latest GFS run date and cycle
determine_gfs_run() {
    # Determine the date and time considering the buffer.
    local check_datetime=$(date -u -d "-${GFS_BUFFER_HOURS} hours" +"%Y%m%d %H")
    local check_date=$(echo "${check_datetime}" | cut -d' ' -f1)
    local check_time=$(echo "${check_datetime}" | cut -d' ' -f2)
    local cycle=""

    for c in "${GFS_CYCLES[@]}"; do
        if (( 10#$check_time >= 10#$c )); then
            cycle="$c"
            break
        fi
    done

    if [[ -z "$cycle" ]]; then
        check_date=$(date -u -d "-1 day" +"%Y%m%d")
        cycle="18"
    fi

    echo "${check_date} ${cycle}"
}

# Function to calculate start and end dates/times
calculate_dates() {
    local dd=$1
    local t=$2
    local D=$3

    local sDate=$(date -u -d "${dd} ${t}Z" "+%Y-%m-%d_%H:00:00")
    local eDate=$(date -u -d "${dd} ${t}Z + ${D} hours" "+%Y-%m-%d_%H:00:00")

    local SY=$(date -u -d "${dd} ${t}Z" "+%Y")
    local SM=$(date -u -d "${dd} ${t}Z" "+%m")
    local SD=$(date -u -d "${dd} ${t}Z" "+%d")
    local eh=$(date -u -d "${dd} ${t}Z + ${D} hours" "+%H")
    local EY=$(date -u -d "${dd} ${t}Z + ${D} hours" "+%Y")
    local EM=$(date -u -d "${dd} ${t}Z + ${D} hours" "+%m")
    local ED=$(date -u -d "${dd} ${t}Z + ${D} hours" "+%d")
    
    local bd="${SY}${SM}${SD}"
    local bdy="${SY}${SM}${SD}_${t}"

    echo "${sDate}" "${eDate}" "${SY}" "${SM}" "${SD}" "${EY}" "${EM}" "${ED}" "${eh}" "${bd}" "${bdy}"
}

# Function to download GFS data using parallel curl
download_grib_data() {
    local grib_dir="${GRIBDIR}"
    local bd=$1
    local t=$2
    local D=$3
    local bdy="${bd}_${t}"

    echo 'Data Download...' >&2
    mkdir -p "${grib_dir}/${bdy}"
    cd "${grib_dir}/${bdy}" || exit 1
    rm -f *
    
    local url_base="https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25_1hr.pl?dir=%2Fgfs.${bd}%2F${t}%2Fatmos&file=gfs.t${t}z.pgrb2.0p25.f"

    for h in $(seq -w 000 1 "${D}"); do
        local url="${url_base}${h}&var_APCP=on&var_DPT=on&var_GUST=on&var_PRATE=on&var_PRES=on&var_PRMSL=on&var_RH=on&var_SPFH=on&var_TMP=on&var_UGRD=on&var_VGRD=on&lev_2_m_above_ground=on&lev_10_m_above_ground=on&lev_surface=on&lev_mean_sea_level=on&subregion=&toplat=27&leftlon=86.5&rightlon=94&bottomlat=20"
        local filename="${bd}.gfs.t${t}z.pgrb2.0p25.f${h}"
        echo "curl --retry-all-errors -C - -m 900 -S -o \"${filename}\" \"${url}\""
    done | parallel --bar -j 4 || { echo "ERROR: Download failed!" >&2; exit 1; }

    echo "Download complete." >&2
    cd - >/dev/null
    
    # Return ONLY the directory path (no other output)
    echo "${grib_dir}/${bdy}"
}

# Function to find locations file
find_locations_file() {
    local possible_paths=(
        "locations.xlsx"
        "./locations.xlsx"
        "${SCRIPT_DIR}/locations.xlsx"
        "${HOME}/locations.xlsx"
        "/home/msa/locations.xlsx"
    )
    
    for path in "${possible_paths[@]}"; do
        if [[ -f "$path" ]]; then
            echo "$path"
            return 0
        fi
    done
    echo ""
    return 1
}

# Function to read locations from Excel and create a temporary file
read_locations_from_excel() {
    local locations_file=$1
    local temp_file=$2
    
    echo "Looking for locations file: $locations_file" >&2
    
    if [[ ! -f "$locations_file" ]]; then
        echo "ERROR: Locations file not found: $locations_file" >&2
        echo "Available files in current directory:" >&2
        ls -la ./*.xlsx 2>/dev/null || echo "No .xlsx files found" >&2
        return 1
    fi
    
    python3 - "$locations_file" "$temp_file" << 'EOF'
import sys
import pandas as pd
import os
import json

def read_locations_from_excel(file_path, output_file):
    """Reads locations from Excel file and saves to JSON."""
    print(f"Attempting to read locations from: {os.path.abspath(file_path)}")
    
    # Check if file exists
    if not os.path.exists(file_path):
        print(f"ERROR: File does not exist: {file_path}")
        return False
    
    # Check file size
    file_size = os.path.getsize(file_path)
    if file_size == 0:
        print(f"ERROR: File is empty: {file_path}")
        return False
    
    try:
        # Try to read the Excel file
        df = pd.read_excel(file_path)
        print(f"Successfully read Excel file with {len(df)} rows and {len(df.columns)} columns")
        print(f"Columns: {list(df.columns)}")
        
        # Check required columns
        required_columns = ['name', 'lat', 'lon']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            print(f"ERROR: Missing required columns: {missing_columns}")
            print(f"Available columns: {list(df.columns)}")
            return False
        
        locations = df.to_dict('records')
        print(f"Successfully read {len(locations)} locations from {file_path}")
        
        # Print sample of locations
        print("Sample locations:")
        for i, loc in enumerate(locations[:3]):
            print(f"  {i+1}. {loc['name']}: lat={loc['lat']}, lon={loc['lon']}")
        if len(locations) > 3:
            print(f"  ... and {len(locations) - 3} more")
        
        # Save to JSON file
        with open(output_file, 'w') as f:
            json.dump(locations, f, indent=2)
        print(f"Locations saved to: {output_file}")
            
        return True
        
    except FileNotFoundError:
        print(f"ERROR: Excel file not found: {file_path}")
        return False
    except ImportError as e:
        print(f"ERROR: Missing dependency - {e}")
        print("Please install: pip3 install pandas openpyxl")
        return False
    except Exception as e:
        print(f"ERROR reading Excel file: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python script.py <input_excel> <output_json>")
        sys.exit(1)
        
    file_path = sys.argv[1]
    output_file = sys.argv[2]
    success = read_locations_from_excel(file_path, output_file)
    sys.exit(0 if success else 1)
EOF
}

# Function to convert GRIB to time series
convert_ts() {
    local grib_dir=$1
    local ts_dir=$2
    local locations_file=$3
    
    python3 - "$grib_dir" "$ts_dir" "$locations_file" << 'EOF'
import os
import glob
import pandas as pd
import numpy as np
import subprocess
import multiprocessing as mp
from functools import partial
import sys
import json

# Define default locations globally accessible to all functions if Excel file is missing
DEFAULT_LOCATIONS = [
    {'name': 'Burigoailni', 'lat': 22.244278, 'lon': 89.24925},
    {'name': 'Chuna_01', 'lat': 22.230444, 'lon': 89.162028},
    {'name': 'Dhaka', 'lat': 23.8103, 'lon': 90.4125},
    {'name': 'Chittagong', 'lat': 22.3569, 'lon': 91.7832},
    {'name': 'Khulna', 'lat': 22.8456, 'lon': 89.5403},
    {'name': 'Rajshahi', 'lat': 24.3745, 'lon': 88.6042},
    {'name': 'Sylhet', 'lat': 24.8949, 'lon': 91.8687},
    {'name': 'Barisal', 'lat': 22.7010, 'lon': 90.3535},
    {'name': 'Rangpur', 'lat': 25.7439, 'lon': 89.2752}
]

def load_locations(locations_file):
    """Load locations from JSON file or use defaults."""
    locations = []
    
    if locations_file and os.path.exists(locations_file):
        try:
            with open(locations_file, 'r') as f:
                locations = json.load(f)
            print(f"Loaded {len(locations)} locations from {locations_file}")
        except Exception as e:
            print(f"Error loading locations from {locations_file}: {e}")
            locations = DEFAULT_LOCATIONS
    else:
        print("No locations file provided or file not found, using default locations")
        locations = DEFAULT_LOCATIONS
    
    return locations

def extract_simple(file_path, variable, lat, lon):
    """Simple extraction using system call to CDO"""
    try:
        cmd = f"cdo -s -output -selname,{variable} -remapnn,lon={lon}/lat={lat} {file_path}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)

        if result.returncode == 0 and result.stdout.strip():
            value = result.stdout.strip()
            # Simple cleaning
            value = ''.join(c for c in value if c.isdigit() or c in '.-')
            if value:
                return float(value)
        return None
    except:
        return None

def process_file_for_all_locations(file_path, locations):
    """Processes a single GRIB file for all locations and returns a list of records."""
    filename = os.path.basename(file_path)
    try:
        forecast_hour = int(filename.split('.')[-1].replace('f', ''))
    except ValueError:
        print(f"Skipping malformed filename: {filename}")
        return []

    records = []

    for location in locations:
        name = location['name']
        lat = location['lat']
        lon = location['lon']

        # Extract variables simply
        temp_k = extract_simple(file_path, '2t', lat, lon)

        if temp_k is not None and 100 < temp_k < 350:
            # Extract other variables
            pressure_pa = extract_simple(file_path, 'prmsl', lat, lon)
            humidity = extract_simple(file_path, '2r', lat, lon)
            u_wind = extract_simple(file_path, '10u', lat, lon)
            v_wind = extract_simple(file_path, '10v', lat, lon)
            wind_gust = extract_simple(file_path, 'gust', lat, lon)
            dewpoint_k = extract_simple(file_path, '2d', lat, lon)
            surface_pressure_pa = extract_simple(file_path, 'sp', lat, lon)
            precip_rate = extract_simple(file_path, 'prate', lat, lon)

            # Convert units
            temp_c = round(temp_k - 273.15, 1)
            dewpoint_c = round(dewpoint_k - 273.15, 1) if dewpoint_k else None
            pressure_hpa = round(pressure_pa / 100, 1) if pressure_pa else None
            surface_pressure_hpa = round(surface_pressure_pa / 100, 1) if surface_pressure_pa else None

            precip_mmh = round(precip_rate * 3600, 3) if precip_rate is not None and precip_rate >= 0 else 0.0

            # Wind calculations
            wind_speed = None
            wind_direction = None
            if u_wind is not None and v_wind is not None:
                wind_speed = round(np.sqrt(u_wind**2 + v_wind**2), 1)
                direction_rad = np.arctan2(v_wind, u_wind)
                wind_direction = round((270 - np.degrees(direction_rad)) % 360, 1)

            record = {
                'name': name,
                'latitude': lat,
                'longitude': lon,
                'forecast_hour': forecast_hour,
                'temperature_2m_c': temp_c,
                'pressure_msl_hpa': pressure_hpa,
                'humidity_2m_percent': humidity,
                'wind_speed_10m': wind_speed,
                'wind_direction_10m': wind_direction,
                'wind_gust_surface': wind_gust,
                'u_wind_10m': u_wind,
                'v_wind_10m': v_wind,
                'dewpoint_2m_c': dewpoint_c,
                'pressure_surface_hpa': surface_pressure_hpa,
                'precip_rate_mmh': precip_mmh
            }
            records.append(record)

    return records

def main():
    if len(sys.argv) < 4:
        print("Usage: python script.py <grib_directory> <ts_directory> <locations_file>")
        return

    grib_dir = sys.argv[1]
    ts_base_dir = sys.argv[2]
    locations_file = sys.argv[3]

    # Load locations
    locations = load_locations(locations_file)

    print(f"Processing for {len(locations)} locations:")
    for loc in locations:
        print(f"  - {loc['name']}: ({loc['lat']}, {loc['lon']})")

    print(f"GRIB directory: {grib_dir}")
    print(f"Time series base directory: {ts_base_dir}")

    # Check if GRIB directory exists
    if not os.path.exists(grib_dir):
        print(f"Error: GRIB directory does not exist: {grib_dir}")
        return

    # Change to GRIB directory
    original_dir = os.getcwd()
    os.chdir(grib_dir)
    
    # Clean up indices
    for f in glob.glob("*.idx"):
        os.remove(f)

    # Get all forecast files
    grib_files = sorted(glob.glob('*.pgrb2.0p25.f*'))
    print(f"Found {len(grib_files)} GRIB files in {grib_dir}")

    if not grib_files:
        print("No GRIB files found. Check your file path and names.")
        return

    # Determine output directory name from first file
    first_file = grib_files[0]
    dt = first_file.split(".")
    d = dt[0]  # Date YYYYMMDD
    c = dt[2]  # Cycle tCCz
    cycl = c[1:3]  # Cycle CC
    output_dir_name = f'{d}_{cycl}'
    ts_output_dir = os.path.join(ts_base_dir, output_dir_name)
    
    # Create time series directory
    os.makedirs(ts_output_dir, exist_ok=True)
    print(f"Time series will be saved in: {ts_output_dir}")

    # Use multiprocessing Pool
    num_processes = min(mp.cpu_count() - 2, len(grib_files))
    print(f"Starting parallel processing with {num_processes} cores...")

    # Use functools.partial to freeze the 'locations' argument
    partial_process = partial(process_file_for_all_locations, locations=locations)

    all_data = []
    with mp.Pool(processes=num_processes) as pool:
        # Map the function to all grib files
        results = pool.map(partial_process, grib_files)

    # Flatten the list of lists
    for file_records in results:
        all_data.extend(file_records)

    # Change to time series output directory for saving results
    os.chdir(ts_output_dir)

    # Create DataFrame and save data
    if all_data:
        df = pd.DataFrame(all_data)

        # Save combined data
        combined_file = 'all_locations_ts.tsv'
        df.to_csv(combined_file, index=False, sep='\t')
        print(f"\n✓ Saved combined data: {len(df)} records to {combined_file}")

        # Save individual name files
        processed_names = df['name'].unique()
        for name in processed_names:
            name_df = df[df['name'] == name]
            if len(name_df) > 0:
                individual_file = f'{name}_ts.tsv'
                name_df.to_csv(individual_file, index=False, sep='\t')
                print(f"✓ Saved {individual_file}: {len(name_df)} records")

        # Summary
        print(f"\nProcessed {len(all_data)} total records")
        print(f"Forecast hours: {df['forecast_hour'].min()} to {df['forecast_hour'].max()}")
        print(f"GRIB data location: {grib_dir}")
        print(f"Time series location: {ts_output_dir}")
        
        # Create a README file with information
        with open('processing_info.txt', 'w') as f:
            f.write(f"GFS Data Processing Information\n")
            f.write(f"==============================\n")
            f.write(f"Date: {d}\n")
            f.write(f"Cycle: {cycl}Z\n")
            f.write(f"GRIB source: {grib_dir}\n")
            f.write(f"Time series: {ts_output_dir}\n")
            f.write(f"Total records: {len(all_data)}\n")
            f.write(f"Forecast hours: {df['forecast_hour'].min()} to {df['forecast_hour'].max()}\n")
            f.write(f"Locations processed: {len(processed_names)}\n")
            f.write(f"Processing time: {pd.Timestamp.now()}\n")
    else:
        print("No data extracted")

    # Return to original directory
    os.chdir(original_dir)

if __name__ == "__main__":
    main()
EOF
}

main() {
    TIMEFORMAT='Total Time= %0lR.'
    time {
        # 1. Determine the latest GFS cycle.
        read -r GFS_DATE GFS_CYCLE <<<"$(determine_gfs_run)"
        local FC_LENGTH=${DEFAULT_FC_LENGTH}
        echo "Using latest available GFS: ${GFS_DATE} ${GFS_CYCLE}Z for ${FC_LENGTH} hours."

        # 2. Calculate dates based on the determined cycle.
        read -r sDate eDate SY SM SD EY EM ED eh bd bdy <<<"$(calculate_dates "${GFS_DATE}" "${GFS_CYCLE}" "${FC_LENGTH}")"
        echo "Start: ${sDate}, End: ${eDate}"
        
        # Create folder names
        GRIB_FOLDER="${bd}_${GFS_CYCLE}"
        TS_FOLDER="${bd}_${GFS_CYCLE}"
        
        echo "GRIB folder: ${GRIBDIR}/${GRIB_FOLDER}"
        echo "Time series folder: ${TSDIR}/${TS_FOLDER}"

        # 3. Download GRIB data.
        echo "Starting GRIB data download..."
        GRIB_DOWNLOAD_DIR=$(download_grib_data "${bd}" "${GFS_CYCLE}" "${FC_LENGTH}")
        echo "GRIB data downloaded to: ${GRIB_DOWNLOAD_DIR}"
        
        # 4. Convert to time series
        echo "Converting GRIB data to time series..."
        
        # Create time series base directory if it doesn't exist
        mkdir -p "${TSDIR}"
        
        # Find and read locations file
        echo "Looking for locations file..."
        LOCATIONS_FILE=$(find_locations_file)
        
        local TEMP_LOCATIONS_FILE=""
        if [[ -n "$LOCATIONS_FILE" && -f "$LOCATIONS_FILE" ]]; then
            echo "Found locations file: $LOCATIONS_FILE"
            
            # Create temporary JSON file for locations
            TEMP_LOCATIONS_FILE="/tmp/locations_$$.json"  # Use PID to make unique
            if read_locations_from_excel "$LOCATIONS_FILE" "$TEMP_LOCATIONS_FILE"; then
                echo "Successfully read locations from Excel file"
            else
                echo "Failed to read locations from Excel, will use default locations"
                TEMP_LOCATIONS_FILE=""
            fi
        else
            echo "No locations.xlsx file found, will use default locations"
        fi
        
        # Convert to time series
        convert_ts "${GRIB_DOWNLOAD_DIR}" "${TSDIR}" "$TEMP_LOCATIONS_FILE"
        
        # Clean up temporary file
        if [[ -n "$TEMP_LOCATIONS_FILE" && -f "$TEMP_LOCATIONS_FILE" ]]; then
            rm -f "$TEMP_LOCATIONS_FILE"
        fi
        
        # Don't cleanup GRIB files - keep them in gfs_grib folder
        echo "GRIB files preserved in: ${GRIB_DOWNLOAD_DIR}"
        echo "Time series saved in: ${TSDIR}/${TS_FOLDER}"
        
        echo
        echo ' -----------END-----------  '
        echo "Summary:"
        echo "  GRIB Data: ${GRIBDIR}/${GRIB_FOLDER}"
        echo "  Time Series: ${TSDIR}/${TS_FOLDER}"
        if [[ -n "$LOCATIONS_FILE" ]]; then
            echo "  Locations Source: $LOCATIONS_FILE"
        else
            echo "  Locations Source: Default locations"
        fi
    }
}

# Run main function
main "$@"
