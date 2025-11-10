import os
import sys
import re
import subprocess
import requests
import time
from datetime import date, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# =============================================================================
# GFS DOWNLOAD FUNCTIONS
# =============================================================================

def generate_url(folder_path: str, start_date: date, issued_time: str, forecast_time: int, increment: int, left_lon: float, right_lon: float, top_lat: float, bottom_lat: float):
    if forecast_time > 384:
        sys.exit("Error: Forecast time can't be more than 384")
    
    base_url = "https://nomads.ncep.noaa.gov/cgi-bin/"
    year  = str(start_date.year)
    month = str("%02d" % (start_date.month))
    day   = str("%02d" % (start_date.day))

    # Generate list of url, filename, and filepath based on the length of forecast time
    list_url = [f"{base_url}filter_gfs_0p25.pl?file=gfs.t{issued_time}z.pgrb2.0p25.f" + "%03d" % hour + f"&all_lev=on&all_var=on&subregion=&leftlon={str(left_lon)}&rightlon={str(right_lon)}&toplat={str(top_lat)}&bottomlat={str(bottom_lat)}&dir=%2Fgfs.{year}{month}{day}%2F{issued_time}%2Fatmos" for hour in range(0, forecast_time + 1, increment)]
    list_filename = [f"gfs_4_{year}{month}{day}_{issued_time}_" + "%03d" % hour + ".grb2" for hour in range(0, forecast_time + 1, increment)]
    list_filepath = [f"{folder_path}/{filename}" for filename in list_filename]

    return zip(list_url, list_filename, list_filepath)

def download_worker(data):
    if not os.path.exists(data[2]):
        start_time = time.time()
        try:
            response = requests.get(data[0], timeout=60)
            if response.status_code == 200:
                with open(data[2], "wb") as f:
                    f.write(response.content)
                end_time = time.time()
                file_size = len(response.content) / (1024 * 1024)  # Size in MB
                print(f"✅ {data[1]} downloaded ({file_size:.1f} MB) in {int(end_time - start_time)} seconds")
            else:
                print(f"❌ {data[1]} failed - HTTP {response.status_code}")
        except Exception as e:
            print(f"❌ {data[1]} failed - {str(e)}")
    else:
        file_size = os.path.getsize(data[2]) / (1024 * 1024)
        print(f"📁 {data[1]} already exists ({file_size:.1f} MB)")

def download_gfs(path: str, n_worker: int, start_date: date, issued_time: str, forecast_time: int, increment: int, left_lon: float, right_lon: float, top_lat: float, bottom_lat: float):
    formatted_date = start_date.strftime("%Y-%m-%d")
    folder_path = f"{path}/gfs_{formatted_date}_{issued_time}"
    if not(os.path.isdir(folder_path)):
        os.makedirs(folder_path)
    print(f"GFS files will be saved in {folder_path}")
    
    data = list(generate_url(folder_path, start_date, issued_time, forecast_time, increment, left_lon, right_lon, top_lat, bottom_lat))
    print(f"Downloading {len(data)} files...")
    
    with ThreadPoolExecutor(max_workers=n_worker) as executor:
        executor.map(download_worker, data)
    print(f"All GFS files with issued time {issued_time}Z has been downloaded")

# =============================================================================
# CYCLE SELECTION FUNCTIONS - FIXED VERSION
# =============================================================================

def get_available_cycles():
    """
    Get available GFS cycles for the current date
    Returns list of available cycle times (00, 06, 12, 18)
    """
    current_utc = datetime.utcnow()
    current_hour = current_utc.hour
    
    # Define available cycles based on current UTC time
    # GFS cycles are typically available ~4 hours after cycle time
    available_cycles = []
    
    if current_hour >= 4:  # 00Z cycle available after 04Z
        available_cycles.append("00")
    if current_hour >= 10:  # 06Z cycle available after 10Z
        available_cycles.append("06")
    if current_hour >= 16:  # 12Z cycle available after 16Z
        available_cycles.append("12")
    if current_hour >= 22:  # 18Z cycle available after 22Z
        available_cycles.append("18")
    
    # If no current cycles available, use previous day's 18Z cycle
    if not available_cycles:
        available_cycles.append("18")
    
    return available_cycles

def get_latest_cycle():
    """
    Get the latest available GFS cycle
    """
    available_cycles = get_available_cycles()
    return available_cycles[-1]  # Return the latest cycle

def check_cycle_availability(start_date: date, cycle: str):
    """
    Check if a specific cycle is available on the server
    """
    base_url = "https://nomads.ncep.noaa.gov/cgi-bin/"
    year = start_date.strftime("%Y")
    month = start_date.strftime("%m")
    day = start_date.strftime("%d")
    
    # Check multiple forecast hours to ensure cycle is fully available
    check_urls = [
        f"{base_url}filter_gfs_0p25.pl?file=gfs.t{cycle}z.pgrb2.0p25.f000&all_lev=on&all_var=on&subregion=&leftlon=0&rightlon=1&toplat=1&bottomlat=0",
        f"{base_url}filter_gfs_0p25.pl?file=gfs.t{cycle}z.pgrb2.0p25.f003&all_lev=on&all_var=on&subregion=&leftlon=0&rightlon=1&toplat=1&bottomlat=0"
    ]
    
    for check_url in check_urls:
        try:
            response = requests.head(check_url, timeout=15)
            if response.status_code != 200:
                return False
        except:
            return False
    
    return True

def auto_select_cycle(start_date: date):
    """
    Automatically select the best available cycle - FIXED VERSION
    Returns cycle string and adjusted start_date if needed
    """
    print("🔍 Searching for available GFS cycles...")
    
    # First try the latest cycles for the requested date (from latest to earliest)
    for cycle in reversed(["18", "12", "06", "00"]):
        if check_cycle_availability(start_date, cycle):
            print(f"✅ Found available cycle: {cycle}Z for {start_date}")
            return cycle, start_date
    
    # If no cycles available for requested date, try previous days
    print(f"⚠️  No cycles available for {start_date}, searching previous days...")
    
    for days_back in range(1, 4):  # Try up to 3 days back
        previous_date = start_date - timedelta(days=days_back)
        for cycle in reversed(["18", "12", "06", "00"]):  # Try latest cycles first
            if check_cycle_availability(previous_date, cycle):
                print(f"✅ Found available cycle: {cycle}Z for {previous_date} ({days_back} day(s) prior)")
                return cycle, previous_date  # Return the ACTUAL date we found data for
    
    # If server checks failed, use intelligent fallback based on current UTC time
    current_utc = datetime.utcnow()
    current_hour = current_utc.hour
    current_date = current_utc.date()
    
    # Determine which cycle should be available based on current UTC time
    if current_hour >= 22:  # 18Z should be available
        fallback_cycle = "18"
        fallback_date = current_date
    elif current_hour >= 16:  # 12Z should be available
        fallback_cycle = "12" 
        fallback_date = current_date
    elif current_hour >= 10:  # 06Z should be available
        fallback_cycle = "06"
        fallback_date = current_date
    elif current_hour >= 4:   # 00Z should be available
        fallback_cycle = "00"
        fallback_date = current_date
    else:  # Before 04Z, use previous day's 18Z
        fallback_cycle = "18"
        fallback_date = current_date - timedelta(days=1)
    
    # If our fallback date is different from requested start_date, use it
    if fallback_date != start_date:
        print(f"⚠️  Using fallback: {fallback_cycle}Z for {fallback_date} (current UTC: {current_utc.strftime('%Y-%m-%d %H:%M')})")
        return fallback_cycle, fallback_date
    else:
        print(f"⚠️  Using fallback: {fallback_cycle}Z for {start_date}")
        return fallback_cycle, start_date

def download_gfs_auto(path: str, n_worker: int, start_date: date, forecast_time: int, increment: int, left_lon: float, right_lon: float, top_lat: float, bottom_lat: float):
    """
    Download GFS data with automatic cycle selection
    """
    # Auto-select the best available cycle
    selected_cycle, adjusted_date = auto_select_cycle(start_date)
    
    formatted_date = adjusted_date.strftime("%Y-%m-%d")
    folder_path = f"{path}/gfs_{formatted_date}_{selected_cycle}"
    if not(os.path.isdir(folder_path)):
        os.makedirs(folder_path)
    
    print(f"📅 Using GFS cycle: {selected_cycle}Z for date: {formatted_date}")
    print(f"📁 GFS files will be saved in {folder_path}")
    print(f"⏰ Forecast hours: 0 to {forecast_time} with {increment}h increments")
    
    data = list(generate_url(folder_path, adjusted_date, selected_cycle, forecast_time, increment, left_lon, right_lon, top_lat, bottom_lat))
    print(f"📦 Total files to download: {len(data)}")
    
    with ThreadPoolExecutor(max_workers=n_worker) as executor:
        executor.map(download_worker, data)
    print(f"✅ All GFS files with cycle {selected_cycle}Z have been downloaded")
    
    return adjusted_date, selected_cycle

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def calculate_execution_time(start: float, stop: float):
    duration = stop - start
    if duration < 60:
        print(f"⏱️  Process completed in {duration:.1f} seconds")
    elif duration < 3600:
        print(f"⏱️  Process completed in {duration/60:.1f} minutes")
    else:
        print(f"⏱️  Process completed in {duration/3600:.1f} hours")
