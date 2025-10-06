"""
Repository Cleanup Script - TXT, CSV, HTML & JSON Files
=======================================================

FUNCTIONALITY:
=============
This script recurs    print(f"{'='*80}")
    response = input(f"⚠️  Are you sure you want to delete {len(cleanup_files)} file(s) ({file_stats['txt']} TXT + {file_stats['csv']} CSV + {file_stats['html']} HTML + {file_stats['json']} JSON)? (y/N): ")
    return response.lower() in ['y', 'yes']ly scans all directories and subdirectories in the repository
and deletes .txt, .csv, .html, and .json files while preserving files in protected directories like 'config/'.

FEATURES:
========
✅ Recursive directory scanning
✅ Multi-format cleanup (.txt, .csv, .html, and .json files)
✅ Selective cleanup (skips protected directories)
✅ Detailed logging and progress reporting
✅ Safety confirmation before deletion
✅ Error handling for permission issues
✅ Dry-run mode for testing
✅ Force mode for automation

PROTECTED DIRECTORIES:
=====================
- config/ (contains important configuration files)
- .git/ (git repository metadata)
- __pycache__/ (Python cache files)
- venv/ (virtual environment)

FILE TYPES CLEANED:
==================
✅ .txt files (temporary text files, exports, results)
✅ .csv files (downloaded data, processed outputs)
✅ .html files (generated reports, web outputs)
✅ .json files (data exports, API responses)

USAGE EXAMPLES:
==============
1. Interactive mode (with confirmation):
   python cleanup_txt_files.py

2. Dry run (preview only):
   python cleanup_txt_files.py --dry-run

3. Force mode (no confirmation):
   python cleanup_txt_files.py --force

4. Quiet mode (minimal output):
   python cleanup_txt_files.py --quiet
"""

import os
import sys
import argparse
import time

def get_protected_directories():
    """
    Returns a set of directory names that should be protected from cleanup.
    """
    return {
        'config',        # Configuration files
        '.git',          # Git repository data
        '__pycache__',   # Python cache files
        'venv',          # Virtual environment
        '.venv',         # Alternative virtual environment name
        'node_modules',  # Node.js modules (if any)
        '.vs',           # Visual Studio files
        '.vscode'        # VS Code settings
    }

def scan_cleanup_files(root_directory, protected_dirs, verbose=True):
    """
    Recursively scan for .txt, .csv, .html, and .json files while skipping protected directories.
    
    Args:
        root_directory (str): Root directory to start scanning
        protected_dirs (set): Set of directory names to skip
        verbose (bool): Whether to print detailed progress
        
    Returns:
        tuple: (cleanup_files_to_delete, directories_scanned, total_files_scanned, protected_files, file_stats)
    """
    cleanup_files_to_delete = []
    directories_scanned = 0
    total_files_scanned = 0
    protected_files = []
    file_stats = {'txt': 0, 'csv': 0, 'html': 0, 'json': 0}
    
    if verbose:
        print(f"🔍 Scanning repository for .txt, .csv, .html, and .json files...")
        print(f"📁 Root directory: {root_directory}")
        print(f"🛡️  Protected directories: {', '.join(sorted(protected_dirs))}")
        print()
    
    for root, dirs, files in os.walk(root_directory):
        # Remove protected directories from dirs list to prevent os.walk from entering them
        dirs[:] = [d for d in dirs if d not in protected_dirs]
        
        directories_scanned += 1
        
        # Check if current directory path contains any protected directory
        is_protected_path = any(protected_dir in root for protected_dir in protected_dirs)
        
        for file in files:
            total_files_scanned += 1
            
            if file.endswith(('.txt', '.csv', '.html', '.json')):
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, root_directory)
                file_extension = file.split('.')[-1].lower()
                
                if is_protected_path:
                    protected_files.append(file_path)
                    if verbose:
                        print(f"🛡️  Protected: {relative_path}")
                else:
                    cleanup_files_to_delete.append(file_path)
                    file_stats[file_extension] += 1
                    if verbose:
                        if file_extension == 'txt':
                            print(f"📄 Found TXT: {relative_path}")
                        elif file_extension == 'csv':
                            print(f"📊 Found CSV: {relative_path}")
                        elif file_extension == 'html':
                            print(f"🌐 Found HTML: {relative_path}")
                        else:  # json
                            print(f"📋 Found JSON: {relative_path}")
    
    return cleanup_files_to_delete, directories_scanned, total_files_scanned, protected_files, file_stats

def confirm_deletion(cleanup_files, protected_files, file_stats):
    """
    Ask user for confirmation before deletion.
    
    Args:
        cleanup_files (list): List of files to be deleted
        protected_files (list): List of protected files
        file_stats (dict): Statistics of file types found
        
    Returns:
        bool: True if user confirms deletion, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"📊 CLEANUP SUMMARY")
    print(f"{'='*80}")
    print(f"🗑️  Files to be deleted: {len(cleanup_files)}")
    print(f"   📄 TXT files: {file_stats['txt']}")
    print(f"   📊 CSV files: {file_stats['csv']}")
    print(f"   🌐 HTML files: {file_stats['html']}")
    print(f"   📋 JSON files: {file_stats['json']}")
    print(f"🛡️  Protected files: {len(protected_files)}")
    print(f"📁 Total files found: {len(cleanup_files) + len(protected_files)}")
    
    if cleanup_files:
        print(f"\n📋 FILES TO BE DELETED:")
        for file_path in cleanup_files:
            relative_path = os.path.relpath(file_path, os.getcwd())
            file_extension = file_path.split('.')[-1].upper()
            print(f"   - [{file_extension}] {relative_path}")
    
    if protected_files:
        print(f"\n🛡️  PROTECTED FILES (will be kept):")
        for file_path in protected_files:
            relative_path = os.path.relpath(file_path, os.getcwd())
            file_extension = file_path.split('.')[-1].upper()
            print(f"   - [{file_extension}] {relative_path}")
    
    if not cleanup_files:
        print(f"\n✅ No .txt, .csv, .html, or .json files found that need deletion!")
        return False
    
    print(f"\n{'='*80}")
    response = input(f"⚠️  Are you sure you want to delete {len(cleanup_files)} file(s) ({file_stats['txt']} TXT + {file_stats['csv']} CSV)? (y/N): ")
    return response.lower() in ['y', 'yes']

def delete_cleanup_files(cleanup_files, dry_run=False, verbose=True):
    """
    Delete the specified .txt, .csv, .html, and .json files.
    
    Args:
        cleanup_files (list): List of file paths to delete
        dry_run (bool): If True, only simulate deletion
        verbose (bool): Whether to print detailed progress
        
    Returns:
        tuple: (successful_deletions, failed_deletions, error_messages)
    """
    successful_deletions = 0
    failed_deletions = 0
    error_messages = []
    
    if verbose:
        print(f"\n{'='*80}")
        if dry_run:
            print(f"🔍 DRY RUN MODE - Simulating file deletion")
        else:
            print(f"🗑️  STARTING FILE DELETION")
        print(f"{'='*80}")
    
    for i, file_path in enumerate(cleanup_files, 1):
        relative_path = os.path.relpath(file_path, os.getcwd())
        file_extension = file_path.split('.')[-1].upper()
        
        try:
            if dry_run:
                if verbose:
                    print(f"[{i}/{len(cleanup_files)}] Would delete [{file_extension}]: {relative_path}")
                successful_deletions += 1
            else:
                os.remove(file_path)
                if verbose:
                    print(f"[{i}/{len(cleanup_files)}] ✅ Deleted [{file_extension}]: {relative_path}")
                successful_deletions += 1
                
        except PermissionError:
            error_msg = f"Permission denied: {relative_path}"
            error_messages.append(error_msg)
            if verbose:
                print(f"[{i}/{len(cleanup_files)}] ❌ {error_msg}")
            failed_deletions += 1
            
        except FileNotFoundError:
            error_msg = f"File not found: {relative_path}"
            error_messages.append(error_msg)
            if verbose:
                print(f"[{i}/{len(cleanup_files)}] ⚠️  {error_msg}")
            failed_deletions += 1
            
        except Exception as e:
            error_msg = f"Error deleting {relative_path}: {e}"
            error_messages.append(error_msg)
            if verbose:
                print(f"[{i}/{len(cleanup_files)}] ❌ {error_msg}")
            failed_deletions += 1
    
    return successful_deletions, failed_deletions, error_messages

def main():
    parser = argparse.ArgumentParser(
        description="Repository Files Cleanup Script - Recursively delete .txt, .csv, .html, and .json files while preserving config files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
USAGE EXAMPLES:

1. Interactive cleanup (default):
   python cleanup_txt_files.py
   
2. Dry run (preview only):
   python cleanup_txt_files.py --dry-run
   
3. Force deletion without confirmation:
   python cleanup_txt_files.py --force
   
4. Quiet mode (minimal output):
   python cleanup_txt_files.py --quiet

PROTECTED DIRECTORIES:
- config/ (configuration files)
- .git/ (git repository data)
- __pycache__/ (Python cache)
- venv/ (virtual environment)

This script deletes .txt, .csv, .html, and .json files while leaving all other file types untouched.
"""
    )
    
    parser.add_argument("--dry-run", action="store_true",
                      help="Preview what would be deleted without actually deleting")
    parser.add_argument("--force", action="store_true",
                      help="Delete files without confirmation prompt")
    parser.add_argument("--quiet", action="store_true",
                      help="Minimize output during operation")
    
    args = parser.parse_args()
    
    # Start time tracking
    start_time = time.time()
    
    if not args.quiet:
        print(f"{'='*100}")
        print(f"🧹 REPOSITORY FILES CLEANUP SCRIPT (TXT, CSV, HTML, JSON)")
        print(f"{'='*100}")
        print(f"⏰ Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        if args.dry_run:
            print(f"🔍 Mode: Dry Run (Preview Only)")
        elif args.force:
            print(f"⚡ Mode: Force (No Confirmation)")
        else:
            print(f"🤝 Mode: Interactive (With Confirmation)")
        print()
    
    # Get current directory as root
    root_directory = os.getcwd()
    protected_dirs = get_protected_directories()
    
    # Scan for .txt, .csv, .html, and .json files
    cleanup_files, dirs_scanned, files_scanned, protected_files, file_stats = scan_cleanup_files(
        root_directory, protected_dirs, verbose=not args.quiet
    )
    
    if not args.quiet:
        print(f"\n{'='*80}")
        print(f"📊 SCANNING RESULTS")
        print(f"{'='*80}")
        print(f"📁 Directories scanned: {dirs_scanned}")
        print(f"📄 Total files scanned: {files_scanned}")
        print(f"🗑️  Files to delete: {len(cleanup_files)}")
        print(f"   📄 TXT files: {file_stats['txt']}")
        print(f"   📊 CSV files: {file_stats['csv']}")
        print(f"   🌐 HTML files: {file_stats['html']}")
        print(f"   📋 JSON files: {file_stats['json']}")
        print(f"🛡️  Protected files: {len(protected_files)}")
        print(f"📁 Total files found: {len(cleanup_files) + len(protected_files)}")
    
    # Check if there are files to delete
    if not cleanup_files:
        if not args.quiet:
            print(f"\n✅ No .txt, .csv, .html, or .json files found that need deletion!")
            if protected_files:
                print(f"🛡️  {len(protected_files)} file(s) were protected and kept.")
        return
    
    # Confirmation (unless force mode or dry run)
    if not args.force and not args.dry_run:
        if not confirm_deletion(cleanup_files, protected_files, file_stats):
            print(f"\n❌ Operation cancelled by user.")
            return
    elif args.force and not args.quiet:
        print(f"\n⚡ Force mode: Proceeding with deletion without confirmation...")
    
    # Delete files
    successful, failed, errors = delete_cleanup_files(cleanup_files, dry_run=args.dry_run, verbose=not args.quiet)
    
    # Final summary
    end_time = time.time()
    duration = end_time - start_time
    
    if not args.quiet:
        print(f"\n{'='*100}")
        if args.dry_run:
            print(f"🔍 DRY RUN COMPLETED")
        else:
            print(f"🎉 CLEANUP COMPLETED")
        print(f"{'='*100}")
        print(f"⏰ Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Total duration: {duration:.1f} seconds")
        
        print(f"\n📊 OPERATION STATISTICS:")
        print(f"   📁 Directories scanned: {dirs_scanned}")
        print(f"   📄 Total files examined: {files_scanned}")
        print(f"   🗑️  Files processed: {len(cleanup_files)}")
        print(f"      📄 TXT files: {file_stats['txt']}")
        print(f"      📊 CSV files: {file_stats['csv']}")
        print(f"      🌐 HTML files: {file_stats['html']}")
        print(f"      📋 JSON files: {file_stats['json']}")
        print(f"   ✅ Successful operations: {successful}")
        print(f"   ❌ Failed operations: {failed}")
        print(f"   🛡️  Protected files: {len(protected_files)}")
        
        if successful > 0:
            if args.dry_run:
                print(f"\n🔍 Dry run: {successful} file(s) would be deleted")
                print(f"   📄 TXT files: {file_stats['txt']}")
                print(f"   📊 CSV files: {file_stats['csv']}")
                print(f"   🌐 HTML files: {file_stats['html']}")
                print(f"   📋 JSON files: {file_stats['json']}")
            else:
                print(f"\n🎉 Successfully deleted {successful} file(s)!")
                print(f"   📄 TXT files: {file_stats['txt']}")
                print(f"   📊 CSV files: {file_stats['csv']}")
                print(f"   🌐 HTML files: {file_stats['html']}")
                print(f"   📋 JSON files: {file_stats['json']}")
        
        if failed > 0:
            print(f"\n⚠️  {failed} operation(s) failed:")
            for error in errors:
                print(f"   - {error}")
        
        if protected_files:
            print(f"\n🛡️  {len(protected_files)} file(s) were protected and preserved")
        
        print(f"{'='*100}")
    else:
        # Quiet mode summary
        if args.dry_run:
            print(f"Dry run: {successful} files would be deleted ({file_stats['txt']} TXT, {file_stats['csv']} CSV, {file_stats['html']} HTML, {file_stats['json']} JSON), {failed} errors, {len(protected_files)} protected")
        else:
            print(f"Cleanup: {successful} files deleted ({file_stats['txt']} TXT, {file_stats['csv']} CSV, {file_stats['html']} HTML, {file_stats['json']} JSON), {failed} errors, {len(protected_files)} protected")

if __name__ == "__main__":
    main()
