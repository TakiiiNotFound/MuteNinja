import os
import json

# --------------------
# Path to config in %APPDATA%
# --------------------
APPDATA_PATH = os.getenv('APPDATA')
CONFIG_DIR = os.path.join(APPDATA_PATH, "MuteNinja")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

# --------------------
# Default config
# --------------------
DEFAULT_CONFIG = {
    "apps": [],
    "hotkey": "delete",
    "start_in_background": False
}

# --------------------
# Ensure config directory exists
# --------------------
if not os.path.exists(CONFIG_DIR):
    os.makedirs(CONFIG_DIR)

# --------------------
# Load config
# --------------------
def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)  # Create default if missing
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        # If corrupted or missing, recreate
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()

# --------------------
# Save config
# --------------------
def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
