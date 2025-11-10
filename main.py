#!/usr/bin/env python
""" 
WRF-ARW Model & GFS Automation System using Python 3
"""
import os
from datetime import datetime, timedelta
import time
import utils

# Arguments
gfsout_folder_path = os.path.join(os.getcwd(), "gfs_dataset")  # Path to GFS data folder
os.makedirs(gfsout_folder_path, exist_ok=True)
gfs_num_workers         = 7     # Number of workers will be assigned to download gfs concurrently
gfs_download_increment  = 3     # set to 1 if you want to download gfs dataset for every forecast hours
gfs_left_lon            = 68    # -180 to 180
gfs_right_lon           = 105   # -180 to 180
gfs_top_lat             = 33    # -90 to 90
gfs_bottom_lat          = 4     # -90 to 90
duration                = 3     # length of simulation days
num_proc                = 7     # number of CPU cores will be used 
auto_select_gfs_cycle   = True  # Set to True to auto-select best GFS cycle

# Get current time when script is executed
start_time = time.time()

print("🚀 WRF-ARW Model & GFS Automation System")
print("=" * 50)

# Set initial start_date, end_date, and forecast_time
initial_start_date = datetime.today() - timedelta(days=1)
initial_end_date = initial_start_date + timedelta(days=duration)
delta_in_seconds = (initial_end_date - initial_start_date).total_seconds()
gfs_forecast_time = int(delta_in_seconds / 3600)

print(f"📅 Initial period: {initial_start_date.strftime('%Y-%m-%d')} to {initial_end_date.strftime('%Y-%m-%d')}")
print(f"⏰ Forecast hours: {gfs_forecast_time}")
print(f"📍 Region: Lon {gfs_left_lon}-{gfs_right_lon}°, Lat {gfs_bottom_lat}-{gfs_top_lat}°")
print("-" * 50)

# Execute functions
if auto_select_gfs_cycle:
    # Use auto-cycle selection
    adjusted_date, selected_cycle = utils.download_gfs_auto(
        gfsout_folder_path, gfs_num_workers, initial_start_date.date(), 
        gfs_forecast_time, gfs_download_increment, 
        gfs_left_lon, gfs_right_lon, gfs_top_lat, gfs_bottom_lat
    )
    
    # Update dates based on what was actually downloaded
    start_date = adjusted_date
    end_date = start_date + timedelta(days=duration)
    
    print(f"📅 Final period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"🔄 Using auto-selected cycle: {selected_cycle}Z")
    
else:
    # Manual cycle selection
    selected_cycle = "00"
    start_date = initial_start_date.date()
    end_date = initial_end_date.date()
    
    print(f"🔄 Using manual cycle: {selected_cycle}Z")
    utils.download_gfs(gfsout_folder_path, gfs_num_workers, start_date, selected_cycle, 
                      gfs_forecast_time, gfs_download_increment, 
                      gfs_left_lon, gfs_right_lon, gfs_top_lat, gfs_bottom_lat)

print("-" * 50)
# Calculate execution time
end_time = time.time()
utils.calculate_execution_time(start_time, end_time)
end_time = time.time()
utils.calculate_execution_time(start_time, end_time)
