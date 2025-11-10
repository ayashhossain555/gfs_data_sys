#!/usr/bin/env python
"""
Ultra-Fast GFS Downloader with Progress Counter - Fixed Version
"""
import os
import sys
import time
import requests
from datetime import datetime, timedelta, date
from concurrent.futures import ThreadPoolExecutor, as_completed

class FastGFSDownloader:
    def __init__(self):
        self.gfsout_folder = os.path.join(os.getcwd(), "gfs_dataset")
        os.makedirs(self.gfsout_folder, exist_ok=True)
        
        # Optimized settings
        self.config = {
            'num_workers': 10,
            'download_increment': 3,
            'left_lon': 68,
            'right_lon': 105,
            'top_lat': 33,
            'bottom_lat': 4,
            'duration': 3,
            'auto_select_cycle': True,
            'timeout': 60,
            'max_retries': 2,
            'min_expected_size': 15000000,
            'chunk_size': 81920,
        }
        
        # Progress tracking
        self.completed = 0
        self.total_files = 0
        self.start_time = None

    def get_available_cycles(self):
        """Fast cycle check based on current UTC time"""
        current_utc = datetime.utcnow()
        current_hour = current_utc.hour
        
        cycles = []
        if current_hour >= 4: cycles.append("00")
        if current_hour >= 10: cycles.append("06")
        if current_hour >= 16: cycles.append("12") 
        if current_hour >= 22: cycles.append("18")
        
        return cycles or ["18"]

    def check_cycle_availability(self, check_date: date, cycle: str):
        """Quick availability check"""
        date_str = check_date.strftime("%Y%m%d")
        test_url = f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?file=gfs.t{cycle}z.pgrb2.0p25.f000&all_lev=on&all_var=on&subregion=&leftlon=70&rightlon=75&toplat=30&bottomlat=25"
        
        try:
            response = requests.head(test_url, timeout=10, allow_redirects=True)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def auto_select_cycle(self, start_date: date):
        """Fast cycle selection with proper fallback logic"""
        current_utc = datetime.utcnow()
        
        # Try cycles for the requested date (most recent first)
        for cycle in reversed(["18", "12", "06", "00"]):
            if self.check_cycle_availability(start_date, cycle):
                print(f"✅ Found available cycle: {cycle}Z for {start_date}")
                return cycle, start_date
        
        # If no cycles available for requested date, go backwards in time
        print(f"⚠️  No cycles available for {start_date}, searching previous days...")
        
        for days_back in range(1, 4):  # Check up to 3 days back
            prev_date = start_date - timedelta(days=days_back)
            for cycle in reversed(["18", "12", "06", "00"]):
                if self.check_cycle_availability(prev_date, cycle):
                    print(f"✅ Found available cycle: {cycle}Z for {prev_date} ({days_back} day(s) prior)")
                    return cycle, prev_date
        
        # Ultimate fallback
        print("⚠️  No recent cycles found, using fallback: 00Z for original date")
        return "00", start_date

    def generate_urls(self, folder_path: str, start_date: date, issued_time: str, forecast_time: int, increment: int):
        """Generate URLs for GFS data download"""
        if forecast_time > 384:
            sys.exit("Error: Forecast time can't be more than 384")
        
        base_url = "https://nomads.ncep.noaa.gov/cgi-bin/"
        year = str(start_date.year)
        month = f"{start_date.month:02d}"
        day = f"{start_date.day:02d}"

        urls_data = []
        for hour in range(0, forecast_time + 1, increment):
            # Fixed filename format - removed extra "00" after issued_time
            filename = f"gfs_4_{year}{month}{day}_{issued_time}_{hour:03d}.grb2"
            filepath = f"{folder_path}/{filename}"
            
            url = (f"{base_url}filter_gfs_0p25.pl?file=gfs.t{issued_time}z.pgrb2.0p25.f{hour:03d}"
                   f"&all_lev=on&all_var=on&subregion=&"
                   f"leftlon={self.config['left_lon']}&rightlon={self.config['right_lon']}&"
                   f"toplat={self.config['top_lat']}&bottomlat={self.config['bottom_lat']}&"
                   f"dir=%2Fgfs.{year}{month}{day}%2F{issued_time}%2Fatmos")
            
            urls_data.append((url, filename, filepath))

        return urls_data

    def validate_file(self, filepath: str):
        """Quick validation of downloaded file"""
        if not os.path.exists(filepath):
            return False
        
        size = os.path.getsize(filepath)
        if size < self.config['min_expected_size']:
            return False
        
        try:
            with open(filepath, 'rb') as f:
                return f.read(4) == b'GRIB'
        except (IOError, OSError):
            return False

    def update_progress(self, filename=None, success=True, retry=False):
        """Update and display progress counter"""
        self.completed += 1
        elapsed = time.time() - self.start_time
        progress = (self.completed / self.total_files) * 100
        rate = (self.completed / elapsed) * 60 if elapsed > 0 else 0
        
        if retry:
            status = "🔄"
        elif success:
            status = "✅"
        else:
            status = "❌"
            
        if filename:
            print(f"\r{status} [{self.completed:2d}/{self.total_files}] {progress:5.1f}% | {rate:4.1f} files/min | {filename}", end="")
        else:
            print(f"\r📊 [{self.completed:2d}/{self.total_files}] {progress:5.1f}% | {rate:4.1f} files/min", end="")
        
        sys.stdout.flush()

    def download_worker(self, data):
        """Optimized download worker with progress tracking"""
        url, filename, filepath = data
        
        # Skip if valid file exists
        if self.validate_file(filepath):
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            self.update_progress(f"{filename} ({size_mb:.1f} MB) ✓", success=True)
            return True
        
        for attempt in range(self.config['max_retries']):
            try:
                start_time = time.time()
                
                # Use streaming with larger chunks
                response = requests.get(url, stream=True, timeout=self.config['timeout'])
                
                if response.status_code == 200:
                    # Use temp file to avoid partial writes
                    temp_path = filepath + '.tmp'
                    total_size = 0
                    
                    with open(temp_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=self.config['chunk_size']):
                            if chunk:
                                f.write(chunk)
                                total_size += len(chunk)
                    
                    # Rename temp file to final name
                    os.rename(temp_path, filepath)
                    
                    # Validate downloaded file
                    if self.validate_file(filepath):
                        dl_time = int(time.time() - start_time)
                        size_mb = total_size / (1024 * 1024)
                        speed = size_mb / (dl_time if dl_time > 0 else 1)
                        
                        if attempt > 0:
                            self.update_progress(f"{filename} ({size_mb:.1f}MB, {dl_time}s, {speed:.1f}MB/s) 🔄", success=True, retry=True)
                        else:
                            self.update_progress(f"{filename} ({size_mb:.1f}MB, {dl_time}s, {speed:.1f}MB/s) ✅", success=True)
                        return True
                    else:
                        if attempt == 0:
                            self.update_progress(f"{filename} validation failed", success=False)
                        
                else:
                    if attempt == 0:
                        self.update_progress(f"{filename}: HTTP {response.status_code}", success=False)
                        
            except requests.exceptions.Timeout:
                if attempt == 0:
                    self.update_progress(f"{filename}: Timeout", success=False)
            except requests.exceptions.ChunkedEncodingError:
                if attempt == 0:
                    self.update_progress(f"{filename}: Connection interrupted", success=False)
            except Exception as e:
                if attempt == 0:
                    self.update_progress(f"{filename}: {str(e)[:30]}", success=False)
            
            # Cleanup failed downloads
            for temp_file in [filepath, filepath + '.tmp']:
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                    except OSError:
                        pass
            
            # Brief delay before retry
            if attempt < self.config['max_retries'] - 1:
                time.sleep(1)
        
        self.update_progress(f"{filename} FAILED", success=False)
        return False

    def download_gfs(self, urls_data):
        """Optimized parallel download with progress tracking"""
        self.total_files = len(urls_data)
        self.completed = 0
        self.start_time = time.time()
        
        successful = 0
        
        print(f"🚀 Starting {self.total_files} downloads with {self.config['num_workers']} workers...")
        print("=" * 70)
        
        with ThreadPoolExecutor(max_workers=self.config['num_workers']) as executor:
            # Submit all tasks
            future_to_url = {executor.submit(self.download_worker, data): data for data in urls_data}
            
            # Process completions as they finish
            for future in as_completed(future_to_url):
                data = future_to_url[future]
                try:
                    if future.result():
                        successful += 1
                except Exception as e:
                    self.update_progress(f"{data[1]}: EXCEPTION {e}", success=False)
        
        # Final progress update
        elapsed = time.time() - self.start_time
        print(f"\r📊 [{self.total_files:2d}/{self.total_files}] 100.0% | Complete! {elapsed/60:.1f} minutes")
        
        return successful

    def calculate_forecast_time(self, start_date: datetime, duration_days: int):
        """Calculate forecast hours based on duration"""
        end_date = start_date + timedelta(days=duration_days)
        return int((end_date - start_date).total_seconds() / 3600)

    def run(self):
        """Main execution method"""
        total_start = time.time()
        print("⚡ Ultra-Fast GFS Downloader with Progress Counter")
        print("=" * 70)
        
        # Calculate parameters - start with current date
        initial_start_date = datetime.today()
        forecast_time = self.calculate_forecast_time(initial_start_date, self.config['duration'])
        
        # Cycle selection - this will properly find the most recent available data
        if self.config['auto_select_cycle']:
            selected_cycle, adjusted_date = self.auto_select_cycle(initial_start_date.date())
            start_date = adjusted_date
            date_status = "selected" if start_date == initial_start_date.date() else "adjusted"
            print(f"📅 Using {date_status} cycle: {selected_cycle}Z for {start_date}")
        else:
            selected_cycle = "00"
            start_date = initial_start_date.date()
            print(f"📅 Using manual cycle: {selected_cycle}Z for {start_date}")
        
        # Create output folder
        formatted_date = start_date.strftime("%Y-%m-%d")
        folder_path = f"{self.gfsout_folder}/gfs_{formatted_date}_{selected_cycle}"
        if not os.path.isdir(folder_path):
            os.makedirs(folder_path)
        
        print(f"📁 Target folder: {folder_path}")
        print(f"⏰ Forecast period: {forecast_time}h with {self.config['download_increment']}h increments")
        print(f"📍 Region: Lon {self.config['left_lon']}-{self.config['right_lon']}°, Lat {self.config['bottom_lat']}-{self.config['top_lat']}°")
        print("-" * 70)
        
        # Generate download URLs
        urls_data = self.generate_urls(folder_path, start_date, selected_cycle, 
                                     forecast_time, self.config['download_increment'])
        
        if not urls_data:
            print("❌ No URLs generated. Check your parameters.")
            return False
        
        # Start download process
        download_start = time.time()
        successful = self.download_gfs(urls_data)
        download_time = time.time() - download_start
        
        total_time = time.time() - total_start
        
        # Display final results
        print("\n" + "=" * 70)
        print("📊 FINAL RESULTS")
        print("=" * 70)
        print(f"📁 Output folder: {folder_path}")
        print(f"📦 Files: {successful}/{len(urls_data)} successful")
        print(f"⏱️  Download time: {download_time/60:.1f} minutes")
        print(f"⏱️  Total time: {total_time/60:.1f} minutes")
        print(f"🚀 Download speed: {len(urls_data)/(download_time/60):.2f} files/minute")
        
        if successful == len(urls_data):
            print("🎉 100% SUCCESS - All files downloaded successfully!")
        elif successful > 0:
            print(f"⚠️  Partial success - {len(urls_data) - successful} files failed")
        else:
            print("❌ FAILED - No files were downloaded successfully")
        
        print("=" * 70)
        
        return successful == len(urls_data)

def main():
    """Main entry point"""
    downloader = FastGFSDownloader()
    
    try:
        success = downloader.run()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n❌ Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
