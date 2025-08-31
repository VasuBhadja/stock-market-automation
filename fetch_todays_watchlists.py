"""
Watchlist File Fetcher and Organizer Script

DESCRIPTION:
This script automates the process of fetching today's downloaded Watchlist CSV files from the Downloads folder
and organizing them in the StockScansDownloadedFiles directory. It handles duplicate downloads intelligently
by prioritizing numbered versions (indicating more recent downloads) and renaming them appropriately.
The script also ensures data freshness by cleaning up old files from the destination directory.

FUNCTIONALITY:
1. Cleans up old files from StockScansDownloadedFiles directory (removes files not from today)
2. Scans the Downloads folder for files matching pattern: Watchlist.{name}.csv
3. Filters files to only include those downloaded today
4. Handles duplicate downloads by:
   - Identifying files with same base name (e.g., Watchlist.B0.csv and Watchlist.B0 (1).csv)
   - Selecting the highest numbered version (most recent download)
   - Renaming it to the clean base name (removing the number suffix)
5. Moves the processed files to StockScansDownloadedFiles directory
6. Replaces existing files with same names (creates timestamped backups)
7. Provides detailed logging of all operations

USAGE:
Run this script daily or whenever you need to organize downloaded watchlist files.
The script will automatically detect today's files and handle all naming conflicts.
It ensures only fresh, current data remains in the destination directory.

AUTHOR: Vasu
DATE: August 29, 2025
"""

import os
import shutil
import glob
import re
from datetime import datetime, date
from pathlib import Path
import logging

# Configure logging (console only)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

class WatchlistFetcher:
    def __init__(self):
        """Initialize the WatchlistFetcher with required paths."""
        self.downloads_path = Path(r"C:\Users\vasub\Downloads")
        self.destination_path = Path(r"C:\Users\vasub\OneDrive\Desktop\Vasu\Vasu Ideapad Laptop\Vasu Personal\Stock Market Automations\StockScansDownloadedFiles")
        self.today = date.today()
        
        # Ensure destination directory exists
        self.destination_path.mkdir(parents=True, exist_ok=True)
        
        logging.info(f"Initialized WatchlistFetcher")
        logging.info(f"Downloads path: {self.downloads_path}")
        logging.info(f"Destination path: {self.destination_path}")
        logging.info(f"Processing files for date: {self.today}")
    
    def cleanup_old_files(self):
        """
        Remove files from StockScansDownloadedFiles directory that are not from today.
        This ensures only fresh, today's files remain in the directory.
        """
        try:
            logging.info("Cleaning up old files from destination directory...")
            
            # Get all CSV files in the destination directory
            csv_files = list(self.destination_path.glob("*.csv"))
            removed_count = 0
            
            for file_path in csv_files:
                # Skip backup files (they contain '_backup_' in the name)
                if '_backup_' in file_path.name:
                    continue
                
                # Check if file is from today
                if not self.is_file_from_today(file_path):
                    try:
                        file_mod_date = datetime.fromtimestamp(file_path.stat().st_mtime).date()
                        file_path.unlink()  # Remove the file
                        logging.info(f"Removed old file: {file_path.name} (from {file_mod_date})")
                        removed_count += 1
                    except Exception as e:
                        logging.error(f"Error removing old file {file_path.name}: {e}")
                else:
                    logging.info(f"Keeping today's file: {file_path.name}")
            
            if removed_count > 0:
                logging.info(f"Cleanup complete: Removed {removed_count} old files")
            else:
                logging.info("Cleanup complete: No old files found to remove")
                
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")

    def is_file_from_today(self, file_path):
        """
        Check if a file was downloaded today based on its modification time.
        
        Args:
            file_path (Path): Path to the file to check
            
        Returns:
            bool: True if file was modified today, False otherwise
        """
        try:
            file_mod_time = datetime.fromtimestamp(file_path.stat().st_mtime).date()
            return file_mod_time == self.today
        except Exception as e:
            logging.error(f"Error checking file date for {file_path}: {e}")
            return False
    
    def find_watchlist_files(self):
        """
        Find all Watchlist CSV files in the Downloads folder that were downloaded today.
        
        Returns:
            list: List of Path objects for matching files
        """
        # Pattern to match Watchlist.{anything}.csv files
        pattern = "Watchlist.*.csv"
        search_path = self.downloads_path / pattern
        
        all_files = glob.glob(str(search_path))
        today_files = []
        
        logging.info(f"Searching for files matching pattern: {pattern}")
        logging.info(f"Found {len(all_files)} total Watchlist CSV files")
        
        for file_path_str in all_files:
            file_path = Path(file_path_str)
            if self.is_file_from_today(file_path):
                today_files.append(file_path)
                logging.info(f"Found today's file: {file_path.name}")
        
        logging.info(f"Total files from today: {len(today_files)}")
        return today_files
    
    def parse_filename(self, filename):
        """
        Parse a watchlist filename to extract base name and duplicate number.
        
        Examples:
            - Watchlist.B0.csv -> ('B0', 0)
            - Watchlist.B0 (1).csv -> ('B0', 1)
            - Watchlist.Test (2).csv -> ('Test', 2)
        
        Args:
            filename (str): The filename to parse
            
        Returns:
            tuple: (base_name, duplicate_number) or (None, None) if parsing fails
        """
        # Remove .csv extension
        name_without_ext = filename.replace('.csv', '')
        
        # Pattern to match Watchlist.{name} or Watchlist.{name} ({number})
        pattern = r'Watchlist\.(.+?)(?:\s*\((\d+)\))?$'
        match = re.match(pattern, name_without_ext)
        
        if match:
            base_name = match.group(1)
            duplicate_num = int(match.group(2)) if match.group(2) else 0
            return (base_name, duplicate_num)
        
        return (None, None)
    
    def group_and_select_files(self, file_paths):
        """
        Group files by base name and select the highest numbered version for each group.
        
        Args:
            file_paths (list): List of Path objects
            
        Returns:
            dict: Dictionary mapping base_name to selected file Path
        """
        file_groups = {}
        
        for file_path in file_paths:
            base_name, duplicate_num = self.parse_filename(file_path.name)
            
            if base_name is None:
                logging.warning(f"Could not parse filename: {file_path.name}")
                continue
            
            if base_name not in file_groups:
                file_groups[base_name] = []
            
            file_groups[base_name].append((file_path, duplicate_num))
            logging.debug(f"Grouped {file_path.name} as {base_name} with duplicate number {duplicate_num}")
        
        # Select the highest numbered version for each base name
        selected_files = {}
        for base_name, files in file_groups.items():
            # Sort by duplicate number (descending) to get highest number first
            files.sort(key=lambda x: x[1], reverse=True)
            selected_file, duplicate_num = files[0]
            selected_files[base_name] = selected_file
            
            if len(files) > 1:
                logging.info(f"Multiple versions found for {base_name}:")
                for file_path, dup_num in files:
                    status = "SELECTED" if file_path == selected_file else "SKIPPED"
                    logging.info(f"  - {file_path.name} (duplicate #{dup_num}) - {status}")
            else:
                logging.info(f"Single file found for {base_name}: {selected_file.name}")
        
        return selected_files
    
    def move_and_rename_files(self, selected_files):
        """
        Move selected files to destination directory with proper naming.
        Replaces existing files with the same name after creating a backup.
        
        Args:
            selected_files (dict): Dictionary mapping base_name to file Path
        """
        moved_count = 0
        replaced_count = 0
        
        for base_name, source_file in selected_files.items():
            try:
                # Create the new filename (clean base name)
                new_filename = f"Watchlist.{base_name}.csv"
                destination_file = self.destination_path / new_filename
                
                # Check if destination file already exists and handle replacement
                if destination_file.exists():
                    backup_name = f"Watchlist.{base_name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    backup_path = self.destination_path / backup_name
                    
                    # Create backup of existing file
                    shutil.copy2(str(destination_file), str(backup_path))
                    logging.info(f"REPLACING existing file: {new_filename}")
                    logging.info(f"Created backup: {backup_name}")
                    
                    # Remove the existing file to prepare for replacement
                    destination_file.unlink()
                    replaced_count += 1
                else:
                    logging.info(f"NEW file will be created: {new_filename}")
                
                # Move and rename the file from Downloads to destination
                shutil.move(str(source_file), str(destination_file))
                logging.info(f"Successfully processed: {source_file.name} -> {new_filename}")
                moved_count += 1
                
            except Exception as e:
                logging.error(f"Error processing file {source_file.name}: {e}")
        
        logging.info(f"Processing summary:")
        logging.info(f"  - Total files processed: {moved_count}")
        logging.info(f"  - Files replaced (with backup): {replaced_count}")
        logging.info(f"  - New files created: {moved_count - replaced_count}")
        logging.info(f"All files moved to: {self.destination_path}")
    
    def run(self):
        """
        Execute the complete watchlist fetching and organizing process.
        """
        try:
            logging.info("=" * 60)
            logging.info("Starting Watchlist Fetcher Process")
            logging.info("=" * 60)
            
            # Step 0: Clean up old files from destination directory
            self.cleanup_old_files()
            
            # Step 1: Find today's watchlist files
            today_files = self.find_watchlist_files()
            
            if not today_files:
                logging.info("No Watchlist CSV files found from today. Process complete.")
                return
            
            # Step 2: Group files and select the best version of each
            selected_files = self.group_and_select_files(today_files)
            
            if not selected_files:
                logging.warning("No valid files found after parsing. Process complete.")
                return
            
            # Step 3: Move and rename files to destination
            self.move_and_rename_files(selected_files)
            
            logging.info("=" * 60)
            logging.info("Watchlist Fetcher Process Completed Successfully!")
            logging.info("=" * 60)
            
        except Exception as e:
            logging.error(f"Fatal error during execution: {e}")
            raise

def main():
    """Main function to run the watchlist fetcher."""
    try:
        fetcher = WatchlistFetcher()
        fetcher.run()
    except Exception as e:
        logging.error(f"Script execution failed: {e}")
        return 1
    return 0

if __name__ == "__main__":
    exit(main())
