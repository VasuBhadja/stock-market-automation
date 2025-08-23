"""
Configuration loader for TradingView watchlist mappings
"""

import json
import os

def get_config_path():
    """Get the path to the config directory"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(current_dir, 'watchlist_config.json')

def load_watchlist_config():
    """
    Load watchlist configuration from config/watchlist_config.json
    
    Returns:
        dict: Configuration dictionary with watchlist mappings
    """
    config_path = get_config_path()
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"Warning: Config file not found at {config_path}")
        return {"watchlist_mappings": {}}
    except json.JSONDecodeError as e:
        print(f"Error parsing config file: {e}")
        return {"watchlist_mappings": {}}

def get_watchlist_id(watchlist_name):
    """
    Get the watchlist ID for a given watchlist name
    
    Args:
        watchlist_name: Name of the watchlist
    
    Returns:
        str: Watchlist ID or None if not found
    """
    config = load_watchlist_config()
    return config["watchlist_mappings"].get(watchlist_name)

def get_all_watchlist_mappings():
    """
    Get all watchlist name to ID mappings
    
    Returns:
        dict: Dictionary of watchlist name -> ID mappings
    """
    config = load_watchlist_config()
    return config["watchlist_mappings"]


def add_watchlist_mapping(watchlist_name, watchlist_id):
    """
    Add a new watchlist mapping to the config
    
    Args:
        watchlist_name: Name of the watchlist
        watchlist_id: TradingView watchlist ID
    """
    config = load_watchlist_config()
    config["watchlist_mappings"][watchlist_name] = watchlist_id
    
    config_path = get_config_path()
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4)
    
    print(f"Added mapping: {watchlist_name} -> {watchlist_id}")

def list_available_watchlists():
    """
    List all available watchlist names
    
    Returns:
        list: List of watchlist names
    """
    config = load_watchlist_config()
    return list(config["watchlist_mappings"].keys())
