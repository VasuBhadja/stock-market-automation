"""
Cookie Manager for Multiple Sites
Converts cookies from browser export format to usable dictionary format
"""

import json
import os

def get_cookies_path(site_name):
    """Get the path to the specific site's cookie file"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    cookies_dir = os.path.join(current_dir, 'cookies')
    
    # Check for different file extensions
    json_path = os.path.join(cookies_dir, f'{site_name}_cookie.json')
    txt_path = os.path.join(cookies_dir, f'{site_name}_cookie.txt')
    
    # Prefer .txt for stockscans, .json for others
    if site_name == 'stockscans':
        if os.path.exists(txt_path):
            return txt_path
        elif os.path.exists(json_path):
            return json_path
    else:
        if os.path.exists(json_path):
            return json_path
        elif os.path.exists(txt_path):
            return txt_path
    
    # Default fallback
    return json_path if site_name != 'stockscans' else txt_path

def parse_cookie_string(cookie_string):
    """
    Parse raw cookie string (like from browser) into dictionary
    
    Args:
        cookie_string: Raw cookie string like "_ga=value1; authtoken=value2; _ga_6GLNXH796V=value3"
    
    Returns:
        dict: Cookies in {name: value} format
    """
    cookies_dict = {}
    
    # Split by semicolon and process each cookie
    cookie_pairs = cookie_string.split(';')
    
    for pair in cookie_pairs:
        pair = pair.strip()
        if '=' in pair:
            name, value = pair.split('=', 1)  # Split only on first '=' in case value contains '='
            cookies_dict[name.strip()] = value.strip()
    
    return cookies_dict

def get_cookies(site_name):
    """
    Load cookies from site-specific cookie file and convert to dictionary format
    
    Args:
        site_name: Name of the site (e.g., 'tradingview', 'stockscans', 'zerodha', etc.)
    
    Returns:
        dict: Cookies in {name: value} format ready for requests
    """
    cookies_path = get_cookies_path(site_name)
    
    try:
        # Open with UTF-8 and ignore encoding errors
        with open(cookies_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        # Debug: Check if file is empty
        if not content.strip():
            print(f"[ERROR] Error: {site_name} cookie file is empty")
            print(f"File path: {cookies_path}")
            exit(1)
            
        # Debug: Show first few characters (safely encoded for console)
        preview = repr(content[:50])
        try:
            # Try to print with safe encoding
            print(f"[DEBUG] First 50 characters of {site_name} cookie file: {preview}")
        except (UnicodeEncodeError, UnicodeDecodeError):
            print(f"[DEBUG] {site_name} cookie file loaded (contains special characters)")
        
        # Determine file format based on file extension and content
        if cookies_path.endswith('.txt'):
            # Raw cookie string format (like for StockScans)
            cookies_dict = parse_cookie_string(content.strip())
        else:
            # JSON format (like for TradingView)
            try:
                cookies_json = json.loads(content)
                
                # Convert from browser export format to simple dictionary
                cookies_dict = {}
                for cookie in cookies_json:
                    name = cookie.get('name')
                    value = cookie.get('value')
                    if name and value is not None:
                        cookies_dict[name] = value
            except json.JSONDecodeError:
                # If JSON parsing fails, try treating as raw cookie string
                print(f"⚠️  JSON parsing failed for {site_name}, treating as raw cookie string")
                cookies_dict = parse_cookie_string(content.strip())
        
        print(f"[OK] Loaded {len(cookies_dict)} cookies for {site_name}")
        return cookies_dict
        
    except FileNotFoundError:
        print(f"[ERROR] Error: Cookies file not found at {cookies_path}")
        print(f"Please export cookies from {site_name} and save them as {cookies_path}")
        exit(1)
    except json.JSONDecodeError as e:
        print(f"[ERROR] Error parsing {site_name} cookies file: {e}")
        print(f"File path: {cookies_path}")
        print(f"File size: {os.path.getsize(cookies_path)} bytes")
        # Show first few lines for debugging
        with open(cookies_path, 'r', encoding='utf-8', errors='ignore') as f:
            first_lines = f.read(200)
        print(f"First 200 characters: {repr(first_lines)}")
        print(f"[TIP] Tip: For {site_name}, you can use either:")
        print(f"   - JSON format in {site_name}_cookie.json")
        print(f"   - Raw cookie string in {site_name}_cookie.txt")
        exit(1)
    except Exception as e:
        # Safely encode the exception message
        try:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8', errors='replace')
        except:
            error_msg = "Unknown error"
        print(f"[ERROR] Error loading {site_name} cookies: {error_msg}")
        print(f"File path: {cookies_path}")
        exit(1)

def list_available_cookie_files():
    """
    List all available cookie files in the cookies directory
    
    Returns:
        list: List of site names that have cookie files
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    cookies_dir = os.path.join(current_dir, 'cookies')
    
    if not os.path.exists(cookies_dir):
        return []
    
    cookie_files = []
    for filename in os.listdir(cookies_dir):
        if filename.endswith('_cookie.json') or filename.endswith('_cookie.txt'):
            site_name = filename.replace('_cookie.json', '').replace('_cookie.txt', '')
            if site_name not in cookie_files:
                cookie_files.append(site_name)
    
    return cookie_files

# Backward compatibility functions
def get_tradingview_cookies():
    """Get TradingView cookies (backward compatibility)"""
    return get_cookies('tradingview')

def get_stockscans_cookies():
    """Get StockScans cookies (backward compatibility)"""
    return get_cookies('stockscans')

if __name__ == "__main__":
    # Test the cookie loading
    available_sites = list_available_cookie_files()
    print(f"Available cookie files for sites: {available_sites}")
    
    for site in available_sites:
        print(f"\nTesting {site} cookies:")
        try:
            cookies = get_cookies(site)
            for name, value in cookies.items():
                print(f"  {name}: {value[:20]}...")
        except SystemExit:
            print(f"  Failed to load {site} cookies")
            break
