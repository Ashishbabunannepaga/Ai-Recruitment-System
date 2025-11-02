

import yaml
from pathlib import Path
import streamlit as st

# Define the path to the config file relative to this script's parent directory (frontend/)
CONFIG_FILE = Path(__file__).parent.parent / "display_config.yml"

@st.cache_data(ttl=3600) # Cache the config for one hour to avoid rereading the file on every interaction
def load_display_config():
    """Loads all display configurations from the YAML file."""
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Display config file not found at {CONFIG_FILE}")
    
    with open(CONFIG_FILE, 'r') as f:
        return yaml.safe_load(f)

def get_column_config(view_name: str) -> dict:
    """
    Retrieves the column mapping for a specific view (e.g., 'explorer_page').
    Returns the dictionary of {original_name: display_name}.
    """
    config = load_display_config()
    view_config = config.get("column_mappings", {}).get(view_name)
    if not view_config:
        raise ValueError(f"View '{view_name}' not found in display_config.yml")
    return view_config.get("columns", {})

def get_column_order(view_name: str) -> list:
    """
    Retrieves the display order for columns for a specific view.
    Returns the list of display names in the correct order.
    """
    config = load_display_config()
    view_config = config.get("column_mappings", {}).get(view_name)
    if not view_config:
        raise ValueError(f"View '{view_name}' not found in display_config.yml")
    return view_config.get("display_order", [])
    
    
    