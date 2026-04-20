import json
import os
from typing import Dict, List

CONFIG_FILE = "bot_config.json"


def load_config() -> Dict:
    """Load configuration from JSON file, or create default if not exists."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)
            # Migrate old format if needed
            if "drop_percent_threshold" in config and "index_thresholds" not in config:
                config = _migrate_old_format(config)
                save_config(config)
            return config
    
    # Default configuration
    default_config = {
        "index_thresholds": {
            "^GSPC": 5.0
        }
    }
    save_config(default_config)
    return default_config


def _migrate_old_format(config: Dict) -> Dict:
    """Migrate from old format (single threshold) to new format (per-index)."""
    old_threshold = config.pop("drop_percent_threshold", 5.0)
    indexes = config.pop("indexes", ["^GSPC"])
    
    new_config = {
        "index_thresholds": {}
    }
    for idx in indexes:
        new_config["index_thresholds"][idx] = old_threshold
    
    return new_config


def save_config(config: Dict) -> None:
    """Save configuration to JSON file."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def set_drop_threshold(threshold: float) -> None:
    """Set the drop percentage threshold (deprecated - use set_index_threshold instead)."""
    config = load_config()
    for symbol in config["index_thresholds"]:
        config["index_thresholds"][symbol] = threshold
    save_config(config)


def get_drop_threshold() -> float:
    """Get the current drop percentage threshold (deprecated - use get_index_threshold instead)."""
    config = load_config()
    thresholds = list(config.get("index_thresholds", {}).values())
    if thresholds:
        return thresholds[0]
    return 5.0


def set_index_threshold(symbol: str, threshold: float) -> bool:
    """Set the drop percentage threshold for a specific index. Returns True if successful."""
    config = load_config()
    thresholds = config.get("index_thresholds", {})
    
    # Find the index case-insensitively
    for key in thresholds:
        if key.upper() == symbol.upper():
            thresholds[key] = threshold
            config["index_thresholds"] = thresholds
            save_config(config)
            return True
    
    return False


def get_index_threshold(symbol: str) -> float:
    """Get the drop percentage threshold for a specific index. Returns -1 if not found."""
    config = load_config()
    thresholds = config.get("index_thresholds", {})
    
    # Find the index case-insensitively
    for key, value in thresholds.items():
        if key.upper() == symbol.upper():
            return value
    
    return -1


def add_index(symbol: str, threshold: float = 5.0) -> bool:
    """Add an index to monitor. Returns True if added, False if already exists."""
    config = load_config()
    thresholds = config.get("index_thresholds", {})
    
    # Check if already exists (case-insensitive)
    if any(s.upper() == symbol.upper() for s in thresholds):
        return False
    
    thresholds[symbol] = threshold
    config["index_thresholds"] = thresholds
    save_config(config)
    return True


def remove_index(symbol: str) -> bool:
    """Remove an index from monitoring. Returns True if removed, False if not found."""
    config = load_config()
    thresholds = config.get("index_thresholds", {})
    
    # Case-insensitive removal
    for key in list(thresholds.keys()):
        if key.upper() == symbol.upper():
            del thresholds[key]
            config["index_thresholds"] = thresholds
            save_config(config)
            return True
    
    return False


def get_indexes() -> List[str]:
    """Get list of indexes to monitor."""
    config = load_config()
    return list(config.get("index_thresholds", {}).keys())


def clear_indexes() -> None:
    """Clear all indexes and reset to default."""
    config = load_config()
    config["index_thresholds"] = {"^GSPC": 5.0}
    save_config(config)
