#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Roblox Audio Extractor - Extract audio files from Roblox cache and sort by audio length or size
Roblox Audio Extractor - Extract audio files from Roblox cache and classify by audio duration or size
Author/Author: bloonkyyrr
Version/Version: 0.15.1
License/License: GNU Affero General Public License v3.0 (AGPLv3)
"""

# Unified version number constant
VERSION = "0.15.1"

import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import os
import sys

# Import custom theme color cards
try:
    from src.components.cards.Settings.custom_theme_color_card import CustomThemeColorCard
except ImportError:
    CustomThemeColorCard = None
    print("CustomThemeColorCard cannot be imported, custom theme color functionality will be disabled")

# Import version detection card
try:
    from src.components.cards.Settings.version_check_card import VersionCheckCard
except ImportError:
    VersionCheckCard = None
    print("Unable to import VersionCheckCard, version detection will be disabled")

# Import log control card
try:
    from src.components.cards.Settings.log_control_card import LogControlCard
except ImportError:
    LogControlCard = None
    print("Unable to import LogControlCard, log management functionality will be disabled")

# Import FFmpeg status card
try:
    from src.components.cards.Settings.ffmpeg_status_card import FFmpegStatusCard
except ImportError:
    FFmpegStatusCard = None
    print("Unable to import FFmpegStatusCard, FFmpeg status detection functionality will be disabled")

# Import avatar settings card
try:
    from src.components.cards.Settings.avatar_setting_card import AvatarSettingCard
except ImportError:
    AvatarSettingCard = None
    print("Unable to import AvatarSettingCard, avatar setting function will be disabled")

# Import Debug mode card
try:
    from src.components.cards.Settings.debug_mode_card import DebugModeCard
except ImportError:
    DebugModeCard = None
    print("Unable to import DebugModeCard, Debug mode functionality will be disabled")

if hasattr(sys, '_MEIPASS'):
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = os.path.join(sys._MEIPASS, 'PyQt5', 'Qt', 'plugins')
import time
import json
import csv
import logging
import threading
import queue
import datetime
import traceback
import hashlib
import multiprocessing
import subprocess 
import struct
import re
import platform
from functools import lru_cache
from typing import Dict, List, Any, Set, Optional
from enum import Enum, auto

from src.ktx2_png import convert_ktx2_to_png as _convert_ktx2_to_png
from src.core.rbx_mesh import read_mesh as _read_roblox_mesh, export_mesh_obj as _export_mesh_obj

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,QButtonGroup,
    QFileDialog, QLabel, QFrame, QSizePolicy, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QIcon, QPixmap, QFont, QColor, QImage


from qfluentwidgets import (
    FluentWindow, NavigationItemPosition, setTheme, Theme,
    InfoBar, FluentIcon, PushButton, PrimaryPushButton,
    ComboBox, BodyLabel, CardWidget, TitleLabel, CaptionLabel,
    ProgressBar, CheckBox, RadioButton, TextEdit,
    MessageBox, StateToolTip, InfoBarPosition,
    StrongBodyLabel, SubtitleLabel, DisplayLabel,
    HyperlinkButton, TransparentPushButton, ScrollArea,
    IconWidget, SpinBox, LineEdit, PillPushButton, FlowLayout,
    SplashScreen, setThemeColor, SwitchButton  
)

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Central log processing system
class CentralLogHandler:
    """Central log processing system manages log display on all interfaces"""

    _instance = None  # Singleton instance
    _log_entries = []  # Store all log entries
    _text_edits = []   # All TextEdit controls to be updated
    _max_entries = 200  # Maximum number of log entries
    _theme = "auto"    # default theme
    _config_manager = None  # configuration manager
    _log_file_path = None  # Log file path

    @classmethod
    def getInstance(cls):
        """Get singleton instance"""
        if cls._instance is None:
            cls._instance = CentralLogHandler()
        return cls._instance
    
    def init_with_config(self, config_manager):
        """Initialize the log processor using the configuration manager"""
        self._config_manager = config_manager
        # Set log file path
        custom_output_dir = config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # Use custom path
            log_dir = os.path.join(custom_output_dir, "logs")
        else:
            # Use default path
            log_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "logs")
        
        os.makedirs(log_dir, exist_ok=True)
        self._log_file_path = os.path.join(log_dir, f"app_log_{datetime.datetime.now().strftime('%Y%m%d')}.txt")

    def register_text_edit(self, text_edit):
        """Register the TextEdit control to receive log updates"""
        if text_edit not in self._text_edits:
            self._text_edits.append(text_edit)
            # Initialization shows existing logs
            text_edit.clear()
            # Regenerate all log entries based on the current topic
            self._refresh_logs_in_text_edit(text_edit)

    def _refresh_logs_in_text_edit(self, text_edit):
        """Refresh all logs in TextEdit based on the current topic"""
        text_edit.clear()
        for entry in self._log_entries:
            # Parse plain text logs to extract prefixes and messages
            parts = entry.split("] ", 1)
            if len(parts) == 2:
                timestamp = parts[0] + "] "
                rest = parts[1]
                
                # Check prefix
                prefix = ""
                message = rest
                if rest.startswith("✓ "):
                    prefix = "✓ "
                    message = rest[2:]
                elif rest.startswith("⚠ "):
                    prefix = "⚠ "
                    message = rest[2:]
                elif rest.startswith("✗ "):
                    prefix = "✗ "
                    message = rest[2:]
                
                # Color based on prefix and current theme
                if prefix == "✓ ":
                    color = "#2ECC71"  # Success message - green
                elif prefix == "⚠ ":
                    color = "#FF8C00"  # Warning message - orange
                elif prefix == "✗ ":
                    color = "#FF0000"  # Error message - red
                else:
                    # Set default colors based on current theme
                    if self._theme == "light":
                        color = "black"  # Default black in light mode
                    else:
                        color = "white"  # Default white in dark mode
                
                # Create log entries in HTML format
                html_entry = f'<span style="color:{color}">{timestamp}{prefix}{message}</span>'
                text_edit.append(html_entry)
            else:
                # If it cannot be parsed, add the original entry directly
                text_edit.append(entry)
        
        text_edit.ensureCursorVisible()

    def set_theme(self, theme):
        """Set the current theme and refresh all log displays"""
        # Only refresh when the theme actually changes
        if self._theme != theme:
            self._theme = theme
            # Refresh logs in all TextEdit controls
            for text_edit in self._text_edits:
                try:
                    self._refresh_logs_in_text_edit(text_edit)
                except Exception:
                    pass  # Ignore controls that fail to refresh

    def add_log(self, message, prefix=""):
        """Add log entries and update all TextEdit controls"""
        # Add timestamp
        timestamp = datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S] ")
        
        # Determine message type and color based on prefix
        # Set default colors based on current theme
        if self._theme == "light":
            color = "black"  # Default black in light mode
        else:
            color = "white"  # Default white in dark mode
            
        # Special message types override default colors
        if prefix == "✓ ":
            color = "#008800"  # Success message - green
        elif prefix == "⚠ ":
            color = "#FF8C00"  # Warning message - orange
        elif prefix == "✗ ":
            color = "#FF0000"  # Error message - red
            
        # Create colored log entries in HTML format
        html_entry = f'<span style="color:{color}">{timestamp}{prefix}{message}</span>'
        plain_entry = f"{timestamp}{prefix}{message}"
        
        # Add to list of log entries (save plain text version for later processing)
        self._log_entries.append(plain_entry)
        
        # Limit the number of log entries
        if len(self._log_entries) > self._max_entries:
            self._log_entries = self._log_entries[-self._max_entries:]
            
        # Update all TextEdit controls
        for text_edit in self._text_edits:
            try:
                text_edit.append(html_entry)
                text_edit.ensureCursorVisible()
            except Exception:
                pass  # Ignore controls that failed to update
                
        # If log saving is enabled, save to file
        self._save_log_to_file(plain_entry)

    def clear_logs(self):
        """Clear all logs"""
        self._log_entries.clear()
        for text_edit in self._text_edits:
            try:
                text_edit.clear()
            except Exception:
                pass
                
    def _save_log_to_file(self, log_entry):
        """Save log to file"""
        if not self._config_manager or not self._config_manager.get("save_logs", False):
            return
            
        if not self._log_file_path:
            return
            
        try:
            with open(self._log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"{log_entry}\n")
        except Exception as e:
            # Avoid recursion errors and do not record errors when saving logs
            pass
            
    def save_crash_log(self, error_info, traceback_info):
        """Save crash log to file if Debug mode is enabled"""
        # Check whether Debug mode is on
        if not self._config_manager or not self._config_manager.get("debug_mode_enabled", True):
            return None
            
        # Get output path
        custom_output_dir = self._config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # Use custom path
            crash_log_dir = os.path.join(custom_output_dir, "crash_logs")
        else:
            # Use default path
            crash_log_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "crash_logs")
            
        # Make sure the directory exists
        os.makedirs(crash_log_dir, exist_ok=True)
        
        # Generate crash log file name (including timestamp)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        crash_log_path = os.path.join(crash_log_dir, f"crash_log_{timestamp}.txt")
        
        try:
            with open(crash_log_path, 'w', encoding='utf-8') as f:
                # Write error message
                f.write("=== Roblox Audio Extractor Crash Report ===\n")
                f.write(f"Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Error: {error_info}\n\n")
                f.write("=== Detailed stack trace ===\n")
                f.write(f"{traceback_info}\n\n")
                
                # Write all log records
                f.write("=== Logging ===\n")
                for entry in self._log_entries:
                    f.write(f"{entry}\n")
                    
            return crash_log_path
        except Exception:
            return None

# Delayed import library list
_LIBS_IMPORTED = False
gzip = shutil = subprocess = Fore = Style = init = None


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


# Profile management
class ConfigManager:
    """Profile manager"""

    def __init__(self):
        self.config_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        self.config_file = os.path.join(self.config_dir, "config.json")
        os.makedirs(self.config_dir, exist_ok=True)
        
        # PyQt-Fluent-Widgets configuration file path
        self.qfluent_config_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
        self.qfluent_config_file = os.path.join(self.qfluent_config_dir, "config.json")
        os.makedirs(self.qfluent_config_dir, exist_ok=True)
        
        self.config = self.load_config()

    def load_config(self):
        """Load configuration file"""
        default_config = {
            "language": "en",  # English only
            "theme": "auto",  # light, dark, auto
            "last_directory": "",
            "threads": min(32, multiprocessing.cpu_count() * 2),
            "classification_method": "duration",
            "custom_output_dir": "",  # Customize the output directory, an empty string means use the default path
            "save_logs": False,  # Whether to save the log
            "auto_open_output_dir": True,  # Whether to automatically open the output directory after extraction is completed
            "use_custom_theme_color": False,  # Whether to use custom theme colors
            "theme_color": "#0078d4",  # Default theme color
            "export_as_rbxm": True,  # Mesh export: whether to export RBXM
            "export_as_obj": True,  # Mesh export: whether to export OBJ
            "export_as_fbx": False  # Mesh export: whether to export FBX
        }

        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # Merge default configuration, ensuring all required keys are present
                    for key, value in default_config.items():
                        if key not in config:
                            config[key] = value
                    return config
            else:
                return default_config
        except Exception as e:
            logger.error(f"Failed to load config file: {e}")
            return default_config

    def save_config(self):
        """Save configuration file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
                
            # Synchronize theme color and theme mode to PyQt-Fluent-Widgets configuration
            self.sync_theme_to_qfluent()
        except Exception as e:
            logger.error(f"Failed to save config file: {e}")

    def sync_theme_to_qfluent(self):
        """Synchronize theme settings to PyQt-Fluent-Widgets configuration file"""
        try:
            # Default configuration
            qfluent_config = {
                "QFluentWidgets": {
                    "ThemeMode": "Auto",
                    "ThemeColor": "#ff0078d4"
                }
            }
            
            # Read existing configuration if it exists
            if os.path.exists(self.qfluent_config_file):
                try:
                    with open(self.qfluent_config_file, 'r', encoding='utf-8') as f:
                        qfluent_config = json.load(f)
                except:
                    pass
            
            # Make sure the QFluentWidgets key exists
            if "QFluentWidgets" not in qfluent_config:
                qfluent_config["QFluentWidgets"] = {}
                
            # synchronous theme mode
            theme_mode = self.config.get("theme", "auto")
            if theme_mode == "dark":
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Dark"
            elif theme_mode == "light":
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Light"
            else:
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Auto"
                
            # Sync theme color
            use_custom_color = self.config.get("use_custom_theme_color", False)
            if use_custom_color:
                # Get the custom theme color, make sure it is in hexadecimal color format with # prefix
                theme_color = self.config.get("theme_color", "#0078d4")
                if not theme_color.startswith('#'):
                    theme_color = f"#{theme_color}"
                
                # PyQt-Fluent-Widgets requires ARGB format with ff prefix
                if len(theme_color) == 7:  # #RRGGBB format
                    theme_color = f"#ff{theme_color[1:]}"
                    
                qfluent_config["QFluentWidgets"]["ThemeColor"] = theme_color
            
            # Save to PyQt-Fluent-Widgets configuration file
            with open(self.qfluent_config_file, 'w', encoding='utf-8') as f:
                json.dump(qfluent_config, f, indent=4, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"Failed to sync theme to PyQt-Fluent-Widgets: {e}")

    def get(self, key, default=None):
        """Get configuration value"""
        return self.config.get(key, default)

    def set(self, key, value):
        """Set configuration values"""
        self.config[key] = value
        self.save_config()


# Classification method enumeration
class ClassificationMethod(Enum):
    """Audio classification method enumeration"""
    DURATION = auto()  # Sorted by duration
    SIZE = auto()  # Sort by size


def import_libs():
    """Import libraries on demand to reduce startup time and memory usage"""
    global gzip, shutil, hashlib, multiprocessing
    global subprocess, ThreadPoolExecutor, Fore, Style, init, _LIBS_IMPORTED

    if _LIBS_IMPORTED:
        return

    # Import standard library
    import gzip
    import shutil
    import hashlib
    import multiprocessing
    import subprocess

    # Import third-party libraries
    try:
        from colorama import init
        init()
    except ImportError:
        # Create fake colorama object
        class DummyColorama:
            def __getattr__(self, name):
                return ""

        Fore = DummyColorama()
        Style = DummyColorama()

        def dummy_init():
            pass

        init = dummy_init
        logger.warning("Colorama library not found, color output will not be displayed. Please use pip install colorama to install.")
        logger.warning(
            "Colorama library not found, colored output won't be displayed. Install with: pip install colorama.")

    _LIBS_IMPORTED = True


def get_roblox_default_dir():
    """Get the Roblox cache directory path on Windows."""
    try:
        local_app_data = os.environ.get(
            "LOCALAPPDATA", os.path.join(os.path.expanduser("~"), "AppData", "Local")
        )
        temp_dir = os.environ.get("TEMP", os.environ.get("TMP", os.path.join(local_app_data, "Temp")))
        candidates = [
            os.path.join(temp_dir, "Roblox", "rbx-storage"),
            os.path.join(local_app_data, "Roblox", "rbx-storage"),
            os.path.join(temp_dir, "Roblox", "http"),
            os.path.join(local_app_data, "Roblox", "http"),
        ]

        for candidate in candidates:
            if os.path.isdir(candidate):
                return candidate
        return candidates[0]
    except Exception as e:
        # Return an empty string on error.
        print(f"Error getting default Roblox path: {e}")
        return ""


_CACHE_ASSET_EXTENSIONS = {
    ".png": ("Images", "png"), ".jpg": ("Images", "jpg"),
    ".jpeg": ("Images", "jpg"), ".jfif": ("Images", "jpg"),
    ".webp": ("Images", "webp"), ".bmp": ("Images", "bmp"),
    ".gif": ("Images", "gif"), ".tif": ("Images", "tiff"),
    ".tiff": ("Images", "tiff"), ".avif": ("Images", "avif"),
    ".heic": ("Images", "heic"), ".svg": ("Images", "svg"),
    ".ktx": ("Textures", "ktx"),
    ".ktx2": ("Textures", "ktx2"), ".dds": ("Textures", "dds"),
    ".ogg": ("Audio", "ogg"), ".mp3": ("Audio", "mp3"),
    ".wav": ("Audio", "wav"), ".flac": ("Audio", "flac"),
    ".m4a": ("Audio", "m4a"), ".aac": ("Audio", "aac"),
    ".aiff": ("Audio", "aiff"), ".aif": ("Audio", "aiff"),
    ".rbxm": ("Models", "rbxm"),
    ".rbxmx": ("Models", "rbxmx"), ".rbxl": ("Models", "rbxl"),
    ".rbxlx": ("Models", "rbxlx"), ".mesh": ("Meshes", "mesh"),
    ".ttf": ("Fonts", "ttf"), ".otf": ("Fonts", "otf"),
    ".woff": ("Fonts", "woff"), ".woff2": ("Fonts", "woff2"),
    ".webm": ("Video", "webm"), ".mp4": ("Video", "mp4"),
    ".avi": ("Video", "avi"), ".ts": ("Video", "ts"),
    ".m4s": ("Video", "m4s"),
    ".m3u8": ("Metadata", "m3u8"), ".json": ("Metadata", "json"),
    ".xml": ("Metadata", "xml"), ".txt": ("Metadata", "txt"),
    ".lua": ("Scripts", "lua"), ".luau": ("Scripts", "luau"),
    ".zip": ("Other", "zip"), ".gz": ("Other", "gz"),
    ".pdf": ("Other", "pdf"),
}


def _cache_payload_info(file_path):
    """Return the payload offset and source URL for a raw file or RBXH cache entry."""
    try:
        file_size = os.path.getsize(file_path)
        with open(file_path, "rb") as cache_file:
            header = cache_file.read(12)
            if header.startswith((b"HTTP/", b"HTTP ")):
                cache_file.seek(0)
                http_header = cache_file.read(8192)
                separator = http_header.find(b"\r\n\r\n")
                if separator >= 0:
                    return separator + 4, ""
                separator = http_header.find(b"\n\n")
                if separator >= 0:
                    return separator + 2, ""
                return 0, ""
            if header[:4] != b"RBXH" or len(header) < 12:
                return 0, ""

            version, url_length = struct.unpack_from("<II", header, 4)
            if version > 16 or url_length > 8192:
                return 0, ""

            url_bytes = cache_file.read(url_length)
            if len(url_bytes) != url_length:
                return 0, ""
            source_url = url_bytes.split(b"\x00", 1)[0].decode("utf-8", "replace")
            metadata = cache_file.read(25)
            payload_offset = 12 + url_length + 25
            if len(metadata) >= 17 and payload_offset <= file_size:
                content_length = struct.unpack_from("<I", metadata, 13)[0]
                if content_length and file_size - payload_offset != content_length:
                    candidate_offset = file_size - content_length
                    if payload_offset <= candidate_offset <= file_size:
                        payload_offset = candidate_offset
            if payload_offset > file_size:
                return 0, ""
            return payload_offset, source_url
    except OSError:
        return 0, ""


_ASSET_ID_URL_PATTERNS = (
    re.compile(r"[?&](?:id|assetid|asset_id|assetId)=(\d+)", re.IGNORECASE),
    re.compile(r"rbxassetid://(\d+)", re.IGNORECASE),
    re.compile(r"/asset(?:s)?/(\d+)(?:[/?#]|$)", re.IGNORECASE),
)


def _extract_asset_id_from_url(source_url):
    """Return the asset id from a Roblox cache URL, or an empty string."""
    if not source_url:
        return ""
    for pattern in _ASSET_ID_URL_PATTERNS:
        match = pattern.search(source_url)
        if match:
            return match.group(1)
    return ""


def _extract_asset_id_from_name(name):
    if not name:
        return ""
    match = re.search(r"[\[\(](\d+)[\]\)](?:\.[A-Za-z0-9]+)?\s*$", name)
    return match.group(1) if match else ""


def _asset_id_suffix(asset_id):
    return f" [{asset_id}]" if asset_id else ""


def _asset_id_for_cache_file(file_path):
    try:
        _, source_url = _cache_payload_info(file_path)
    except Exception:
        source_url = ""
    asset_id = _extract_asset_id_from_url(source_url)
    if not asset_id:
        stem, _ = os.path.splitext(os.path.basename(file_path))
        asset_id = _extract_asset_id_from_name(stem)
    return asset_id


def _classify_cache_asset(sample, source_url=""):
    """Classify common Roblox cache payloads by file signature and URL extension."""
    if not sample:
        return "Other", "bin"

    head = sample[:64]
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "Images", "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "Images", "jpg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "Images", "gif"
    if head.startswith(b"BM"):
        return "Images", "bmp"
    if head.startswith((b"II*\x00", b"MM\x00*")):
        return "Images", "tiff"
    if head.startswith(b"RIFF") and len(sample) >= 12:
        riff_type = sample[8:12]
        if riff_type == b"WEBP":
            return "Images", "webp"
        if riff_type == b"WAVE":
            return "Audio", "wav"
        if riff_type == b"AVI ":
            return "Video", "avi"
    if head.startswith(b"\xabKTX 20\xbb\r\n\x1a\n"):
        return "Textures", "ktx2"
    if head.startswith(b"\xabKTX 11\xbb\r\n\x1a\n"):
        return "Textures", "ktx"
    if head.startswith(b"DDS "):
        return "Textures", "dds"
    if head.startswith(b"OggS"):
        return "Audio", "ogg"
    if head.startswith(b"fLaC"):
        return "Audio", "flac"
    if head.startswith(b"FORM") and sample[8:12] in (b"AIFF", b"AIFC"):
        return "Audio", "aiff"
    if head.startswith(b"ID3"):
        return "Audio", "mp3"
    if len(sample) > 1 and sample[0] == 0xff and sample[1] & 0xf6 == 0xf0:
        return "Audio", "aac"
    if (len(sample) > 1 and sample[0] == 0xff and sample[1] & 0xe0 == 0xe0
            and (sample[1] >> 1) & 0x03):
        return "Audio", "mp3"
    if head.startswith(b"\x1aE\xdf\xa3"):
        return "Video", "webm"
    if len(sample) >= 376 and sample[0] == 0x47 and sample[188] == 0x47 and sample[376] == 0x47:
        return "Video", "ts"
    if any(sample[:32].find(box_type) >= 0 for box_type in (b"styp", b"moof")):
        return "Video", "m4s"
    ftyp_offset = sample[:32].find(b"ftyp")
    if ftyp_offset >= 0 and len(sample) >= ftyp_offset + 8:
        major_brand = sample[ftyp_offset + 4:ftyp_offset + 8].lower()
        url_ext = os.path.splitext(source_url.split("?", 1)[0])[1].lower()
        if major_brand.startswith((b"m4a", b"m4b")) or url_ext in (".m4a", ".m4b"):
            return "Audio", url_ext[1:] if url_ext in (".m4a", ".m4b") else major_brand[:3].decode("ascii")
        if major_brand.startswith((b"avif", b"avis")):
            return "Images", "avif"
        if major_brand.startswith((b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1")):
            return "Images", "heic"
        return "Video", "mp4"
    if head.startswith((b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf")):
        return "Fonts", "otf" if head.startswith(b"OTTO") else "ttf"
    if head.startswith(b"wOFF"):
        return "Fonts", "woff"
    if head.startswith(b"wOF2"):
        return "Fonts", "woff2"
    if head.startswith(b"version "):
        return "Meshes", "mesh"
    if sample.startswith(b"<roblox!"):
        model_extension = os.path.splitext(source_url.split("?", 1)[0])[1].lower()
        model_extension = model_extension if model_extension in (".rbxm", ".rbxl") else ".rbxm"
        model_extension = model_extension[1:]
        if any(marker in sample[:1_000_000] for marker in (b"KeyframeSequence", b"CurveAnimation", b"AnimationClip")):
            return "Animations", model_extension
        return "Models", model_extension

    text_sample = sample.lstrip(b"\xef\xbb\xbf \t\r\n")
    if b"<roblox" in text_sample[:8192]:
        model_extension = os.path.splitext(source_url.split("?", 1)[0])[1].lower()
        model_extension = model_extension if model_extension in (".rbxmx", ".rbxlx") else ".rbxmx"
        model_extension = model_extension[1:]
        if any(marker in sample[:1_000_000] for marker in (b"KeyframeSequence", b"CurveAnimation", b"AnimationClip")):
            return "Animations", model_extension
        return "Models", model_extension
    if text_sample.startswith(b"#EXTM3U"):
        return "Metadata", "m3u8"
    if text_sample.startswith((b"{", b"[")):
        return "Metadata", "json"
    if text_sample.startswith(b"<svg") or b"<svg" in text_sample[:8192]:
        return "Images", "svg"
    if text_sample.startswith(b"<?xml"):
        return "Metadata", "xml"
    if head.startswith(b"%PDF"):
        return "Other", "pdf"
    if head.startswith(b"PK\x03\x04"):
        return "Other", "zip"
    if head.startswith(b"\x1f\x8b"):
        return "Other", "gz"

    url_extension = os.path.splitext(source_url.split("?", 1)[0])[1].lower()
    if url_extension in _CACHE_ASSET_EXTENSIONS:
        return _CACHE_ASSET_EXTENSIONS[url_extension]
    if text_sample and sum(byte in b"\t\n\r" or 32 <= byte <= 126 for byte in text_sample[:1024]) / min(len(text_sample), 1024) > 0.9:
        return "Metadata", "txt"
    return "Other", "bin"


def _convert_ktx2_with_cli(input_path, output_path):
    """Fallback to Khronos' KTX CLI for KTX2 formats not decoded in-process."""
    import shutil as path_shutil
    import subprocess as process

    executable = path_shutil.which("ktx") or path_shutil.which("ktx.exe")
    if not executable:
        return False, "no KTX CLI is available for this texture format"
    generated_png_path = output_path + ".png"
    try:
        result = process.run(
            [executable, "extract", "--level", "0", "--transcode", "rgba8", input_path, output_path],
            stdout=process.PIPE,
            stderr=process.PIPE,
            timeout=120,
            creationflags=getattr(process, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode == 0:
            for candidate_path in (output_path, generated_png_path):
                if os.path.isfile(candidate_path):
                    with open(candidate_path, "rb") as png_file:
                        if png_file.read(8) == b"\x89PNG\r\n\x1a\n":
                            if candidate_path != output_path:
                                os.replace(candidate_path, output_path)
                            return True, ""
        error_message = result.stderr.decode("utf-8", "replace").strip()
        for candidate_path in (output_path, generated_png_path):
            try:
                if os.path.exists(candidate_path):
                    os.remove(candidate_path)
            except OSError:
                pass
        return False, error_message or "KTX CLI could not export a PNG image"
    except Exception as error:
        for candidate_path in (output_path, generated_png_path):
            try:
                if os.path.exists(candidate_path):
                    os.remove(candidate_path)
            except OSError:
                pass
        return False, str(error)


class Language(Enum):
    """Supported language enum."""
    ENGLISH = auto()


class LanguageManager:
    """Language manager. The application uses English only."""

    def __init__(self, config_manager=None):
        """Initialize the language manager with English text."""
        self.ENGLISH = Language.ENGLISH
        self.config_manager = config_manager

        # Translation dictionary with a nested structure.
        self._load_translations()

        # The application always uses English.
        self.current_language = self.ENGLISH

        self._cache = {}  # Cache messages for better performance.

    def _load_translations(self):
        """Load translation files"""
        self.translations = {
            # Avatar settings related
            "avatar_settings": {
                self.ENGLISH: "Avatar Settings"
            },
            "disable_avatar_auto_update": {
                self.ENGLISH: "Disable Sidebar Avatar Auto-Update"
            },
            "avatar_auto_update_tip": {
                self.ENGLISH: "Speed up program startup time"
            },
            
            "app_name": {
                self.ENGLISH: "Roblox Audio Extractor"
            },
            "title": {
                self.ENGLISH: f"Roblox Audio Extractor v{VERSION}",
            },
            "welcome_message": {
                self.ENGLISH: "Welcome to Roblox Audio Extractor!",
            },
            "extract_audio": {
                self.ENGLISH: "Extract Audio",
            },
            "extract": {
                self.ENGLISH: "Extract",
            },
            "extract_images": {
                self.ENGLISH: "Extract Images",
            },
            "extract_textures": {
                self.ENGLISH: "Extract Textures",
            },
            "extract_meshes": {
                self.ENGLISH: "Extract Meshes",
            },
            "extract_rbxm_meshes": {
                self.ENGLISH: "Export RBXM Meshes",
            },
            "mesh_source": {
                self.ENGLISH: "RBXM file or folder",
            },
            "mesh_source_placeholder": {
                self.ENGLISH: "Path to a .rbxm/.rbxmx file, or a folder with models",
            },
            "select_rbxm_file": {
                self.ENGLISH: "Select RBXM file",
            },
            "select_rbxm_folder": {
                self.ENGLISH: "Select model folder",
            },
            "browse_file": {
                self.ENGLISH: "File",
            },
            "browse_folder": {
                self.ENGLISH: "Folder",
            },
            "export_formats": {
                self.ENGLISH: "Export formats",
            },
            "export_as_rbxm": {
                self.ENGLISH: "Export as RBXM",
            },
            "export_as_obj": {
                self.ENGLISH: "Export as OBJ",
            },
            "export_as_fbx": {
                self.ENGLISH: "Export as FBX",
            },
            "start_mesh_export": {
                self.ENGLISH: "Export Meshes",
            },
            "mesh_hint": {
                self.ENGLISH: "Every part is triangulated from its CFrame, Size and shape. RBXM files only store mesh asset ids, so MeshParts and unions are exported as bounding boxes.",
            },
            "select_export_format": {
                self.ENGLISH: "Select at least one export format",
            },
            "no_rbxm_files": {
                self.ENGLISH: "No .rbxm, .rbxmx or .rbxl files were found",
            },
            "mesh_processing_file": {
                self.ENGLISH: "Exporting {}...",
            },
            "mesh_files_written": {
                self.ENGLISH: "Wrote {} ({} parts, {} triangles)",
            },
            "mesh_export_failed": {
                self.ENGLISH: "Failed to export {}: {}",
            },
            "mesh_export_complete": {
                self.ENGLISH: "Mesh export completed!",
            },
            "mesh_export_summary": {
                self.ENGLISH: "Models: {} | Exported: {} | Errors: {}",
            },
            "extract_other_assets": {
                self.ENGLISH: "Extract Models & More",
            },
            "extract_all_assets": {
                self.ENGLISH: "Extract All Assets",
            },
            "asset_extract_description": {
                self.ENGLISH: "Scan Roblox cache payloads and export supported images, textures, sounds, videos, models, animations, fonts, metadata, and unrecognized data. Cache wrappers are removed, meshes are converted to OBJ when possible, and asset IDs are added to file names when available.",
            },
            "other_asset_extract_description": {
                self.ENGLISH: "Extract Roblox models and places, animation sequences, fonts, cached videos, translation and playlist metadata, plus unrecognized payloads. Meshes are converted to OBJ when possible and asset IDs are added to file names.",
            },
            "image_extract_description": {
                self.ENGLISH: "Find and export cached PNG, JPEG, GIF, BMP, and WebP images, including thumbnails.",
            },
            "texture_extract_description": {
                self.ENGLISH: "Export cached KTX and DDS textures. Choose whether to also create PNGs from supported KTX2 textures.",
            },
            "convert_ktx2_to_png_option": {
                self.ENGLISH: "Also export KTX2 textures as PNG (keep the original .ktx2)",
            },
            "ktx2_conversion_success": {
                self.ENGLISH: "Created PNG texture: {}",
            },
            "ktx2_conversion_warning": {
                self.ENGLISH: "Could not convert KTX2 texture {}: {}. The original file was kept.",
            },
            "asset_scanning": {
                self.ENGLISH: "Scanning cache payloads...",
            },
            "asset_found": {
                self.ENGLISH: "Found {} matching cache assets.",
            },
            "asset_extraction_complete": {
                self.ENGLISH: "Extracted {} assets to {}.",
            },
            "asset_copy_errors": {
                self.ENGLISH: "Could not export {} assets.",
            },
            "asset_no_files_found": {
                self.ENGLISH: "No matching cache assets were found.",
            },
            "asset_progress": {
                self.ENGLISH: "{} / {} assets",
            },
            "asset_output_directory": {
                self.ENGLISH: "Output directory: {}",
            },
            "mesh_extract_description": {
                self.ENGLISH: "Scan Roblox cache files for mesh data and convert supported versions to readable OBJ files. Original versions that cannot be decoded are saved as .mesh. Asset IDs are added to file names when available.",
            },
            "mesh_output_directory": {
                self.ENGLISH: "Output directory: {}",
            },
            "mesh_scanning": {
                self.ENGLISH: "Scanning cache for Roblox meshes...",
            },
            "mesh_found": {
                self.ENGLISH: "Found {} Roblox mesh files.",
            },
            "mesh_extraction_complete": {
                self.ENGLISH: "Converted {} mesh files to {}.",
            },
            "mesh_copy_errors": {
                self.ENGLISH: "Could not convert {} mesh files.",
            },
            "mesh_parse_warning": {
                self.ENGLISH: "Could not convert {} ({}); saved the original .mesh file instead.",
            },
            "mesh_no_files_found": {
                self.ENGLISH: "No Roblox mesh files were found in this directory.",
            },
            "mesh_progress": {
                self.ENGLISH: "{} / {} mesh files",
            },
            "view_history": {
                self.ENGLISH: "History",
            },
            "clear_history": {
                self.ENGLISH: "Clear History",
            },
            "language_settings": {
                self.ENGLISH: "Settings",
            },
            "about": {
                self.ENGLISH: "About",
            },
            'clear_cache': {
                self.ENGLISH: "Cache",
            },
            'cache_description': {
                self.ENGLISH: "Clear all audio cache files with 'oggs' in their names from the default cache directory.\n\nUse this when you want to extract audio from a specific game: clear the cache first, then run the game until it's fully loaded before extracting.",
            },
            'confirm_clear_cache': {
                self.ENGLISH: "Are you sure you want to clear all audio cache files?\n\nThis operation cannot be undone.",
            },
            'cache_cleared': {
                self.ENGLISH: "Successfully cleared {0} of {1} audio cache files.",
            },
            'no_cache_found': {
                self.ENGLISH: "No audio cache files found.",
            },
            'clear_cache_failed': {
                self.ENGLISH: "Failed to clear cache: {0}",
            },
            'cache_location': {
                self.ENGLISH: "Cache Directory",
            },
            'cache_dir_not_found': {
                self.ENGLISH: "Cache directory not found.",
            },
            "error_occurred": {
                self.ENGLISH: "An error occurred: {}",
            },
            "history_stats": {
                self.ENGLISH: "Extract History Statistics",
            },
            "files_recorded": {
                self.ENGLISH: "Files recorded: {}",
            },
            "history_file_location": {
                self.ENGLISH: "History file: {}",
            },
            "confirm_clear_history": {
                self.ENGLISH: "Are you sure you want to clear all extraction history?\n\nThis operation cannot be undone.",
            },
            "history_cleared": {
                self.ENGLISH: "Extraction history has been cleared.",
            },
            "operation_cancelled": {
                self.ENGLISH: "Operation cancelled.",
            },
            # Added translations related to classification methods
            "classification_method": {
                self.ENGLISH: "Classification Method",
            },
            "classify_by_duration": {
                self.ENGLISH: "By audio duration (requires FFmpeg)",
            },
            "classify_by_size": {
                self.ENGLISH: "By file size",
            },
            "ffmpeg_not_found_warning": {
                self.ENGLISH: "⚠ FFmpeg not found. Duration classification may not work correctly.",
            },
            # Language settings related
            "restart_required": {
                self.ENGLISH: "Restart Required",
            },
            "restart_message": {
                self.ENGLISH: "The language change will take effect after restarting the application.\n\nWould you like to restart now?",
            },
            "language_saved": {
                self.ENGLISH: "Language setting saved. Please restart the application.",
            },
            "current_language": {
                self.ENGLISH: "Current language",
            },
            "select_language": {
                self.ENGLISH: "Select language",
            },
            # Theme settings
            "theme_settings": {
                self.ENGLISH: "Theme Settings",
            },
            "theme_light": {
                self.ENGLISH: "Light Theme",
            },
            "theme_dark": {
                self.ENGLISH: "Dark Theme",
            },
            "theme_system": {
                self.ENGLISH: "Follow System",
            },
            "theme_changed": {
                self.ENGLISH: "Theme changed to: {}",
            },
            # Generic UI text
            "browse": {
                self.ENGLISH: "Browse",
            },
            "start_extraction": {
                self.ENGLISH: "Start Extraction",
            },
            "processing": {
                self.ENGLISH: "Processing...",
            },
            "apply": {
                self.ENGLISH: "Apply",
            },
            "save": {
                self.ENGLISH: "Save",
            },
            "cancel": {
                self.ENGLISH: "Cancel",
            },
            "confirm": {
                self.ENGLISH: "Confirm",
            },
            "settings": {
                self.ENGLISH: "Settings",
            },
            "home": {
                self.ENGLISH: "Home",
            },
            "directory": {
                self.ENGLISH: "Directory",
            },
            "task_running": {
                self.ENGLISH: "Task Running",
            },
            "task_completed": {
                self.ENGLISH: "Task Completed",
            },
            "task_failed": {
                self.ENGLISH: "Task Failed",
            },
            "task_canceled": {
                self.ENGLISH: "Task Canceled",
            },
            "ready": {
                self.ENGLISH: "Ready",
            },
            "restart_now": {
                self.ENGLISH: "Restart Now",
            },
            "restart_later": {
                self.ENGLISH: "Restart Later",
            },
            "about_description": {
                self.ENGLISH: "An open-source tool for extracting audio files from Roblox cache. Files can be classified by audio duration or file size.",
            },
            "features": {
                self.ENGLISH: "Features",
            },
            "feature_1": {
                self.ENGLISH: "Fast multithreaded extraction",
            },
            "feature_2": {
                self.ENGLISH: "Auto duplicate detection",
            },
            "feature_3": {
                self.ENGLISH: "Audio classification by duration or size",
            },
            "feature_4": {
                self.ENGLISH: "Automatic MP3 conversion",
            },
            "default_dir": {
                self.ENGLISH: "Default directory",
            },
            "input_dir": {
                self.ENGLISH: "Enter directory (press Enter for default)",
            },
            "dir_not_exist": {
                self.ENGLISH: "Directory does not exist: {}",
            },
            "create_dir_prompt": {
                self.ENGLISH: "Create directory?",
            },
            "dir_created": {
                self.ENGLISH: "Directory created: {}",
            },
            "dir_create_failed": {
                self.ENGLISH: "Failed to create directory: {}",
            },
            "processing_info": {
                self.ENGLISH: "Processing Options",
            },
            "info_duration_categories": {
                self.ENGLISH: "Files will be organized by audio duration into different folders",
            },
            "info_size_categories": {
                self.ENGLISH: "Files will be organized by file size into different folders",
            },
            "info_mp3_conversion": {
                self.ENGLISH: "You can convert OGG files to MP3 after extraction",
            },
            "info_skip_downloaded": {
                self.ENGLISH: "Previously extracted files will be skipped automatically",
            },
            "threads_prompt": {
                self.ENGLISH: "Number of threads",
            },
            "threads_min_error": {
                self.ENGLISH: "Number of threads must be at least 1",
            },
            "threads_high_warning": {
                self.ENGLISH: "Using a high number of threads may slow down your computer",
            },
            "confirm_high_threads": {
                self.ENGLISH: "Continue with high thread count anyway?",
            },
            "threads_adjusted": {
                self.ENGLISH: "Thread count adjusted to: {}",
            },
            "input_invalid": {
                self.ENGLISH: "Invalid input, using default value",
            },
            "extraction_complete": {
                self.ENGLISH: "Extraction completed successfully!",
            },
            "processed": {
                self.ENGLISH: "Processed: {} files",
            },
            "skipped_duplicates": {
                self.ENGLISH: "Skipped duplicates: {} files",
            },
            "skipped_already_processed": {
                self.ENGLISH: "Skipped already processed: {} files",
            },
            "errors": {
                self.ENGLISH: "Errors: {} files",
            },
            "time_spent": {
                self.ENGLISH: "Time spent: {:.2f} seconds",
            },
            "files_per_sec": {
                self.ENGLISH: "Processing speed: {:.2f} files/second",
            },
            "output_dir": {
                self.ENGLISH: "Output directory: {}",
            },
            "convert_to_mp3_prompt": {
                self.ENGLISH: "Convert to MP3 after extraction",
            },
            "mp3_conversion_complete": {
                self.ENGLISH: "MP3 conversion completed!",
            },
            "converted": {
                self.ENGLISH: "Converted: {} of {} files",
            },
            "mp3_conversion_failed": {
                self.ENGLISH: "MP3 conversion failed: {}",
            },
            "opening_output_dir": {
                self.ENGLISH: "Opening {} output directory...",
            },
            "manual_navigate": {
                self.ENGLISH: "Please navigate manually to: {}",
            },
            "no_files_processed": {
                self.ENGLISH: "No files were processed",
            },
            "total_runtime": {
                self.ENGLISH: "Total runtime: {:.2f} seconds",
            },
            "canceled_by_user": {
                self.ENGLISH: "Operation canceled by user",
            },
            "scanning_files": {
                self.ENGLISH: "Scanning for files...",
            },
            "found_files": {
                self.ENGLISH: "Found {} files in {:.2f} seconds",
            },
            "no_files_found": {
                self.ENGLISH: "No files found in the specified directory",
            },
            "processing_with_threads": {
                self.ENGLISH: "Processing with {} threads...",
            },
            "mp3_category": {
                self.ENGLISH: "MP3",
            },
            "ogg_category": {
                self.ENGLISH: "OGG",
            },
            "readme_title": {
                self.ENGLISH: "Roblox Audio Files - Classification Information",
            },
            "ffmpeg_not_installed": {
                self.ENGLISH: "FFmpeg is not installed. Please install FFmpeg to convert files and get duration information.",
            },
            "no_ogg_files": {
                self.ENGLISH: "No OGG files found to convert",
            },
            "mp3_conversion": {
                self.ENGLISH: "Converting {} OGG files to MP3...",
            },
            "language_set": {
                self.ENGLISH: "Language set to: {}",
            },
            "about_title": {
                self.ENGLISH: "About Roblox Audio Extractor",
            },
            "about_version": {
                self.ENGLISH: f"Version {VERSION}",
            },
            "about_author": {
                self.ENGLISH: "Created by bloonkyyrr",
            },
            "about_license": {
                self.ENGLISH: "License: GNU AGPLv3",
            },
            "github_link": {
                self.ENGLISH: "View on GitHub",
            },
            "mp3_conversion_info": {
                self.ENGLISH: "Starting MP3 conversion...",
            },
            "getting_duration": {
                self.ENGLISH: "Getting audio duration...",
            },
            "duration_unknown": {
                self.ENGLISH: "Unknown duration",
            },
            "readme_duration_title": {
                self.ENGLISH: "Audio Duration Categories:",
            },
            "readme_size_title": {
                self.ENGLISH: "File Size Categories:",
            },
            "classification_method_used": {
                self.ENGLISH: "Classification method: {}",
            },
            "classification_by_duration": {
                self.ENGLISH: "by audio duration",
            },
            "classification_by_size": {
                self.ENGLISH: "by file size",
            },
            "quick_start": {
                self.ENGLISH: "Quick Start",
            },
            "recent_activity": {
                self.ENGLISH: "Recent Activity",
            },
            "system_info": {
                self.ENGLISH: "System Information",
            },
            "cpu_cores": {
                self.ENGLISH: "CPU Cores",
            },
            "recommended_threads": {
                self.ENGLISH: "Recommended Threads",
            },
            "ffmpeg_status": {
                self.ENGLISH: "FFmpeg Status",
            },
            "available": {
                self.ENGLISH: "Available",
            },
            "not_available": {
                self.ENGLISH: "Not Available",
            },
            "open_directory": {
                self.ENGLISH: "Open Directory",
            },
            "copy_path": {
                self.ENGLISH: "Copy Path",
            },
            "app_settings": {
                self.ENGLISH: "Application Settings",
            },
            "language_region": {
                self.ENGLISH: "Language & Region",
            },
            "appearance": {
                self.ENGLISH: "Appearance",
            },
            "performance": {
                self.ENGLISH: "Performance",
            },
            "about_section": {
                self.ENGLISH: "About",
            },
            "view_history_file": {
                self.ENGLISH: "View History File",
            },
            "history_overview": {
                self.ENGLISH: "History Overview",
            },
            "tech_stack": {
                self.ENGLISH: "Tech Stack",
            },
            "purpose": {
                self.ENGLISH: "Purpose",
            },
            "packaging": {
                self.ENGLISH: "Packaging",
            },
            "license": {
                self.ENGLISH: "License",
            },
            "operating_system": {
                self.ENGLISH: "Operating System",
            },
            "python_version": {
                self.ENGLISH: "Python Version",
            },
            "ui_upgraded": {
                self.ENGLISH: "UI upgraded to PyQt-Fluent-Widget",
            },
            "config_file_location": {
                self.ENGLISH: "Config file location: {}",
            },
            "total_files": {
                self.ENGLISH: "Total extraction files: {}",
            },
            "avg_files_per_extraction": {
                self.ENGLISH: "Average per extraction: {} files",
            },
            "history_file_size": {
                self.ENGLISH: "History file size: {} KB",
            },
            "links_and_support": {
                self.ENGLISH: "Links and Support",
            },
            "default_threads": {
                self.ENGLISH: "Default thread count",
            },
            "default_mp3_conversion": {
                self.ENGLISH: "Default MP3 conversion",
            },
            "enabled": {
                self.ENGLISH: "Enabled",
            },
            "disabled": {
                self.ENGLISH: "Disabled",
            },
            "saved": {
                self.ENGLISH: "Saved: {}",
            },
            "yes": {
                self.ENGLISH: "Yes",
            },
            "no": {
                self.ENGLISH: "No",
            },
            # Translations related to theme color settings
            "theme_color_settings": {
                self.ENGLISH: "Theme Color Settings",
            },
            "theme_color_default": {
                self.ENGLISH: "Default Color",
            },
            "theme_color_custom": {
                self.ENGLISH: "Custom Color",
            },
            "theme_color_choose": {
                self.ENGLISH: "Choose Color",
            },
            # Add translation item
            "output_settings": {
                self.ENGLISH: "Output Settings",
            },
            "custom_output_dir": {
                self.ENGLISH: "Custom Output Directory",
            },
            "output_dir_placeholder": {
                self.ENGLISH: "Default: extracted_oggs folder under extraction directory",
            },
            "save_logs": {
                self.ENGLISH: "Save logs to file",
            },
            "log_save_option_toggled": {
                self.ENGLISH: "Log save option toggled",
            },
            # Version detection card related translations
            "version_check_settings": {
                self.ENGLISH: "Version Check Settings",
            },
            "auto_check_update": {
                self.ENGLISH: "Auto-check for updates on startup",
            },
            "check_update_now": {
                self.ENGLISH: "Check Now",
            },
            "checking_update": {
                self.ENGLISH: "Checking for updates...",
            },
            "latest_version": {
                self.ENGLISH: "Latest version: {}",
            },
            "current_version": {
                self.ENGLISH: "Current version: {}",
            },
            "update_available": {
                self.ENGLISH: "New Version Available!",
            },
            "already_latest": {
                self.ENGLISH: "You have the latest version",
            },
            "check_failed": {
                self.ENGLISH: "Update check failed: {}",
            },
            "release_notes": {
                self.ENGLISH: "Release Notes",
            },
            "go_to_update": {
                self.ENGLISH: "Get Update",
            },
            "close": {
                self.ENGLISH: "Close",
            },
            # Log management related translations
            "log_management": {
                self.ENGLISH: "Log Management",
            },
            "export_logs": {
                self.ENGLISH: "Export Logs",
            },
            "clear_logs": {
                self.ENGLISH: "Clear Logs",
            },
            "confirm_clear_logs": {
                self.ENGLISH: "Confirm Clear Logs",
            },
            "confirm_clear_logs_message": {
                self.ENGLISH: "Are you sure you want to clear all logs? This operation cannot be undone.",
            },
            "logs_cleared": {
                self.ENGLISH: "All logs have been cleared",
            },
            "clear_successful": {
                self.ENGLISH: "Clear Successful",
            },
            "clear_failed": {
                self.ENGLISH: "Clear Failed",
            },
            "error_clearing_logs": {
                self.ENGLISH: "Error clearing logs: {}",
            },
            "save_log_file": {
                self.ENGLISH: "Save Log File",
            },
            "logs_exported_to": {
                self.ENGLISH: "Logs exported to: {}",
            },
            "export_successful": {
                self.ENGLISH: "Export Successful",
            },
            "export_failed": {
                self.ENGLISH: "Export Failed",
            },
            "error_exporting_logs": {
                self.ENGLISH: "Error exporting logs: {}",
            },
            # FFmpeg status card related translations
            "ffmpeg_status_title": {
                self.ENGLISH: "FFmpeg Status",
            },
            "detect_ffmpeg": {
                self.ENGLISH: "Detect FFmpeg",
            },
            "browse_ffmpeg": {
                self.ENGLISH: "Browse FFmpeg",
            },
            "detecting": {
                self.ENGLISH: "Detecting",
            },
            "detecting_ffmpeg": {
                self.ENGLISH: "Detecting FFmpeg...",
            },
            "verifying": {
                self.ENGLISH: "Verifying",
            },
            "verifying_ffmpeg": {
                self.ENGLISH: "Verifying FFmpeg...",
            },
            "ffmpeg_detected": {
                self.ENGLISH: "FFmpeg detected",
            },
            "ffmpeg_not_detected": {
                self.ENGLISH: "FFmpeg not detected",
            },
            "ffmpeg_available": {
                self.ENGLISH: "FFmpeg Available",
            },
            "ffmpeg_available_message": {
                self.ENGLISH: "FFmpeg is installed. Duration classification feature can work properly.",
            },
            "ffmpeg_not_available": {
                self.ENGLISH: "FFmpeg Not Available",
            },
            "ffmpeg_not_available_message": {
                self.ENGLISH: "FFmpeg not detected. Duration classification may not work properly. Please click 'Browse FFmpeg' to set manually.",
            },
            "ffmpeg_available_info": {
                self.ENGLISH: "FFmpeg is available. Duration classification feature can work properly.",
            },
            "ffmpeg_available_info_path": {
                self.ENGLISH: "FFmpeg is available at: {}. Duration classification feature can work properly.",
            },
            "success": {
                self.ENGLISH: "Success",
            },
            "error": {
                self.ENGLISH: "Error",
            },
            "ffmpeg_set_success": {
                self.ENGLISH: "FFmpeg path set successfully",
            },
            "invalid_ffmpeg": {
                self.ENGLISH: "The selected file is not a valid FFmpeg executable",
            },
            "ffmpeg_error": {
                self.ENGLISH: "FFmpeg verification failed: {}",
            },
            "select_ffmpeg": {
                self.ENGLISH: "Select FFmpeg Executable",
            },
            # Add translation item
            "auto_open_output_dir": {
                self.ENGLISH: "Auto open output directory after extraction",
            },
            "auto_open_toggled": {
                self.ENGLISH: "Auto open directory option toggled",
            },
            # bloonkyyrr avatar component translation
            "visit_github": {
                self.ENGLISH: "Visit GitHub",
            },
            "confirm_visit_github": {
                self.ENGLISH: "Do you want to visit bloonkyyrr's GitHub page?",
            },
            # Debug mode related translations
            "debug_mode": {
                self.ENGLISH: "Debug Mode",
            },
            "debug_mode_description": {
                self.ENGLISH: "Generate error logs when application crashes",
            },
            "debug_mode_tip": {
                self.ENGLISH: "",
            },
            "debug_mode_enabled": {
                self.ENGLISH: "Debug Mode Enabled",
            },
            "debug_mode_disabled": {
                self.ENGLISH: "Debug Mode Disabled",
            },
            "debug_mode_enabled_tip": {
                self.ENGLISH: "The application will generate detailed error logs when crashes occur",
            },
            "debug_mode_disabled_tip": {
                self.ENGLISH: "No error logs will be generated when crashes occur",
            },
            "open_error_logs_folder": {
                self.ENGLISH: "Open Error Logs",
            },
            "open_folder_success": {
                self.ENGLISH: "Open Folder Success",
            },
            "error_logs_folder_opened": {
                self.ENGLISH: "Error logs folder has been opened",
            },
            "open_folder_failed": {
                self.ENGLISH: "Open Folder Failed",
            },
            "error_opening_folder": {
                self.ENGLISH: "Error opening folder: {}",
            },
            "click_for_more_info": {
                self.ENGLISH: "Click for more information",
            },
            "debug_mode_help": {
                self.ENGLISH: "Debug Mode Information",
            },
            "app_settings": {
                self.ENGLISH: "Application Settings",
            },
            # Global input path related
            "global_input_path_title": {
                self.ENGLISH: "Global Input Path",
            },
            "global_input_path_description": {
                self.ENGLISH: "Set a global unified input path that will be applied to all extraction operations",
            },
            "input_dir_placeholder": {
                self.ENGLISH: "Enter folder path",
            },
            "global_input_path_hint": {
                self.ENGLISH: "When set, this will override the default Roblox path",
            },
            "select_directory": {
                self.ENGLISH: "Select Directory",
            },
            "default_roblox_path_set": {
                self.ENGLISH: "Default Roblox path set",
            },
            "using_global_input_path": {
                self.ENGLISH: "Using global input path",
            },
            "restore_default_path_hint": {
                self.ENGLISH: "Press Enter to restore default Roblox path",
            },
            "default_path_restored": {
                self.ENGLISH: "Default Roblox path restored",
            },
            "press_enter_restore_path": {
                self.ENGLISH: "Press Enter to restore default Roblox Cache path",
            },
        }

    def _detect_system_language(self) -> Language:
        """Return the application language."""
        return self.ENGLISH

    def get(self, key: str, *args) -> str:
        """Gets the translation for the specified key and applies formatting parameters"""
        # Check cache
        cache_key = (key, self.current_language, args)
        if cache_key in self._cache:
            return self._cache[cache_key]

        # If the key does not exist, returns the key itself
        if key not in self.translations:
            return key

        translations = self.translations[key]
        if self.ENGLISH in translations:
            message = translations[self.ENGLISH]
        else:
            message = next(iter(translations.values()))

        # Apply formatting parameters
        if args:
            try:
                message = message.format(*args)
            except:
                pass

        # Update cache
        if len(self._cache) > 1000:  # Avoid unlimited cache growth
            self._cache.clear()
        self._cache[cache_key] = message
        return message


    def get_language_name(self) -> str:
        """Get the current language name."""
        return "English"

    def save_language_setting(self, language_code: str):
        """Save language settings to configuration file"""
        if self.config_manager:
            self.config_manager.set("language", language_code)


class ExtractedHistory:
    """Manage extraction history to avoid reprocessing files"""

    def __init__(self, history_file: str):
        """Initialize extraction history"""
        import_libs()  # Make sure you have imported the required libraries
        self.history_file = history_file
        self.file_hashes: Set[str] = set()
        self.modified = False  # Track whether modifications have been made to avoid unnecessary saving
        self._lock = threading.Lock()  # Add lock to ensure thread safety
        self.load_history()

    def load_history(self) -> None:
        """Load history from JSON file"""
        try:
            if os.path.exists(self.history_file):
                import json
                with open(self.history_file, 'r') as f:
                    data = json.load(f)
                    with self._lock:
                        if isinstance(data, list):
                            self.file_hashes = set(data)
                        elif isinstance(data, dict) and 'hashes' in data:
                            self.file_hashes = set(data['hashes'])
        except Exception as e:
            logger.error(f"Error loading history: {str(e)}")
            with self._lock:
                self.file_hashes = set()

    def save_history(self) -> None:
        """Save history to JSON file"""
        with self._lock:
            try:
                import json
                # Make sure the directory exists
                os.makedirs(os.path.dirname(self.history_file), exist_ok=True)

                # Save history
                with open(self.history_file, 'w') as f:
                    json.dump(list(self.file_hashes), f)
                self.modified = False
                logger.info(f"History saved: {len(self.file_hashes)} files recorded")
            except Exception as e:
                logger.error(f"Error saving history: {str(e)}")

    def add_hash(self, file_hash: str) -> None:
        """Add file hash to history"""
        with self._lock:
            if file_hash not in self.file_hashes:
                self.file_hashes.add(file_hash)
                self.modified = True

    def is_processed(self, file_hash: str) -> bool:
        """Check if the file has been processed"""
        with self._lock:
            return file_hash in self.file_hashes

    def clear_history(self) -> None:
        """Clear all extraction history"""
        with self._lock:
            try:
                # Clear history in memory
                self.file_hashes = set()
                self.modified = True

                # Make sure the directory exists
                os.makedirs(os.path.dirname(self.history_file), exist_ok=True)

                # Write to empty history file
                with open(self.history_file, 'w') as f:
                    json.dump([], f)

                logger.info("History cleared successfully")
            except Exception as e:
                logger.error(f"Error clearing history: {str(e)}")
                raise

    def get_history_size(self) -> int:
        """Get the number of files in history"""
        with self._lock:
            return len(self.file_hashes)


class ContentHashCache:
    """Cache file content hashes to detect duplicates"""

    def __init__(self):
        """Initialize hash cache"""
        self.hashes: Set[str] = set()
        self.lock = threading.Lock()

    def is_duplicate(self, content_hash: str) -> bool:
        """Check content hash for duplicates"""
        with self.lock:
            if content_hash in self.hashes:
                return True
            self.hashes.add(content_hash)
            return False

    def clear(self) -> None:
        """clear cache"""
        with self.lock:
            self.hashes.clear()


class ProcessingStats:
    """Track processing statistics"""

    def __init__(self):
        """Initialize statistics object"""
        self.stats = {}
        self.lock = threading.Lock()
        self.reset()
        self._last_update_time = 0
        self._update_interval = 0.1  # Limit update frequency in seconds

    def reset(self) -> None:
        """Reset all statistics"""
        with self.lock:
            self.stats = {
                'processed_files': 0,
                'duplicate_files': 0,
                'already_processed': 0,
                'error_files': 0,
                'last_update': time.time()
            }
            self._last_update_time = 0

    def increment(self, stat_key: str, amount: int = 1) -> None:
        """Increase specific stat count"""
        # Limit update frequency to reduce lock contention
        current_time = time.time()
        if current_time - self._last_update_time < self._update_interval:
            return  # If the time since the last update is too short, return directly.

        with self.lock:
            if stat_key in self.stats:
                self.stats[stat_key] += amount
                self.stats['last_update'] = current_time
            else:
                self.stats[stat_key] = amount
            self._last_update_time = current_time

    def get(self, stat_key: str) -> int:
        """Get a specific stat count"""
        with self.lock:
            return self.stats.get(stat_key, 0)

    def get_all(self) -> Dict[str, int]:
        """Get all statistics"""
        with self.lock:
            return self.stats.copy()


class RobloxAudioExtractor:
    """Main class for extracting audio from Roblox temporary files"""

    def __init__(self, base_dir: str, num_threads: int = None, keyword: str = "oggs",
                 download_history: Optional['ExtractedHistory'] = None,
                 classification_method: ClassificationMethod = ClassificationMethod.DURATION,
                 custom_output_dir: Optional[str] = None):
        """Initialize extractor"""
        import_libs()  # Make sure you have imported the required libraries

        self.base_dir = os.path.abspath(base_dir)
        self.num_threads = num_threads or min(32, multiprocessing.cpu_count() * 2)
        self.keyword = keyword
        self.download_history = download_history
        self.classification_method = classification_method

        # Output directory
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # Use custom output path
            self.output_dir = os.path.abspath(custom_output_dir)
        else:
            # Use default output path
            self.output_dir = os.path.join(self.base_dir, "extracted_oggs")
        
        # Create Audio total folder
        self.audio_dir = os.path.join(self.output_dir, "Audio")
        self.logs_dir = os.path.join(self.output_dir, "logs")

        # Create a total log and audio folder
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.audio_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)

        # Initialize processing object
        self.stats = ProcessingStats()
        self.hash_cache = ContentHashCache()
        self.file_lock = threading.Lock()
        self.filename_lock = threading.Lock()
        self.next_output_number = 1

        # File counter, using atomic operations instead of locks
        self.processed_count = 0
        self.cancelled = False

        # Sort files by audio duration (seconds)
        self.duration_categories = {
            "ultra_short_0-5s": (0, 5),  # 0-5 seconds (sound effects, beeps)
            "short_5-15s": (5, 15),  # 5-15 seconds (short sound effects, notification sounds)
            "medium_15-60s": (15, 60),  # 15-60 seconds (loop music, short background sound)
            "long_60-300s": (60, 300),  # 1-5 minutes (full music, long background sound)
            "ultra_long_300s+": (300, float('inf'))  # 5 minutes+ (long music, voice)
        }

        # Sort by file size (bytes)
        self.size_categories = {
            "ultra_small_0-50KB": (0, 50 * 1024),  # 0-50KB
            "small_50-200KB": (50 * 1024, 200 * 1024),  # 50KB-200KB
            "medium_200KB-1MB": (200 * 1024, 1024 * 1024),  # 200KB-1MB
            "large_1MB-5MB": (1024 * 1024, 5 * 1024 * 1024),  # 1MB-5MB
            "ultra_large_5MB+": (5 * 1024 * 1024, float('inf'))  # 5MB+
        }

        # Create a table of contents for each category
        self.category_dirs = {}

        # Choose the category to use based on the classification method
        if self.classification_method == ClassificationMethod.DURATION:
            categories = self.duration_categories
        else:
            categories = self.size_categories

        for category in categories:
            path = os.path.join(self.audio_dir, category)
            os.makedirs(path, exist_ok=True)
            self.category_dirs[category] = path

        self.next_output_number = self._find_next_output_number()

    def _find_next_output_number(self) -> int:
        """Resume the five-digit audio sequence after existing output files."""
        highest_number = 0
        for root, _, files in os.walk(self.audio_dir):
            for name in files:
                try:
                    prefix = name.split("-", 1)[0]
                    if prefix.isdigit() and "-" in name:
                        highest_number = max(highest_number, int(prefix))
                except (OSError, ValueError):
                    continue
        return highest_number + 1

    def _reserve_output_number(self) -> int:
        """Reserve a unique output sequence number for concurrent workers."""
        with self.filename_lock:
            number = self.next_output_number
            self.next_output_number += 1
            return number

    def find_files_to_process(self) -> List[str]:
        """Find files that need processing - use os.scandir to optimize performance"""
        files_to_process = []
        output_path_norm = os.path.normpath(self.output_dir)
        audio_path_norm = os.path.normpath(self.audio_dir)
        mesh_output_path_norm = os.path.normpath(os.path.join(self.base_dir, "extracted_meshes"))
        asset_output_path_norm = os.path.normpath(os.path.join(self.base_dir, "extracted_assets"))

        def scan_directory(dir_path):
            """Scan directories recursively"""
            try:
                with os.scandir(dir_path) as entries:
                    for entry in entries:
                        # If the current entry is a directory
                        if entry.is_dir():
                            # If the directory is not the output directory and the Audio directory
                            entry_path_norm = os.path.normpath(entry.path)
                            if (output_path_norm not in entry_path_norm and 
                                audio_path_norm not in entry_path_norm and
                                mesh_output_path_norm not in entry_path_norm and
                                asset_output_path_norm not in entry_path_norm):
                                scan_directory(entry.path)
                        elif entry.is_file():
                            # If the file name does not contain keywords and does not end with .ogg
                            name = entry.name
                            if self.keyword not in name and not name.endswith('.ogg'):
                                # Use stat to get file size instead of opening file
                                try:
                                    stat_info = entry.stat()
                                    if stat_info.st_size >= 10:  # If the file size is at least 10 bytes
                                        files_to_process.append(entry.path)
                                except OSError:
                                    # Ignore inaccessible files
                                    pass
            except (PermissionError, OSError):
                # Ignore inaccessible directories
                pass

        # Start scanning
        scan_directory(self.base_dir)
        return files_to_process

    def process_files(self) -> Dict[str, Any]:
        """Process files in a directory"""
        # Scan files and record start time
        start_time = time.time()
        print(f"\n• {lang.get('scanning_files')}")

        # Find files to process
        files_to_process = self.find_files_to_process()

        scan_duration = time.time() - start_time
        print(f"✓ {lang.get('found_files', len(files_to_process), scan_duration)}")

        if not files_to_process:
            print(f"! {lang.get('no_files_found')}")
            return {
                "processed": 0,
                "duplicates": 0,
                "already_processed": 0,
                "errors": 0,
                "output_dir": self.output_dir,
                "duration": 0,
                "files_per_second": 0
            }

        # Reset statistics
        self.stats.reset()
        self.hash_cache.clear()
        self.processed_count = 0
        self.cancelled = False

        # Process files
        processing_start = time.time()
        print(f"\n• {lang.get('processing_with_threads', self.num_threads)}")

        # Create a work queue and a result queue
        work_queue = queue.Queue()

        # Populate work queue
        for file_path in files_to_process:
            work_queue.put(file_path)

        # Create worker thread
        def worker():
            while not self.cancelled:
                try:
                    # Get items from queue and exit if queue is empty for 5 seconds
                    file_path = work_queue.get(timeout=5)
                    try:
                        self.process_file(file_path)
                    finally:
                        work_queue.task_done()
                        # update progress
                        self.processed_count += 1
                except queue.Empty:
                    break
                except Exception:
                    # Ensure that failure of any one task does not interrupt the entire process
                    pass

        # Start worker thread
        threads = []
        for _ in range(self.num_threads):
            thread = threading.Thread(target=worker)
            thread.daemon = True
            thread.start()
            threads.append(thread)

        # Wait for all work to be completed
        try:
            # Main thread waits for work to complete
            work_queue.join()
        except KeyboardInterrupt:
            # Allow user to interrupt processing
            self.cancelled = True
            print("The \n operation was canceled by the user.")

        # If fetch history is available, save it
        if self.download_history:
            self.download_history.save_history()

        # Calculation result statistics
        total_time = time.time() - processing_start
        stats = self.stats.get_all()
        files_per_second = stats['processed_files'] / total_time if total_time > 0 else 0

        return {
            "processed": stats['processed_files'],
            "duplicates": stats['duplicate_files'],
            "already_processed": stats['already_processed'],
            "errors": stats['error_files'],
            "output_dir": self.output_dir,
            "duration": total_time,
            "files_per_second": files_per_second
        }

    def process_file(self, file_path: str) -> bool:
        """Process individual files and extract audio"""
        if self.cancelled:
            return False

        try:
            # Calculate file hash
            file_hash = self._get_file_hash(file_path)

            # If the file has already been processed, skip
            if self.download_history and self.download_history.is_processed(file_hash):
                self.stats.increment('already_processed')
                return False

            # Try to read the file contents
            file_content = self._extract_ogg_content(file_path)
            if not file_content:
                return False

            # Make sure it is a legal OGG file header
            if not self._is_valid_ogg(file_content):
                return False

            # Compute content hashes to detect duplicates
            content_hash = hashlib.md5(file_content).hexdigest()
            if self.hash_cache.is_duplicate(content_hash):
                self.stats.increment('duplicate_files')
                return False

            # save file
            output_path = self._save_ogg_file(file_path, file_content)
            if output_path:
                # Save file successfully, increment processing count
                self.stats.increment('processed_files')

                # If available, add the hash to the fetch history
                if self.download_history:
                    self.download_history.add_hash(file_hash)

                return True

            return False

        except Exception as e:
            # Increase error count
            self.stats.increment('error_files')
            # Write errors to log
            self._log_error(file_path, str(e))
            return False

    def _extract_ogg_content(self, file_path: str) -> Optional[bytes]:
        """Extract OGG content from file
        
        Extraction process:
        1. Locate the original file: read the file from the Roblox cache directory
        2. File identification: check whether it contains the OggS header identifier by reading the first 2048 bytes
        3. Extract audio data: Find the position of the OggS header in the file, and intercept all remaining data starting from this position
        4. Save file: Save the extracted data as a new file with .ogg extension
        """
        try:
            # Open file using binary mode
            with open(file_path, 'rb') as f:
                # Read the first 2048 bytes to check the OGG header
                header_chunk = f.read(2048)
                
                # Find OggS header identifier
                ogg_start = header_chunk.find(b'OggS')
                
                if ogg_start >= 0:
                    # If the OggS header is found within the first 2048 bytes, reset the file pointer to the header position
                    f.seek(ogg_start)
                    # Start intercepting all remaining data from this position
                    return f.read()
                
                # If the OggS header is not found in the first 2048 bytes, check the entire file
                f.seek(0)
                content = f.read()
                
                # Find OggS tags
                ogg_start = content.find(b'OggS')
                if ogg_start >= 0:
                    # Intercept all remaining data starting from the OggS head position
                    return content[ogg_start:]
                
                # Try decompressing as gzip
                try:
                    if gzip is None:
                        import_libs()
                    # Try to unzip
                    decompressed = gzip.decompress(content)
                    ogg_start = decompressed.find(b'OggS')
                    if ogg_start >= 0:
                        return decompressed[ogg_start:]
                except Exception:
                    pass

            return None
        except Exception:
            return None

    def _is_valid_ogg(self, content: bytes) -> bool:
        """Check if the content is a valid OGG file"""
        # Check OGG file header
        return content[:4] == b'OggS'

    def _get_audio_duration(self, file_path: str) -> float:
        """Get the duration of the audio file (seconds)"""
        try:
            if subprocess is None:
                import_libs()

            subprocess_flags = subprocess.CREATE_NO_WINDOW

            # Use ffprobe to get audio duration
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "csv=p=0", file_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess_flags,
                text=True
            )

            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())

            return 0.0  # The default duration is 0, which will be classified into the shortest category.
        except Exception:
            return 0.0  # If acquisition fails, the default is 0 seconds

    def _get_duration_category(self, file_path: str, duration: Optional[float] = None) -> str:
        """Determine categories based on audio duration"""
        if duration is None:
            duration = self._get_audio_duration(file_path)

        for category, (min_duration, max_duration) in self.duration_categories.items():
            if min_duration <= duration < max_duration:
                return category

        # Default category: If there is no match, assign to the first category
        return next(iter(self.duration_categories.keys()))

    def _get_size_category(self, file_size: int) -> str:
        """Determine categories based on file size"""
        for category, (min_size, max_size) in self.size_categories.items():
            if min_size <= file_size < max_size:
                return category

        # Default category: If there is no match, assign to the first category
        return next(iter(self.size_categories.keys()))

    def _save_ogg_file(self, source_path: str, content: bytes) -> Optional[str]:
        """Save extracted OGG files - using more efficient file writing"""
        try:
            # Reserve a stable numeric name before writing the temporary audio file.
            sequence_number = self._reserve_output_number()
            temp_name = f"temp_{sequence_number:05d}.ogg"
            temp_path = os.path.join(self.output_dir, temp_name)

            # Save temporary files
            with open(temp_path, 'wb', buffering=1024 * 8) as f:
                f.write(content)

            # Read duration once for both classification and the output filename.
            duration = self._get_audio_duration(temp_path)

            # Determine classification category
            if self.classification_method == ClassificationMethod.DURATION:
                # Sorted by duration
                category = self._get_duration_category(temp_path, duration)
            else:
                # Sort by size
                file_size = len(content)
                category = self._get_size_category(file_size)

            output_dir = self.category_dirs[category]

            # Use a readable sequence and duration instead of a randomized name.
            total_seconds = max(0, int(round(duration)))
            minutes, seconds = divmod(total_seconds, 60)
            asset_suffix = _asset_id_suffix(_asset_id_for_cache_file(source_path))
            output_name = f"{sequence_number:05d}-{minutes:02d}M-{seconds:02d}S{asset_suffix}.ogg"
            output_path = os.path.join(output_dir, output_name)

            # Move the file to the correct category directory
            if shutil is None:
                import_libs()
            shutil.move(temp_path, output_path)

            return output_path

        except Exception as e:
            # If processing fails, delete temporary files
            if 'temp_path' in locals() and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
            self._log_error(source_path, f"Failed to save file: {str(e)}")
            return None

    def _get_file_hash(self, file_path: str) -> str:
        """Calculate the hash of a file"""
        # Use the file path and modification time as a simple hash to avoid reading the file contents
        try:
            file_stat = os.stat(file_path)
            return hashlib.md5(f"{file_path}_{file_stat.st_size}_{file_stat.st_mtime}".encode()).hexdigest()
        except Exception:
            # If file information cannot be obtained, use the file path
            return hashlib.md5(file_path.encode()).hexdigest()

    def _log_error(self, file_path: str, error_message: str) -> None:
        """Record processing error - using buffered writing"""
        try:
            log_file = os.path.join(self.logs_dir, "extraction_errors.log")
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.file_lock:
                with open(log_file, 'a', encoding='utf-8', buffering=8192) as f:
                    f.write(f"[{timestamp}] {file_path}: {error_message}\n")
        except Exception:
            pass  # If logging fails, it doesn't have much impact

    def create_readme(self) -> None:
        """Create a README file explaining audio categories"""
        # The method has been removed and a README file is no longer created
        pass


def open_directory(path: str) -> bool:
    """Open a directory in Windows File Explorer."""
    try:
        os.startfile(path)
        return True
    except Exception:
        return False


def is_ffmpeg_available() -> bool:
    """Check if FFmpeg is available"""
    try:
        if subprocess is None:
            import_libs()

        subprocess_flags = subprocess.CREATE_NO_WINDOW

        result = subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess_flags
        )
        return result.returncode == 0
    except Exception:
        return False


class LogHandler:
    """Log processing class, used to log messages to PyQt's TextEdit control"""

    def __init__(self, text_edit):
        self.text_edit = text_edit
        # Register to the central logging system
        CentralLogHandler.getInstance().register_text_edit(text_edit)

    def info(self, message: str):
        """Log information message"""
        CentralLogHandler.getInstance().add_log(message)

    def success(self, message: str):
        """Log success message"""
        CentralLogHandler.getInstance().add_log(message, "✓ ")

    def warning(self, message: str):
        """Log warning messages"""
        CentralLogHandler.getInstance().add_log(message, "⚠ ")

    def error(self, message: str):
        """Log error message"""
        CentralLogHandler.getInstance().add_log(message, "✗ ")


# ====== PyQt5 implementation part ======

class ExtractionWorker(QThread):
    """Audio extraction worker thread"""
    progressUpdated = pyqtSignal(int, int, float, float)  # Progress update signal (current progress, total, elapsed time, speed)
    finished = pyqtSignal(dict)  # completion signal(result dictionary)
    logMessage = pyqtSignal(str, str)  # log message signal(message, type)

    def __init__(self, base_dir, num_threads, download_history, classification_method, custom_output_dir=None):
        super().__init__()
        self.base_dir = base_dir
        self.num_threads = num_threads
        self.download_history = download_history
        self.classification_method = classification_method
        self.custom_output_dir = custom_output_dir
        self.is_cancelled = False
        self.total_files = 0
        self.processed_count = 0

    def run(self):
        """Running thread: extract audio files"""
        try:
            # update status
            self.logMessage.emit(lang.get('scanning_files'), 'info')

            # Create extractor
            start_time = time.time()
            extractor = RobloxAudioExtractor(
                self.base_dir,
                self.num_threads,
                "oggs",
                self.download_history,
                self.classification_method,
                self.custom_output_dir  # Pass in a custom output path
            )

            # Set cancel check function
            extractor.cancelled = lambda: self.is_cancelled

            # Find files to process
            files_to_process = extractor.find_files_to_process()
            scan_duration = time.time() - start_time
            self.total_files = len(files_to_process)

            self.logMessage.emit(lang.get('found_files', self.total_files, scan_duration), 'info')

            if not files_to_process:
                self.logMessage.emit(lang.get('no_files_found'), 'warning')
                self.finished.emit({
                    "success": True,
                    "processed": 0,
                    "duplicates": 0,
                    "already_processed": 0,
                    "errors": 0,
                    "output_dir": extractor.output_dir,
                    "duration": 0,
                    "files_per_second": 0
                })
                return

            # Create a function that updates progress
            original_process_file = extractor.process_file

            def process_file_with_progress(file_path):
                result = original_process_file(file_path)
                self.processed_count += 1
                elapsed = time.time() - start_time
                speed = self.processed_count / elapsed if elapsed > 0 else 0
                progress = min(100, int((self.processed_count / self.total_files) * 100))
                self.progressUpdated.emit(self.processed_count, self.total_files, elapsed, speed)
                return result

            # replace original method
            extractor.process_file = process_file_with_progress

            # Process files
            self.logMessage.emit(lang.get('processing_with_threads', self.num_threads), 'info')

            # Process
            extraction_result = extractor.process_files()

            # Ensure history is saved - Fix: Force saving of history
            if self.download_history:
                try:
                    self.download_history.save_history()
                    self.logMessage.emit(f"History saved: {self.download_history.get_history_size()} files", 'info')
                except Exception as e:
                    self.logMessage.emit(f"Failed to save history: {str(e)}", 'error')

            # Set result
            extraction_result["success"] = True
            self.finished.emit(extraction_result)

        except Exception as e:
            self.logMessage.emit(lang.get('error_occurred', str(e)), 'error')
            traceback.print_exc()
            self.finished.emit({"success": False, "error": str(e)})

    def cancel(self):
        """Cancel operation"""
        self.is_cancelled = True


class MeshExtractionWorker(QThread):
    """Convert Roblox FileMesh cache entries to readable OBJ files."""
    progressUpdated = pyqtSignal(int, int)
    finished = pyqtSignal(dict)
    logMessage = pyqtSignal(str, str)

    def __init__(self, directory, custom_output_dir=None):
        super().__init__()
        self.directory = os.path.abspath(directory)
        self.custom_output_dir = custom_output_dir
        self.is_cancelled = False

    @staticmethod
    def _mesh_payload_offset(file_path):
        """Return the raw mesh header offset, including when wrapped in RBXH."""
        payload_offset, _ = _cache_payload_info(file_path)
        try:
            with open(file_path, "rb") as mesh_file:
                mesh_file.seek(payload_offset)
                sample = mesh_file.read(64)
            magic_offset = sample.find(b"version ")
            if magic_offset < 0:
                return None
            header = sample[magic_offset:magic_offset + 12]
            if len(header) < 12:
                return None
            version = header[8:12]
            if version[:1].isdigit() and version[1:2] == b"." and version[2:].isdigit():
                return payload_offset + magic_offset
            return None
        except OSError:
            return None

    @staticmethod
    def _is_inside(path, parent):
        try:
            path = os.path.normcase(os.path.abspath(path))
            parent = os.path.normcase(os.path.abspath(parent))
            return os.path.commonpath((path, parent)) == parent
        except (ValueError, OSError):
            return False

    def _get_output_dir(self):
        if self.custom_output_dir and os.path.isdir(self.custom_output_dir):
            return os.path.join(os.path.abspath(self.custom_output_dir), "Meshes")
        return os.path.join(self.directory, "extracted_meshes")

    def _next_sequence_number(self, output_dir):
        highest_number = 0
        try:
            for name in os.listdir(output_dir):
                stem, extension = os.path.splitext(name)
                if extension.lower() not in (".obj", ".mesh"):
                    continue
                match = re.match(r"(\d+)", stem)
                if match:
                    highest_number = max(highest_number, int(match.group(1)))
        except OSError:
            pass
        return highest_number + 1

    def run(self):
        try:
            if not os.path.isdir(self.directory):
                raise FileNotFoundError(f"Input directory does not exist: {self.directory}")

            output_dir = self._get_output_dir()
            os.makedirs(output_dir, exist_ok=True)
            output_dir = os.path.abspath(output_dir)
            output_exclusion = os.path.dirname(output_dir)
            if os.path.normcase(output_exclusion) == os.path.normcase(self.directory):
                output_exclusion = output_dir
            self.logMessage.emit(lang.get("mesh_scanning"), "info")

            mesh_files = []
            for root, dirs, files in os.walk(self.directory):
                if self.is_cancelled:
                    break
                dirs[:] = sorted(
                    directory for directory in dirs
                    if directory.lower() not in {"extracted_oggs", "extracted_meshes", "extracted_assets"}
                    and not self._is_inside(os.path.join(root, directory), output_exclusion)
                )
                for name in sorted(files):
                    if self.is_cancelled:
                        break
                    source_path = os.path.join(root, name)
                    if self._is_inside(source_path, output_exclusion):
                        continue
                    mesh_offset = self._mesh_payload_offset(source_path)
                    if mesh_offset is not None:
                        _, source_url = _cache_payload_info(source_path)
                        asset_id = _extract_asset_id_from_url(source_url)
                        if not asset_id:
                            source_stem, _ = os.path.splitext(name)
                            asset_id = _extract_asset_id_from_name(source_stem)
                        mesh_files.append((source_path, mesh_offset, asset_id))

            self.logMessage.emit(lang.get("mesh_found", len(mesh_files)), "info")
            if not mesh_files:
                self.finished.emit({
                    "success": True,
                    "found": 0,
                    "processed": 0,
                    "errors": 0,
                    "output_dir": output_dir,
                    "cancelled": self.is_cancelled,
                })
                return

            sequence_number = self._next_sequence_number(output_dir)
            processed = 0
            errors = 0
            converted = 0
            fallback = 0
            for index, (source_path, payload_offset, asset_id) in enumerate(mesh_files, start=1):
                if self.is_cancelled:
                    break

                sequence = sequence_number
                sequence_number += 1
                asset_suffix = _asset_id_suffix(asset_id)
                obj_path = os.path.join(output_dir, f"{sequence:05d}{asset_suffix}.obj")
                raw_path = os.path.join(output_dir, f"{sequence:05d}{asset_suffix}.mesh")
                try:
                    with open(source_path, "rb") as mesh_file:
                        mesh_file.seek(payload_offset)
                        mesh_bytes = mesh_file.read()
                    try:
                        mesh = _read_roblox_mesh(mesh_bytes)
                    except Exception as mesh_error:
                        with open(raw_path, "wb") as output_file:
                            output_file.write(mesh_bytes)
                        processed += 1
                        fallback += 1
                        self.logMessage.emit(
                            lang.get("mesh_parse_warning", os.path.basename(source_path), str(mesh_error)),
                            "warning",
                        )
                    else:
                        _export_mesh_obj(mesh, obj_path, f"{sequence:05d}{asset_suffix}")
                        processed += 1
                        converted += 1
                except OSError as error:
                    errors += 1
                    self.logMessage.emit(f"{source_path}: {error}", "error")

                self.progressUpdated.emit(index, len(mesh_files))

            self.finished.emit({
                "success": True,
                "found": len(mesh_files),
                "processed": processed,
                "converted": converted,
                "fallback": fallback,
                "errors": errors,
                "output_dir": output_dir,
                "cancelled": self.is_cancelled,
            })
        except Exception as error:
            self.finished.emit({"success": False, "error": str(error)})

    def cancel(self):
        self.is_cancelled = True


class CacheAssetExtractionWorker(QThread):
    """Extract common and unrecognized Roblox cache payloads without RBXH wrappers."""
    progressUpdated = pyqtSignal(int, int)
    finished = pyqtSignal(dict)
    logMessage = pyqtSignal(str, str)

    EXCLUDED_DIRECTORY_NAMES = {
        "extracted_oggs", "extracted_meshes", "extracted_assets", "cacheassets"
    }
    EXCLUDED_FILE_SUFFIXES = (".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3")

    def __init__(self, directory, custom_output_dir=None, categories=None,
                 language_manager=None, convert_ktx2_to_png=True):
        super().__init__()
        self.directory = os.path.abspath(directory)
        self.custom_output_dir = custom_output_dir
        self.categories = set(categories) if categories else None
        self.language_manager = language_manager
        self.convert_ktx2_to_png = convert_ktx2_to_png
        self.is_cancelled = False

    def _text(self, key, *args):
        if self.language_manager:
            return self.language_manager.get(key, *args)
        return key.format(*args) if args else key

    def _get_output_dir(self):
        if self.custom_output_dir and os.path.isdir(self.custom_output_dir):
            return os.path.join(os.path.abspath(self.custom_output_dir), "CacheAssets")
        return os.path.join(self.directory, "extracted_assets")

    @staticmethod
    def _next_sequence_number(output_dir):
        highest_number = 0
        for root, _, files in os.walk(output_dir):
            for name in files:
                match = re.match(r"(\d+)", name)
                if match:
                    highest_number = max(highest_number, int(match.group(1)))
        return highest_number + 1

    @staticmethod
    def _audio_duration(file_path):
        try:
            import subprocess as process
            result = process.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "csv=p=0", file_path],
                stdout=process.PIPE,
                stderr=process.PIPE,
                creationflags=getattr(process, "CREATE_NO_WINDOW", 0),
                text=True,
                timeout=15,
            )
            if result.returncode == 0 and result.stdout.strip():
                return max(0.0, float(result.stdout.strip()))
        except Exception:
            pass
        return 0.0

    @staticmethod
    def _repair_model_file(path):
        """Make an exported .rbxm/.rbxl openable in Roblox Studio.

        Roblox caches CSG results as ``PartOperationAsset`` wrappers, which
        Studio reports as corrupted files. Those wrappers are replaced with the
        model they contain, and payloads that hold no model at all become a
        single placeholder instance instead of a broken file.
        """
        from src.core import rbxm_mesh

        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError:
            return "failed"
        if not data.startswith(rbxm_mesh.MAGIC):
            return "skipped"

        temporary_path = path + ".repair.tmp"
        try:
            try:
                repaired = rbxm_mesh.repair_rbxm_bytes(data)
            except Exception:
                repaired = None
            if repaired is not None:
                with open(temporary_path, "wb") as handle:
                    handle.write(repaired)
                outcome = "rewritten"
            else:
                rbxm_mesh.write_placeholder_model(temporary_path, stem)
                outcome = "placeholder"
            os.replace(temporary_path, path)
            return outcome
        except Exception:
            try:
                if os.path.exists(temporary_path):
                    os.remove(temporary_path)
            except OSError:
                pass
            try:
                rbxm_mesh.write_placeholder_model(path, stem)
                return "placeholder"
            except Exception:
                return "failed"

    def _scan_assets(self, output_dir):
        output_dir = os.path.abspath(output_dir)
        output_exclusion = os.path.dirname(output_dir)
        if os.path.normcase(output_exclusion) == os.path.normcase(self.directory):
            output_exclusion = output_dir

        assets = []
        for root, dirs, files in os.walk(self.directory):
            if self.is_cancelled:
                break
            dirs[:] = sorted(
                folder for folder in dirs
                if folder.lower() not in self.EXCLUDED_DIRECTORY_NAMES
                and not MeshExtractionWorker._is_inside(os.path.join(root, folder), output_exclusion)
            )
            for name in sorted(files):
                if self.is_cancelled:
                    break
                if name.lower().endswith(self.EXCLUDED_FILE_SUFFIXES) or name.lower() in {
                    "rbx-storage.id", "shadercache.bin", "shadercachevk.bin"
                }:
                    continue
                source_path = os.path.join(root, name)
                if MeshExtractionWorker._is_inside(source_path, output_exclusion):
                    continue
                payload_offset, source_url = _cache_payload_info(source_path)
                try:
                    with open(source_path, "rb") as source_file:
                        source_file.seek(payload_offset)
                        sample = source_file.read(8192)
                        if sample.startswith(b"<roblox!") or b"<roblox" in sample[:8192]:
                            sample += source_file.read(max(0, 1_000_000 - len(sample)))
                except OSError:
                    continue
                if not sample:
                    continue
                category, extension = _classify_cache_asset(sample, source_url)
                if self.categories is None or category in self.categories:
                    assets.append((source_path, payload_offset, source_url, category, extension))
        return assets

    def run(self):
        try:
            if not os.path.isdir(self.directory):
                raise FileNotFoundError(f"Input directory does not exist: {self.directory}")

            output_dir = self._get_output_dir()
            os.makedirs(output_dir, exist_ok=True)
            import shutil as file_shutil
            self.logMessage.emit(self._text("asset_scanning"), "info")
            assets = self._scan_assets(output_dir)
            self.logMessage.emit(self._text("asset_found", len(assets)), "info")
            if not assets:
                self.finished.emit({
                    "success": True,
                    "found": 0,
                    "processed": 0,
                    "errors": 0,
                    "output_dir": output_dir,
                    "cancelled": self.is_cancelled,
                })
                return

            sequence_number = self._next_sequence_number(output_dir)
            processed = 0
            errors = 0
            converted = 0
            conversion_failures = 0
            converted_meshes = 0
            conversion_warning_reasons = set()
            repaired_models = 0
            placeholder_models = 0
            for index, (source_path, payload_offset, source_url, category, extension) in enumerate(assets, start=1):
                if self.is_cancelled:
                    break

                category_dir = os.path.join(output_dir, category)
                os.makedirs(category_dir, exist_ok=True)
                temporary_path = os.path.join(category_dir, f".extract-{sequence_number:05d}.tmp.{extension}")
                try:
                    with open(source_path, "rb") as source_file, open(temporary_path, "wb") as output_file:
                        source_file.seek(payload_offset)
                        file_shutil.copyfileobj(source_file, output_file, length=1024 * 1024)

                    asset_id = _extract_asset_id_from_url(source_url)
                    if not asset_id:
                        asset_id = _extract_asset_id_from_name(os.path.splitext(os.path.basename(source_path))[0])
                    asset_suffix = _asset_id_suffix(asset_id)

                    if category == "Meshes" and extension == "mesh":
                        temporary_obj_path = os.path.join(category_dir, f".convert-{sequence_number:05d}.tmp.obj")
                        try:
                            with open(temporary_path, "rb") as mesh_file:
                                mesh = _read_roblox_mesh(mesh_file.read())
                            _export_mesh_obj(mesh, temporary_obj_path, f"{sequence_number:05d}{asset_suffix}")
                            os.remove(temporary_path)
                            temporary_path = temporary_obj_path
                            extension = "obj"
                            converted_meshes += 1
                        except Exception as mesh_error:
                            try:
                                if os.path.exists(temporary_obj_path):
                                    os.remove(temporary_obj_path)
                            except OSError:
                                pass
                            self.logMessage.emit(
                                self._text("mesh_parse_warning", os.path.basename(source_path), str(mesh_error)),
                                "warning",
                            )

                    if category == "Audio":
                        duration = int(round(self._audio_duration(temporary_path)))
                        minutes, seconds = divmod(duration, 60)
                        output_name = f"{sequence_number:05d}-{minutes:02d}M-{seconds:02d}S{asset_suffix}.{extension}"
                    else:
                        output_name = f"{sequence_number:05d}{asset_suffix}.{extension}"
                    output_path = os.path.join(category_dir, output_name)
                    while os.path.exists(output_path):
                        sequence_number += 1
                        if category == "Audio":
                            output_name = f"{sequence_number:05d}-{minutes:02d}M-{seconds:02d}S{asset_suffix}.{extension}"
                        else:
                            output_name = f"{sequence_number:05d}{asset_suffix}.{extension}"
                        output_path = os.path.join(category_dir, output_name)
                    os.replace(temporary_path, output_path)
                    if extension in ("rbxm", "rbxl"):
                        model_outcome = self._repair_model_file(output_path)
                        if model_outcome == "rewritten":
                            repaired_models += 1
                        elif model_outcome == "placeholder":
                            placeholder_models += 1
                    processed += 1
                    manifest_rows = [(sequence_number, category, output_path)]

                    if self.convert_ktx2_to_png and category == "Textures" and extension == "ktx2":
                        png_sequence_number = sequence_number
                        png_path = os.path.join(category_dir, f"{png_sequence_number:05d}{asset_suffix}.png")
                        while os.path.exists(png_path):
                            png_sequence_number += 1
                            png_path = os.path.join(category_dir, f"{png_sequence_number:05d}{asset_suffix}.png")

                        temporary_png_path = os.path.join(
                            category_dir, f".convert-{png_sequence_number:05d}.tmp.png"
                        )
                        converted_ok, conversion_error = _convert_ktx2_to_png(
                            output_path, temporary_png_path
                        )
                        if not converted_ok:
                            try:
                                if os.path.exists(temporary_png_path):
                                    os.remove(temporary_png_path)
                            except OSError:
                                pass
                            cli_converted, cli_error = _convert_ktx2_with_cli(
                                output_path, temporary_png_path
                            )
                            if cli_converted:
                                converted_ok = True
                            elif cli_error != "no KTX CLI is available for this texture format":
                                conversion_error = cli_error
                        if converted_ok:
                            try:
                                os.replace(temporary_png_path, png_path)
                            except OSError as conversion_move_error:
                                converted_ok = False
                                conversion_error = str(conversion_move_error)
                        if converted_ok:
                            converted += 1
                            manifest_rows.append((png_sequence_number, category, png_path))
                            self.logMessage.emit(
                                self._text("ktx2_conversion_success", os.path.basename(png_path)),
                                "success",
                            )
                        else:
                            conversion_failures += 1
                            try:
                                if os.path.exists(temporary_png_path):
                                    os.remove(temporary_png_path)
                            except OSError:
                                pass
                            if conversion_error not in conversion_warning_reasons:
                                conversion_warning_reasons.add(conversion_error)
                                self.logMessage.emit(
                                    self._text(
                                        "ktx2_conversion_warning",
                                        os.path.basename(output_path),
                                        conversion_error,
                                    ),
                                    "warning",
                                )

                    try:
                        manifest_path = os.path.join(output_dir, "manifest.csv")
                        write_manifest_header = not os.path.exists(manifest_path) or os.path.getsize(manifest_path) == 0
                        with open(manifest_path, "a", newline="", encoding="utf-8") as manifest_file:
                            writer = csv.writer(manifest_file)
                            if write_manifest_header:
                                writer.writerow(("sequence", "category", "exported_file", "source_cache_file", "source_url"))
                            for row_sequence, row_category, row_path in manifest_rows:
                                writer.writerow((
                                    row_sequence,
                                    row_category,
                                    os.path.relpath(row_path, output_dir),
                                    os.path.relpath(source_path, self.directory),
                                    source_url,
                                ))
                    except OSError as manifest_error:
                        self.logMessage.emit(f"Could not update asset manifest: {manifest_error}", "warning")
                except OSError as error:
                    errors += 1
                    self.logMessage.emit(f"{source_path}: {error}", "error")
                    try:
                        if os.path.exists(temporary_path):
                            os.remove(temporary_path)
                    except OSError:
                        pass
                finally:
                    sequence_number += 1
                    self.progressUpdated.emit(index, len(assets))

            if repaired_models or placeholder_models:
                self.logMessage.emit(
                    f"Rebuilt {repaired_models} model file(s) for Roblox Studio; "
                    f"{placeholder_models} unreadable payload(s) were exported as a placeholder instance.",
                    "info",
                )

            self.finished.emit({
                "success": True,
                "found": len(assets),
                "processed": processed,
                "converted": converted,
                "converted_meshes": converted_meshes,
                "conversion_failures": conversion_failures,
                "errors": errors,
                "output_dir": output_dir,
                "cancelled": self.is_cancelled,
            })
        except Exception as error:
            self.finished.emit({"success": False, "error": str(error)})

    def cancel(self):
        self.is_cancelled = True


class CacheClearWorker(QThread):
    """Cache cleaning worker thread"""
    finished = pyqtSignal(bool, int, int, str)  # Completion signal (success?, number of cleans, total, error message)
    progressUpdated = pyqtSignal(int, int)  # progress update signal(current, total)

    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.is_cancelled = False

    def run(self):
        """Running thread: clear cache"""
        try:
            # counter
            total_files = 0
            cleared_files = 0
            processed_files = 0

            # Folders to exclude
            exclude_dirs = {'extracted_oggs', 'extracted_meshes', 'extracted_assets', 'cacheassets'}
            files_to_process = []

            # Scan all files first
            for root, dirs, files in os.walk(self.directory):
                # Skip excluded directories
                if any(excluded in root.lower() for excluded in exclude_dirs):
                    continue

                for file in files:
                    file_path = os.path.join(root, file)
                    total_files += 1
                    files_to_process.append(file_path)

            # Process files
            for file_path in files_to_process:
                if self.is_cancelled:
                    break

                try:
                    # Read the first 8KB of the file
                    with open(file_path, 'rb') as f:
                        content = f.read(8192)

                    # Check OGG file header or other identifiers
                    if (b'OggS' in content or  # OGG logo
                            b'.ogg' in content.lower() or  # .ogg extension
                            b'audio' in content.lower() or  # audio keywords
                            b'sound' in content.lower()):  # sound keyword

                        # Delete files
                        os.remove(file_path)
                        cleared_files += 1

                except (IOError, OSError, PermissionError):
                    pass

                # update progress
                processed_files += 1
                self.progressUpdated.emit(processed_files, total_files)

            # Return results
            self.finished.emit(True, cleared_files, total_files, "")

        except Exception as e:
            self.finished.emit(False, 0, 0, str(e))
    def cancel(self):
        """Cancel operation"""
        self.is_cancelled = True


# Responsive functional featured components
class ResponsiveFeatureItem(QWidget):
    """Responsive functional featured project components"""

    def __init__(self, icon, text, parent=None):
        super().__init__(parent)
        self.icon = icon
        self.text = text
        self.setupUI()

    def setupUI(self):
        """Setup UI"""
        # Set size policy
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumSize(140, 80)
        self.setMaximumSize(220, 80)

        # Create layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # icon
        self.icon_widget = IconWidget(self.icon)
        self.icon_widget.setFixedSize(24, 24)

        # text
        self.text_label = CaptionLabel(self.text)
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setWordWrap(True)

        # Add to layout
        layout.addWidget(self.icon_widget, 0, Qt.AlignCenter)
        layout.addWidget(self.text_label)


class MainWindow(FluentWindow):
    """Main Window - Use FluentWindow instead of custom title bar to enhance responsive layout"""

    def __init__(self):
        super().__init__()

        # Initialize configuration manager
        self.config_manager = ConfigManager()

        # Initialize language manager
        global lang
        lang = LanguageManager(self.config_manager)

        # Initialize the central log processor
        CentralLogHandler.getInstance().init_with_config(self.config_manager)

        # initialization window
        self.initWindow()

        # initialization data
        self.default_dir = get_roblox_default_dir()
        
        # Create application data directory
        app_data_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        os.makedirs(app_data_dir, exist_ok=True)
        history_file = os.path.join(app_data_dir, "extracted_history.json")
        
        # Initialize extraction history
        self.download_history = ExtractedHistory(history_file)
        
        # Initialize worker thread
        self.extraction_worker = None
        self.cache_clear_worker = None
        self.mesh_extraction_worker = None
        self.asset_extraction_workers = {}
        self.asset_extraction_ui = {}
        
        # Initialize UI
        self.initUI()
        
        # Show welcome message
        self.add_welcome_message()
        
        # Apply saved theme settings
        self.applyThemeFromConfig()
        
        # Apply responsive layout to all interfaces
        self.applyResponsiveLayoutToAllInterfaces()

    def initWindow(self):
        """Initialize window settings"""
        # Set window title and size
        self.setWindowTitle(lang.get("title"))
        self.resize(990, 700)

        # Set minimum window size
 
        self.setMinimumSize(750, 570)

        self.setMinimumSize(720, 570)
   

        # Set automatic theme
        setTheme(Theme.AUTO)

        # Set window icon
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                self.setWindowIcon(QIcon(icon_path))
        except Exception as e:
            print(f"Failed to set window icon: {e}")

        # Set window effects and background
        self.setWindowBackground()

    def setWindowBackground(self):
        """Set the window background to ensure dark mode displays correctly"""
        # Set a dark background for the main window
        self.setStyleSheet("""
            FluentWindow {
                background-color: rgb(32, 32, 32);
            }
            QWidget {
                background-color: transparent;
            }
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollArea > QWidget > QWidget {
                background-color: transparent;
            }
        """)

    def applyThemeFromConfig(self):
        """Apply theme settings from configuration file"""
        try:
            # Get theme settings
            theme_setting = self.config_manager.get("theme", "dark")
            
            # Update central log processor theme settings
            CentralLogHandler.getInstance().set_theme(theme_setting)
            
            # Make sure to synchronize configuration to PyQt-Fluent-Widgets on startup
            self.config_manager.sync_theme_to_qfluent()
            
            # Use lazy calling to apply themes to avoid modifying the dictionary during dictionary iteration
            QTimer.singleShot(10, lambda: self._safelyApplyTheme(theme_setting))
        except Exception as e:
            print(f"Error applying theme configuration: {e}")
    
    def _safelyApplyTheme(self, theme_setting):
        """Apply theme settings securely"""
        try:
            # Apply theme mode
            if theme_setting == "light":
                setTheme(Theme.LIGHT)
            elif theme_setting == "dark":
                setTheme(Theme.DARK)
            else:  # auto
                setTheme(Theme.AUTO)
            
            # Apply theme colors
            try:
                # Make sure the setThemeColor function is available
                if 'setThemeColor' in globals():
                    use_custom_color = self.config_manager.get("use_custom_theme_color", False)
                    if use_custom_color:
                        theme_color = self.config_manager.get("theme_color", "#0078d4")
                        setThemeColor(QColor(theme_color))
                    else:
                        setThemeColor(QColor("#0078d4"))  # Default blue
                else:
                    print("Warning: setThemeColor function is not available, skipping theme color setting")
            except Exception as e:
                print(f"Error applying theme color: {e}")

            # Make sure the UI has been initialized before updating the style
            QTimer.singleShot(100, self.updateAllStyles)
        except Exception as e:
            print(f"Error applying theme safely: {e}")

    def initUI(self):
        """Initialize UI components"""
        # Create main interface
        self.homeInterface = QWidget()
        self.homeInterface.setObjectName("homeInterface")

        self.extractInterface = QWidget()
        self.extractInterface.setObjectName("extractInterface")

        # Added new image and texture extraction interface
        self.extractImagesInterface = QWidget()
        self.extractImagesInterface.setObjectName("extractImagesInterface")

        self.extractTexturesInterface = QWidget()
        self.extractTexturesInterface.setObjectName("extractTexturesInterface")

        self.extractMeshesInterface = QWidget()
        self.extractMeshesInterface.setObjectName("extractMeshesInterface")

        self.extractOtherAssetsInterface = QWidget()
        self.extractOtherAssetsInterface.setObjectName("extractOtherAssetsInterface")

        self.extractAllAssetsInterface = QWidget()
        self.extractAllAssetsInterface.setObjectName("extractAllAssetsInterface")

        self.extractRbxmInterface = QWidget()
        self.extractRbxmInterface.setObjectName("extractRbxmInterface")

        self.clearCacheInterface = QWidget()
        self.clearCacheInterface.setObjectName("clearCacheInterface")

        self.historyInterface = QWidget()
        self.historyInterface.setObjectName("historyInterface")

        self.settingsInterface = QWidget()
        self.settingsInterface.setObjectName("settingsInterface")

        self.aboutInterface = QWidget()
        self.aboutInterface.setObjectName("aboutInterface")

        # Set navigation - use fixed routing keys instead of translated text
        self.addSubInterface(self.homeInterface, FluentIcon.HOME, lang.get("home"))
        
        # Add Extract tree menu
        extract_tree = self.navigationInterface.addItem(
            routeKey="extract",
            icon=FluentIcon.DOWNLOAD,
            text=lang.get("extract"),
            onClick=None,
            selectable=False,
            position=NavigationItemPosition.TOP
        )
        
        # First make sure the interface is added to the stack widget
        self.stackedWidget.addWidget(self.extractInterface)
        
        # Add submenu item
        self.navigationInterface.addItem(
            routeKey=self.extractInterface.objectName(),
            icon=FluentIcon.MUSIC,
            text=lang.get("extract_audio"),
            onClick=lambda: self.switchTo(self.extractInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )
        
        # Also make sure the other interfaces are added to the stack widget
        self.stackedWidget.addWidget(self.extractImagesInterface)
        self.stackedWidget.addWidget(self.extractTexturesInterface)
        self.stackedWidget.addWidget(self.extractMeshesInterface)
        self.stackedWidget.addWidget(self.extractOtherAssetsInterface)
        self.stackedWidget.addWidget(self.extractAllAssetsInterface)
        self.stackedWidget.addWidget(self.extractRbxmInterface)
        
        self.navigationInterface.addItem(
            routeKey=self.extractImagesInterface.objectName(),
            icon=FluentIcon.PHOTO,
            text=lang.get("extract_images"),
            onClick=lambda: self.switchTo(self.extractImagesInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )
        
        self.navigationInterface.addItem(
            routeKey=self.extractTexturesInterface.objectName(),
            icon=FluentIcon.PALETTE,
            text=lang.get("extract_textures"),
            onClick=lambda: self.switchTo(self.extractTexturesInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )

        self.navigationInterface.addItem(
            routeKey=self.extractMeshesInterface.objectName(),
            icon=FluentIcon.VIEW,
            text=lang.get("extract_meshes"),
            onClick=lambda: self.switchTo(self.extractMeshesInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )

        self.navigationInterface.addItem(
            routeKey=self.extractOtherAssetsInterface.objectName(),
            icon=FluentIcon.DOCUMENT,
            text=lang.get("extract_other_assets"),
            onClick=lambda: self.switchTo(self.extractOtherAssetsInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )

        self.navigationInterface.addItem(
            routeKey=self.extractAllAssetsInterface.objectName(),
            icon=FluentIcon.DOWNLOAD,
            text=lang.get("extract_all_assets"),
            onClick=lambda: self.switchTo(self.extractAllAssetsInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )

        self.navigationInterface.addItem(
            routeKey=self.extractRbxmInterface.objectName(),
            icon=FluentIcon.DOCUMENT,
            text=lang.get("extract_rbxm_meshes"),
            onClick=lambda: self.switchTo(self.extractRbxmInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )
        
        # Extract tree menu is closed by default
        extract_tree.setExpanded(False)
        
        self.addSubInterface(self.clearCacheInterface, FluentIcon.DELETE, lang.get("clear_cache"))
        self.addSubInterface(self.historyInterface, FluentIcon.HISTORY, lang.get("view_history"))

        # Add bottom navigation items - order matters
        # First add the bloonkyyrr avatar button, making sure it is above the settings button
        try:
            from src.components.avatar import AvatarWidget
            # Set the lang variable of the avatar_widget module
            import src.components.avatar.avatar_widget as avatar_widget_module
            avatar_widget_module.lang = lang
            
            avatar_widget = AvatarWidget(parent=self)
            self.navigationInterface.addWidget(
                routeKey="avatar_widget",
                widget=avatar_widget,
                position=NavigationItemPosition.BOTTOM,
                tooltip="bloonkyyrr"
            )
        except Exception as e:
            print(f"Error adding avatar widget: {e}")

        # Then add settings and about buttons
        self.addSubInterface(self.settingsInterface, FluentIcon.SETTING, lang.get("settings"),
                             position=NavigationItemPosition.BOTTOM)
        self.addSubInterface(self.aboutInterface, FluentIcon.INFO, lang.get("about"),
                             position=NavigationItemPosition.BOTTOM)

        # Initialize each interface
        self.setupHomeInterface()
        self.setupExtractInterface()
        self.setupExtractImagesInterface()
        self.setupExtractTexturesInterface()
        self.setupExtractMeshesInterface()
        self.setupExtractOtherAssetsInterface()
        self.setupExtractAllAssetsInterface()
        self.setupExtractRbxmInterface()
        self.setupClearCacheInterface()
        self.setupHistoryInterface()
        self.setupSettingsInterface()
        self.setupAboutInterface()

        # Set default interface - use interface objects instead of text
        self.switchTo(self.homeInterface)

        # Listen for interface switching events
        self.stackedWidget.currentChanged.connect(self.onInterfaceChanged)

    def setupHomeInterface(self):
        """Set the homepage interface - responsive design optimized version"""
        # Create scroll area
        scroll = ScrollArea(self.homeInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # Create the main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 20, 20, 20)  # Reduce margins to fit small screens
        content_layout.setSpacing(15)  # reduce spacing

        # Welcome Banner Card – Responsive Design
        welcome_card = CardWidget()
        welcome_card.setMinimumHeight(180)  # Set minimum height instead of fixed height
        welcome_layout = QVBoxLayout(welcome_card)
        welcome_layout.setContentsMargins(20, 15, 20, 15)  # reduce padding

        # Banner content - use responsive layout
        banner_content = QHBoxLayout()
        banner_content.setSpacing(15)

        # Left side: text content
        text_container = QWidget()
        text_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(8)

        welcome_title = DisplayLabel(lang.get("welcome_message"))
        welcome_title.setObjectName("welcomeTitle")
        welcome_title.setWordWrap(True)  # Allow text to wrap

        welcome_subtitle = BodyLabel(lang.get("about_description"))
        welcome_subtitle.setWordWrap(True)
        welcome_subtitle.setObjectName("welcomeSubtitle")

        text_layout.addWidget(welcome_title)
        text_layout.addWidget(welcome_subtitle)

        # Right: Icon (hidden on small screens)
        icon_container = QWidget()
        icon_container.setFixedSize(100, 100)
        icon_container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)

        self.home_icon_label = QLabel()
        self.home_icon_label.setAlignment(Qt.AlignCenter)
        self.loadHomeIcon()
        icon_layout.addWidget(self.home_icon_label)

        # Add to banner layout
        banner_content.addWidget(text_container, 3)
        banner_content.addWidget(icon_container, 1)

        # Quick Action Buttons - Responsive Arrangement
        action_container = QWidget()
        # Use FlowLayout instead of fixed horizontal layout
        action_layout = FlowLayout(action_container)
        action_layout.setContentsMargins(0, 10, 0, 0)
        action_layout.setSpacing(10)

        extract_btn = PrimaryPushButton(FluentIcon.DOWNLOAD, lang.get("extract_audio"))
        extract_btn.setFixedSize(140, 35)
        extract_btn.clicked.connect(lambda: self.switchTo(self.extractInterface))

        clear_cache_btn = PushButton(FluentIcon.DELETE, lang.get("clear_cache"))
        clear_cache_btn.setFixedSize(120, 35)
        clear_cache_btn.clicked.connect(lambda: self.switchTo(self.clearCacheInterface))

        settings_btn = TransparentPushButton(FluentIcon.SETTING, lang.get("settings"))
        settings_btn.setFixedSize(100, 35)
        settings_btn.clicked.connect(lambda: self.switchTo(self.settingsInterface))

        action_layout.addWidget(extract_btn)
        action_layout.addWidget(clear_cache_btn)
        action_layout.addWidget(settings_btn)

        # Assemble welcome card
        welcome_layout.addLayout(banner_content)
        welcome_layout.addWidget(action_container)
        content_layout.addWidget(welcome_card)

        # Featured Cards - Using Responsive FlowLayout
        features_card = CardWidget()
        features_layout = QVBoxLayout(features_card)
        features_layout.setContentsMargins(20, 15, 20, 15)
        features_layout.setSpacing(12)

        features_title = SubtitleLabel(lang.get("features"))
        features_title.setObjectName("featuresTitle")
        features_layout.addWidget(features_title)

        # Create responsive feature containers
        features_container = QWidget()
        self.features_flow_layout = FlowLayout(features_container)
        self.features_flow_layout.setSpacing(10)
        self.features_flow_layout.setContentsMargins(0, 0, 0, 0)

        # Featured items
        feature_items = [
            (FluentIcon.SPEED_HIGH, lang.get("feature_1")),
            (FluentIcon.ACCEPT, lang.get("feature_2")),
            (FluentIcon.FOLDER, lang.get("feature_3")),
            (FluentIcon.MUSIC, lang.get("feature_4"))
        ]

        for icon, text in feature_items:
            feature_widget = ResponsiveFeatureItem(icon, text)
            self.features_flow_layout.addWidget(feature_widget)

        features_layout.addWidget(features_container)
        content_layout.addWidget(features_card)

        # Information Row - Responsive Grid Layout
        info_container = QWidget()
        info_grid = QGridLayout(info_container)
        info_grid.setSpacing(15)
        info_grid.setContentsMargins(0, 0, 0, 0)

        # System information card
        system_card = CardWidget()
        system_card.setMinimumWidth(250)  # Set minimum width
        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(20, 15, 20, 15)

        system_title = StrongBodyLabel(lang.get("system_info"))
        system_layout.addWidget(system_title)

        # System information items
        cpu_info = f"{lang.get('cpu_cores')}: {multiprocessing.cpu_count()}"
        recommended_threads = f"{lang.get('recommended_threads')}: {min(32, multiprocessing.cpu_count() * 2)}"
        ffmpeg_status = f"{lang.get('ffmpeg_status')}: {lang.get('available') if is_ffmpeg_available() else lang.get('not_available')}"

        system_layout.addWidget(CaptionLabel(cpu_info))
        system_layout.addWidget(CaptionLabel(recommended_threads))
        system_layout.addWidget(CaptionLabel(ffmpeg_status))

        # catalog information card
        dir_card = CardWidget()
        dir_card.setMinimumWidth(250)  # Set minimum width
        dir_layout = QVBoxLayout(dir_card)
        dir_layout.setContentsMargins(15, 12, 15, 12)

        dir_title = StrongBodyLabel(lang.get("default_dir"))
        dir_layout.addWidget(dir_title)

        dir_path_label = CaptionLabel(self.default_dir)
        dir_path_label.setWordWrap(True)
        dir_layout.addWidget(dir_path_label)

        dir_actions = QHBoxLayout()
        dir_actions.setContentsMargins(0, 8, 0, 0)
        dir_actions.setSpacing(8)

        open_dir_btn = PillPushButton(FluentIcon.FOLDER, lang.get("open_directory"))
        open_dir_btn.setFixedHeight(28)
        open_dir_btn.clicked.connect(lambda: open_directory(self.default_dir))

        copy_path_btn = TransparentPushButton(FluentIcon.COPY, lang.get("copy_path"))
        copy_path_btn.setFixedHeight(28)
        copy_path_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.default_dir))

        dir_actions.addWidget(open_dir_btn)
        dir_actions.addWidget(copy_path_btn)
        dir_actions.addStretch()

        dir_layout.addLayout(dir_actions)

        # Add to grid layout (responsive arrangement)
        info_grid.addWidget(system_card, 0, 0)
        info_grid.addWidget(dir_card, 0, 1)

        # Set column stretching so cards distribute space evenly
        info_grid.setColumnStretch(0, 1)
        info_grid.setColumnStretch(1, 1)

        content_layout.addWidget(info_container)

        # Recent activity log card
        log_card = CardWidget()
        log_card.setMinimumHeight(200)  # Use minimum height instead of fixed height
        log_card.setMaximumHeight(300)

        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(15, 10, 15, 12)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.homeLogText = TextEdit()
        self.homeLogText.setReadOnly(True)
        self.homeLogText.setMinimumHeight(120)
        log_layout.addWidget(self.homeLogText)

        content_layout.addWidget(log_card)

        # Add flex space
        content_layout.addStretch()

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.homeInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Apply styles
        self.setHomeStyles()

        # Connect window size change events to optimize layout
        self.resizeEvent = self._create_responsive_resize_handler(self.resizeEvent)

    def _create_responsive_resize_handler(self, original_resize_event):
        """Create a responsive resize handler"""

        def responsive_resize_event(event):
            # Call the original resize event
            if original_resize_event:
                original_resize_event(event)

            # Responsive adjustments
            if hasattr(self, 'homeInterface'):
                self._adjust_responsive_layout(event.size().width())

        return responsive_resize_event

    def _adjust_responsive_layout(self, window_width):
        """Responsive layout adapted to window width"""
        try:
            # Breakpoint settings
            MOBILE_BREAKPOINT = 600
            TABLET_BREAKPOINT = 900

            # Adjust the size and arrangement of feature items
            if hasattr(self, 'features_flow_layout'):
                # Resize FlowLayout's items based on window width
                for i in range(self.features_flow_layout.count()):
                    item = self.features_flow_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        if isinstance(widget, ResponsiveFeatureItem):
                            if window_width < MOBILE_BREAKPOINT:
                                # Mobile devices: smaller projects
                                widget.setMinimumSize(120, 70)
                                widget.setMaximumSize(180, 70)
                            elif window_width < TABLET_BREAKPOINT:
                                # Tablet device: medium size
                                widget.setMinimumSize(140, 75)
                                widget.setMaximumSize(200, 75)
                            else:
                                # Desktop: normal size
                                widget.setMinimumSize(160, 80)
                                widget.setMaximumSize(220, 80)

            # Hide icons on small screens
            if hasattr(self, 'home_icon_label'):
                icon_container = self.home_icon_label.parent()
                if icon_container:
                    if window_width < MOBILE_BREAKPOINT:
                        icon_container.hide()
                    else:
                        icon_container.show()

        except Exception as e:
            # Handle exceptions silently to avoid affecting the normal operation of the UI
            pass

    def loadHomeIcon(self):
        """Load homepage icon"""
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                pixmap = QPixmap(icon_path)
                scaled_pixmap = pixmap.scaled(
                    80, 80,  # Reduce icon size
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.home_icon_label.setPixmap(scaled_pixmap)
            else:
                # Use default text
                self.home_icon_label.setText("♪")
                font = QFont()
                font.setPointSize(36)  # Reduce font size
                self.home_icon_label.setFont(font)
                self.home_icon_label.setAlignment(Qt.AlignCenter)
        except Exception as e:
            print(f"Failed to load home page icon: {e}")

    def setHomeStyles(self):
        """Set homepage style"""
        # Check the current theme and style it accordingly
        theme = self.config_manager.get("theme", "dark")

        if theme == "light":
            # light mode style
            self.homeInterface.setStyleSheet("""
                #welcomeTitle {
                    font-size: 26px;
                    font-weight: bold;
                    color: rgb(0, 0, 0);
                }
                #welcomeSubtitle {
                    font-size: 14px;
                    color: rgba(0, 0, 0, 0.7);
                }
                #featuresTitle {
                    font-size: 18px;
                    font-weight: 600;
                    color: rgb(0, 0, 0);
                }
            """)
        else:
            # dark mode style
            self.homeInterface.setStyleSheet("""
                #welcomeTitle {
                    font-size: 26px;
                    font-weight: bold;
                    color: rgb(255, 255, 255);
                }
                #welcomeSubtitle {
                    font-size: 14px;
                    color: rgba(255, 255, 255, 0.8);
                }
                #featuresTitle {
                    font-size: 18px;
                    font-weight: 600;
                    color: rgb(255, 255, 255);
                }
            """)

    def setupExtractInterface(self):
        """Set up the audio extraction interface"""
        # Create scroll area
        scroll = ScrollArea(self.extractInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # Directory selection card
        dir_card = CardWidget()
        dir_card_layout = QVBoxLayout(dir_card)
        dir_card_layout.setContentsMargins(20, 15, 20, 15)
        dir_card_layout.setSpacing(15)

        dir_title = StrongBodyLabel(lang.get("directory"))
        dir_card_layout.addWidget(dir_title)

        # Directory input line
        dir_input_layout = QHBoxLayout()
        dir_input_layout.setSpacing(10)

        self.dirInput = LineEdit()
        self.dirInput.setText(self.default_dir)
        self.dirInput.setPlaceholderText(lang.get("input_dir"))
        self.dirInput.setClearButtonEnabled(True)

        browse_btn = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse"))
        browse_btn.setFixedSize(100, 33)
        browse_btn.clicked.connect(self.browseDirectory)

        dir_input_layout.addWidget(self.dirInput, 1)
        dir_input_layout.addWidget(browse_btn)

        dir_card_layout.addLayout(dir_input_layout)

        # Add directory hint
        dir_hint = CaptionLabel(f"{lang.get('default_dir')}: {self.default_dir}")
        dir_hint.setWordWrap(True)
        dir_card_layout.addWidget(dir_hint)

        content_layout.addWidget(dir_card)

        # Classification method card
        classification_card = CardWidget()
        class_card_layout = QVBoxLayout(classification_card)
        class_card_layout.setContentsMargins(20, 15, 20, 15)
        class_card_layout.setSpacing(15)

        class_title = StrongBodyLabel(lang.get("classification_method"))
        class_card_layout.addWidget(class_title)

        # Classification method selection
        self.classification_group = QButtonGroup()

        duration_row = QHBoxLayout()
        self.durationRadio = RadioButton(lang.get("classify_by_duration"))
        self.durationRadio.setChecked(True)
        duration_icon = IconWidget(FluentIcon.CALENDAR)
        duration_icon.setFixedSize(16, 16)
        duration_row.addWidget(duration_icon)
        duration_row.addWidget(self.durationRadio)
        duration_row.addStretch()

        size_row = QHBoxLayout()
        self.sizeRadio = RadioButton(lang.get("classify_by_size"))
        size_icon = IconWidget(FluentIcon.DOCUMENT)
        size_icon.setFixedSize(16, 16)
        size_row.addWidget(size_icon)
        size_row.addWidget(self.sizeRadio)
        size_row.addStretch()

        self.classification_group.addButton(self.durationRadio)
        self.classification_group.addButton(self.sizeRadio)

        class_card_layout.addLayout(duration_row)
        class_card_layout.addLayout(size_row)

        # FFmpeg warning
        if not is_ffmpeg_available():
            ffmpeg_warning = InfoBar.warning(
                title="FFmpeg",
                content=lang.get("ffmpeg_not_found_warning"),
                orient=Qt.Horizontal,
                isClosable=False,
                duration=-1,
                parent=None
            )
            class_card_layout.addWidget(ffmpeg_warning)

        # Classification information label
        self.classInfoLabel = CaptionLabel(lang.get("info_duration_categories"))
        self.classInfoLabel.setWordWrap(True)
        class_card_layout.addWidget(self.classInfoLabel)

        # Connection classification method selection event
        self.durationRadio.toggled.connect(self.updateClassificationInfo)

        content_layout.addWidget(classification_card)

        # Processing tabs
        options_card = CardWidget()
        options_card_layout = QVBoxLayout(options_card)
        options_card_layout.setContentsMargins(20, 15, 20, 15)
        options_card_layout.setSpacing(15)

        options_title = StrongBodyLabel(lang.get("processing_info"))
        options_card_layout.addWidget(options_title)

        # Thread number setting
        threads_row = QHBoxLayout()
        threads_icon = IconWidget(FluentIcon.SPEED_HIGH)
        threads_icon.setFixedSize(16, 16)
        threads_label = BodyLabel(lang.get("threads_prompt"))

        self.threadsSpinBox = SpinBox()
        self.threadsSpinBox.setRange(1, 128)
        self.threadsSpinBox.setValue(min(32, multiprocessing.cpu_count() * 2))
        self.threadsSpinBox.setFixedWidth(120)
        self.threadsSpinBox.setFixedHeight(32)

        threads_row.addWidget(threads_icon)
        threads_row.addWidget(threads_label)
        threads_row.addStretch()
        threads_row.addWidget(self.threadsSpinBox)

        options_card_layout.addLayout(threads_row)

        # Add processing tips
        info_list = [
            lang.get("info_skip_downloaded")
        ]

        for info in info_list:
            info_label = CaptionLabel(f"• {info}")
            info_label.setWordWrap(True)
            options_card_layout.addWidget(info_label)

        content_layout.addWidget(options_card)

        # Operation control card
        control_card = CardWidget()
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(25, 20, 25, 20)
        control_layout.setSpacing(15)

        # progress display
        progress_layout = QVBoxLayout()

        # progress bar
        self.progressBar = ProgressBar()
        self.progressBar.setValue(0)
        self.progressBar.setTextVisible(True)

        # progress information
        self.progressLabel = CaptionLabel(lang.get("ready"))
        self.progressLabel.setAlignment(Qt.AlignCenter)

        progress_layout.addWidget(self.progressBar)
        progress_layout.addWidget(self.progressLabel)

        # Action button
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        self.extractButton = PrimaryPushButton(FluentIcon.DOWNLOAD, lang.get("start_extraction"))
        self.extractButton.setFixedHeight(40)
        self.extractButton.clicked.connect(self.startExtraction)

        self.cancelButton = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        self.cancelButton.setFixedHeight(40)
        self.cancelButton.clicked.connect(self.cancelExtraction)
        self.cancelButton.hide()  # initial hiding

        button_layout.addWidget(self.extractButton)
        button_layout.addWidget(self.cancelButton)
        button_layout.addStretch()

        control_layout.addLayout(progress_layout)
        control_layout.addLayout(button_layout)
        content_layout.addWidget(control_card)

        # log area
        log_card = CardWidget()
        log_card.setFixedHeight(300)

        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.extractLogText = TextEdit()
        self.extractLogText.setReadOnly(True)
        self.extractLogText.setFixedHeight(220)
        log_layout.addWidget(self.extractLogText)

        content_layout.addWidget(log_card)

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.extractInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Create log handler
        self.extractLogHandler = LogHandler(self.extractLogText)

    def setupExtractImagesInterface(self):
        self._setupCacheAssetInterface(
            self.extractImagesInterface,
            lang.get("extract_images"),
            {"Images"},
            lang.get("image_extract_description"),
        )

    def setupExtractTexturesInterface(self):
        self._setupCacheAssetInterface(
            self.extractTexturesInterface,
            lang.get("extract_textures"),
            {"Textures"},
            lang.get("texture_extract_description"),
            allow_ktx2_png=True,
        )

    def setupExtractOtherAssetsInterface(self):
        categories = {"Animations", "Models", "Scripts", "Fonts", "Video", "Metadata", "Other"}
        self._setupCacheAssetInterface(
            self.extractOtherAssetsInterface,
            lang.get("extract_other_assets"),
            categories,
            lang.get("other_asset_extract_description"),
        )

    def setupExtractAllAssetsInterface(self):
        self._setupCacheAssetInterface(
            self.extractAllAssetsInterface,
            lang.get("extract_all_assets"),
            None,
            lang.get("asset_extract_description"),
            allow_ktx2_png=True,
        )

    def _setupCacheAssetInterface(self, interface, title_text, categories,
                                  description_text, allow_ktx2_png=False):
        """Create a shared scan/export page for a cache asset category."""
        page_key = interface.objectName()
        scroll = ScrollArea(interface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        source_card = CardWidget()
        source_layout = QVBoxLayout(source_card)
        source_layout.setContentsMargins(20, 15, 20, 15)
        source_layout.setSpacing(12)
        source_layout.addWidget(TitleLabel(title_text))
        description = BodyLabel(description_text)
        description.setWordWrap(True)
        source_layout.addWidget(description)

        conversion_checkbox = None
        if allow_ktx2_png:
            conversion_checkbox = CheckBox(lang.get("convert_ktx2_to_png_option"))
            conversion_checkbox.setChecked(
                self.config_manager.get("convert_ktx2_to_png", True)
            )
            conversion_checkbox.stateChanged.connect(
                lambda state: self.config_manager.set("convert_ktx2_to_png", bool(state))
            )
            source_layout.addWidget(conversion_checkbox)

        directory_row = QHBoxLayout()
        directory_input = LineEdit()
        directory_input.setText(self.config_manager.get("global_input_path", "") or self.default_dir)
        directory_input.setPlaceholderText(lang.get("input_dir"))
        directory_input.setClearButtonEnabled(True)
        directory_input.textChanged.connect(
            lambda path, key=page_key: self.updateCacheAssetOutputHint(key, path)
        )
        browse_button = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse"))
        browse_button.setFixedSize(100, 33)
        browse_button.clicked.connect(
            lambda checked=False, key=page_key: self.browseCacheAssetDirectory(key)
        )
        directory_row.addWidget(directory_input, 1)
        directory_row.addWidget(browse_button)
        source_layout.addLayout(directory_row)

        output_hint = CaptionLabel()
        output_hint.setWordWrap(True)
        source_layout.addWidget(output_hint)
        content_layout.addWidget(source_card)

        control_card = CardWidget()
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(20, 15, 20, 15)
        control_layout.setSpacing(12)
        progress = ProgressBar()
        progress.setValue(0)
        progress.setTextVisible(True)
        progress_label = CaptionLabel(lang.get("ready"))
        progress_label.setAlignment(Qt.AlignCenter)
        control_layout.addWidget(progress)
        control_layout.addWidget(progress_label)

        buttons = QHBoxLayout()
        start_button = PrimaryPushButton(FluentIcon.DOWNLOAD, lang.get("start_extraction"))
        start_button.setFixedHeight(40)
        start_button.clicked.connect(
            lambda checked=False, key=page_key: self.startCacheAssetExtraction(key)
        )
        cancel_button = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        cancel_button.setFixedHeight(40)
        cancel_button.clicked.connect(
            lambda checked=False, key=page_key: self.cancelCacheAssetExtraction(key)
        )
        cancel_button.hide()
        buttons.addWidget(start_button)
        buttons.addWidget(cancel_button)
        buttons.addStretch()
        control_layout.addLayout(buttons)
        content_layout.addWidget(control_card)

        log_card = CardWidget()
        log_card.setFixedHeight(280)
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)
        log_layout.addWidget(StrongBodyLabel(lang.get("recent_activity")))
        log_text = TextEdit()
        log_text.setReadOnly(True)
        log_text.setFixedHeight(200)
        log_layout.addWidget(log_text)
        content_layout.addWidget(log_card)

        scroll.setWidget(content_widget)
        layout = QVBoxLayout(interface)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

        self.asset_extraction_ui[page_key] = {
            "input": directory_input,
            "output_hint": output_hint,
            "categories": categories,
            "convert_ktx2_to_png": conversion_checkbox,
            "progress": progress,
            "progress_label": progress_label,
            "start": start_button,
            "cancel": cancel_button,
            "log": LogHandler(log_text),
        }
        self.updateCacheAssetOutputHint(page_key, directory_input.text())
        self.setResponsiveContentWidget(scroll)

    def setupExtractMeshesInterface(self):
        """Build the cache mesh extraction screen."""
        scroll = ScrollArea(self.extractMeshesInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        cache_card = CardWidget()
        cache_layout = QVBoxLayout(cache_card)
        cache_layout.setContentsMargins(20, 15, 20, 15)
        cache_layout.setSpacing(12)
        cache_layout.addWidget(TitleLabel(lang.get("extract_meshes")))

        description = BodyLabel(lang.get("mesh_extract_description"))
        description.setWordWrap(True)
        cache_layout.addWidget(description)

        directory_row = QHBoxLayout()
        self.meshDirInput = LineEdit()
        self.meshDirInput.setText(self.config_manager.get("global_input_path", "") or self.default_dir)
        self.meshDirInput.setPlaceholderText(lang.get("input_dir"))
        self.meshDirInput.setClearButtonEnabled(True)
        self.meshDirInput.textChanged.connect(self.updateMeshOutputHint)

        browse_mesh_btn = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse"))
        browse_mesh_btn.setFixedSize(100, 33)
        browse_mesh_btn.clicked.connect(self.browseMeshDirectory)
        directory_row.addWidget(self.meshDirInput, 1)
        directory_row.addWidget(browse_mesh_btn)
        cache_layout.addLayout(directory_row)

        self.meshOutputHint = CaptionLabel()
        self.meshOutputHint.setWordWrap(True)
        self.updateMeshOutputHint(self.meshDirInput.text())
        cache_layout.addWidget(self.meshOutputHint)
        content_layout.addWidget(cache_card)

        control_card = CardWidget()
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(20, 15, 20, 15)
        control_layout.setSpacing(12)

        self.meshProgressBar = ProgressBar()
        self.meshProgressBar.setValue(0)
        self.meshProgressBar.setTextVisible(True)
        self.meshProgressLabel = CaptionLabel(lang.get("ready"))
        self.meshProgressLabel.setAlignment(Qt.AlignCenter)
        control_layout.addWidget(self.meshProgressBar)
        control_layout.addWidget(self.meshProgressLabel)

        button_row = QHBoxLayout()
        self.meshExtractButton = PrimaryPushButton(FluentIcon.DOWNLOAD, lang.get("start_extraction"))
        self.meshExtractButton.setFixedHeight(40)
        self.meshExtractButton.clicked.connect(self.startMeshExtraction)
        self.meshCancelButton = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        self.meshCancelButton.setFixedHeight(40)
        self.meshCancelButton.clicked.connect(self.cancelMeshExtraction)
        self.meshCancelButton.hide()
        button_row.addWidget(self.meshExtractButton)
        button_row.addWidget(self.meshCancelButton)
        button_row.addStretch()
        control_layout.addLayout(button_row)
        content_layout.addWidget(control_card)

        log_card = CardWidget()
        log_card.setFixedHeight(280)
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)
        log_layout.addWidget(StrongBodyLabel(lang.get("recent_activity")))
        self.meshLogText = TextEdit()
        self.meshLogText.setReadOnly(True)
        self.meshLogText.setFixedHeight(200)
        log_layout.addWidget(self.meshLogText)
        content_layout.addWidget(log_card)

        scroll.setWidget(content_widget)
        layout = QVBoxLayout(self.extractMeshesInterface)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)
        self.meshLogHandler = LogHandler(self.meshLogText)
        self.setResponsiveContentWidget(scroll)

    def setupExtractRbxmInterface(self):
        """Set up the mesh export interface"""
        scroll = ScrollArea(self.extractRbxmInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # instruction card
        info_card = CardWidget()
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(20, 15, 20, 15)
        info_layout.setSpacing(10)

        info_title = SubtitleLabel(lang.get("extract_rbxm_meshes"))
        info_title.setObjectName("extractMeshesTitle")
        info_layout.addWidget(info_title)

        info_hint = BodyLabel(lang.get("mesh_hint"))
        info_hint.setWordWrap(True)
        info_layout.addWidget(info_hint)

        content_layout.addWidget(info_card)

        # Source file card
        source_card = CardWidget()
        source_layout = QVBoxLayout(source_card)
        source_layout.setContentsMargins(20, 15, 20, 15)
        source_layout.setSpacing(15)

        source_title = StrongBodyLabel(lang.get("mesh_source"))
        source_layout.addWidget(source_title)

        source_row = QHBoxLayout()
        source_row.setSpacing(10)

        self.rbxmSourceInput = LineEdit()
        self.rbxmSourceInput.setPlaceholderText(lang.get("mesh_source_placeholder"))
        self.rbxmSourceInput.setClearButtonEnabled(True)

        browse_file_btn = PushButton(FluentIcon.DOCUMENT, lang.get("browse_file"))
        browse_file_btn.setFixedSize(100, 33)
        browse_file_btn.clicked.connect(self.browseRbxmSource)

        browse_folder_btn = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse_folder"))
        browse_folder_btn.setFixedSize(100, 33)
        browse_folder_btn.clicked.connect(self.browseRbxmFolder)

        source_row.addWidget(self.rbxmSourceInput, 1)
        source_row.addWidget(browse_file_btn)
        source_row.addWidget(browse_folder_btn)

        source_layout.addLayout(source_row)
        content_layout.addWidget(source_card)

        # Export format card
        format_card = CardWidget()
        format_layout = QVBoxLayout(format_card)
        format_layout.setContentsMargins(20, 15, 20, 15)
        format_layout.setSpacing(12)

        format_title = StrongBodyLabel(lang.get("export_formats"))
        format_layout.addWidget(format_title)

        format_row = QHBoxLayout()
        format_row.setSpacing(20)

        self.rbxmFormatRbxm = CheckBox(lang.get("export_as_rbxm"))
        self.rbxmFormatRbxm.setChecked(bool(self.config_manager.get("export_as_rbxm", True)))
        self.rbxmFormatRbxm.toggled.connect(
            lambda checked: self.config_manager.set("export_as_rbxm", bool(checked))
        )

        self.rbxmFormatObj = CheckBox(lang.get("export_as_obj"))
        self.rbxmFormatObj.setChecked(bool(self.config_manager.get("export_as_obj", True)))
        self.rbxmFormatObj.toggled.connect(
            lambda checked: self.config_manager.set("export_as_obj", bool(checked))
        )

        self.rbxmFormatFbx = CheckBox(lang.get("export_as_fbx"))
        self.rbxmFormatFbx.setChecked(bool(self.config_manager.get("export_as_fbx", False)))
        self.rbxmFormatFbx.toggled.connect(
            lambda checked: self.config_manager.set("export_as_fbx", bool(checked))
        )

        format_row.addWidget(self.rbxmFormatRbxm)
        format_row.addWidget(self.rbxmFormatObj)
        format_row.addWidget(self.rbxmFormatFbx)
        format_row.addStretch()

        format_layout.addLayout(format_row)
        content_layout.addWidget(format_card)

        # Operation control card
        control_card = CardWidget()
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(25, 20, 25, 20)
        control_layout.setSpacing(15)

        self.rbxmProgressBar = ProgressBar()
        self.rbxmProgressBar.setValue(0)
        self.rbxmProgressBar.setTextVisible(True)

        self.rbxmProgressLabel = CaptionLabel(lang.get("ready"))
        self.rbxmProgressLabel.setAlignment(Qt.AlignCenter)

        control_layout.addWidget(self.rbxmProgressBar)
        control_layout.addWidget(self.rbxmProgressLabel)

        button_row = QHBoxLayout()
        button_row.setSpacing(15)

        self.rbxmExportButton = PrimaryPushButton(FluentIcon.DOCUMENT, lang.get("start_mesh_export"))
        self.rbxmExportButton.setFixedHeight(40)
        self.rbxmExportButton.clicked.connect(self.startRbxmExport)

        self.rbxmCancelButton = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        self.rbxmCancelButton.setFixedHeight(40)
        self.rbxmCancelButton.clicked.connect(self.cancelRbxmExport)
        self.rbxmCancelButton.hide()

        button_row.addWidget(self.rbxmExportButton)
        button_row.addWidget(self.rbxmCancelButton)
        button_row.addStretch()

        control_layout.addLayout(button_row)
        content_layout.addWidget(control_card)

        # log area
        log_card = CardWidget()
        log_card.setFixedHeight(300)

        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.rbxmLogText = TextEdit()
        self.rbxmLogText.setReadOnly(True)
        self.rbxmLogText.setFixedHeight(220)
        log_layout.addWidget(self.rbxmLogText)

        content_layout.addWidget(log_card)

        scroll.setWidget(content_widget)

        main_layout = QVBoxLayout(self.extractRbxmInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        self.setResponsiveContentWidget(scroll)

        self.rbxmLogHandler = LogHandler(self.rbxmLogText)
        self.rbxmLogHandler.info(lang.get("mesh_hint"))

    def browseRbxmSource(self):
        """Select a single RBXM model file"""
        start_dir = self.config_manager.get("last_mesh_dir", "") or self.default_dir
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            lang.get("select_rbxm_file"),
            start_dir,
            "Roblox models (*.rbxm *.rbxmx *.rbxl)"
        )
        if file_path:
            self.rbxmSourceInput.setText(file_path)
            self.config_manager.set("last_mesh_dir", os.path.dirname(file_path))

    def browseRbxmFolder(self):
        """Select the folder containing the model"""
        start_dir = self.config_manager.get("last_mesh_dir", "") or self.default_dir
        directory = QFileDialog.getExistingDirectory(self, lang.get("select_rbxm_folder"), start_dir)
        if directory:
            self.rbxmSourceInput.setText(directory)
            self.config_manager.set("last_mesh_dir", directory)

    def startRbxmExport(self):
        """Start exporting mesh"""
        source = self.rbxmSourceInput.text().strip()
        if not source:
            self.rbxmLogHandler.warning(lang.get("mesh_source_placeholder"))
            return

        if not os.path.exists(source):
            self.rbxmLogHandler.error(lang.get("dir_not_exist", source))
            return

        export_rbxm = self.rbxmFormatRbxm.isChecked()
        export_obj = self.rbxmFormatObj.isChecked()
        export_fbx = self.rbxmFormatFbx.isChecked()
        if not (export_rbxm or export_obj or export_fbx):
            self.rbxmLogHandler.warning(lang.get("select_export_format"))
            return

        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            base_dir = custom_output_dir
        else:
            base_dir = os.path.dirname(source) if os.path.isfile(source) else source

        output_dir = os.path.join(base_dir, "extracted_meshes")
        try:
            os.makedirs(output_dir, exist_ok=True)
        except Exception as e:
            self.rbxmLogHandler.error(lang.get("dir_create_failed", str(e)))
            return

        self.rbxm_worker = RbxmMeshExportWorker(source, output_dir, export_rbxm, export_obj, export_fbx)
        self.rbxm_worker.progressUpdated.connect(self.updateRbxmProgress)
        self.rbxm_worker.logMessage.connect(self.handleRbxmLog)
        self.rbxm_worker.finished.connect(self.rbxmExportFinished)

        self.rbxmExportButton.hide()
        self.rbxmCancelButton.show()
        self.rbxmProgressBar.setValue(0)
        self.rbxmProgressLabel.setText(lang.get("processing"))

        self.rbxmStateTooltip = StateToolTip(lang.get("task_running"), lang.get("processing"), self)
        self.rbxmStateTooltip.show()

        self.rbxm_worker.start()

    def cancelRbxmExport(self):
        """Cancel mesh export"""
        if getattr(self, "mesh_worker", None) and self.rbxm_worker.isRunning():
            self.rbxm_worker.cancel()
            self.rbxmCancelButton.hide()
            self.rbxmExportButton.show()
            self.rbxmProgressBar.setValue(0)
            self.rbxmProgressLabel.setText(lang.get("ready"))
            self.handleRbxmLog(lang.get("canceled_by_user"), "warning")

    def updateRbxmProgress(self, current, total):
        """Update mesh export progress"""
        progress = min(100, int((current / total) * 100)) if total else 0
        self.rbxmProgressBar.setValue(progress)

        status_text = f"{progress}% - {current}/{total}"
        self.rbxmProgressLabel.setText(status_text)

        if hasattr(self, "meshStateTooltip"):
            self.rbxmStateTooltip.setContent(status_text)

    def handleRbxmLog(self, message, level="info"):
        """Processing mesh export logs"""
        if not hasattr(self, "meshLogHandler"):
            return
        if level == "error":
            self.rbxmLogHandler.error(message)
        elif level == "warning":
            self.rbxmLogHandler.warning(message)
        elif level == "success":
            self.rbxmLogHandler.success(message)
        else:
            self.rbxmLogHandler.info(message)

    def rbxmExportFinished(self, result):
        """Mesh export completed processing"""
        self.rbxmCancelButton.hide()
        self.rbxmExportButton.show()
        self.rbxmProgressBar.setValue(0)
        self.rbxmProgressLabel.setText(lang.get("ready"))

        if hasattr(self, "meshStateTooltip"):
            self.rbxmStateTooltip.setState(True)
            QTimer.singleShot(2000, self.rbxmStateTooltip.close)

        if result.get("success", False):
            self.rbxmLogHandler.success(lang.get("mesh_export_complete"))
            self.rbxmLogHandler.info(lang.get(
                "mesh_export_summary",
                result.get("total", 0),
                result.get("exported", 0),
                result.get("errors", 0)
            ))
            self.rbxmLogHandler.info(lang.get("output_dir", result.get("output_dir", "")))

            if self.config_manager.get("auto_open_output_dir", True):
                try:
                    target = result.get("output_dir", "")
                    if target and os.path.isdir(target):
                        os.startfile(target)
                except Exception:
                    pass
        else:
            self.rbxmLogHandler.error(result.get("error", lang.get("task_failed")))

    def setupClearCacheInterface(self):
        scroll = ScrollArea(self.clearCacheInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        # Margins and spacing consistent with the Extract interface
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # cache information card
        info_card = CardWidget()
        info_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(20, 15, 20, 15)
        info_layout.setSpacing(12)
        content_layout.addWidget(info_card)

        # Title
        info_title = TitleLabel(lang.get("clear_cache"))
        info_layout.addWidget(info_title)

        # Description
        desc_label = BodyLabel(lang.get("cache_description"))
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label)

        # Caching location information
        location_row = QHBoxLayout()
        location_icon = IconWidget(FluentIcon.FOLDER)
        location_icon.setFixedSize(20, 20)
        location_label = StrongBodyLabel(lang.get("cache_location"))
        location_row.addWidget(location_icon)
        location_row.addWidget(location_label)
        location_row.addStretch()

        info_layout.addLayout(location_row)

        # Cache path
        cache_path_label = CaptionLabel(self.default_dir)
        cache_path_label.setWordWrap(True)
        cache_path_label.setStyleSheet(
            "QLabel { background-color: rgba(255, 255, 255, 0.05); padding: 8px; border-radius: 4px; }")
        info_layout.addWidget(cache_path_label)

        # Quick action buttons
        quick_actions = QHBoxLayout()
        quick_actions.setSpacing(10)

        open_cache_btn = PushButton(FluentIcon.FOLDER, lang.get("open_directory"))
        open_cache_btn.clicked.connect(lambda: open_directory(self.default_dir))

        copy_cache_btn = TransparentPushButton(FluentIcon.COPY, lang.get("copy_path"))
        copy_cache_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.default_dir))

        quick_actions.addWidget(open_cache_btn)
        quick_actions.addWidget(copy_cache_btn)
        quick_actions.addStretch()

        info_layout.addLayout(quick_actions)
        content_layout.addWidget(info_card)


        # Operation control card
        control_card = CardWidget()
        control_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(25, 20, 25, 20)
        control_layout.setSpacing(15)
        content_layout.addWidget(control_card)

        # progress display
        progress_layout = QVBoxLayout()
        self.cacheProgressBar = ProgressBar()
        self.cacheProgressBar.setValue(0)
        self.cacheProgressBar.setTextVisible(True)
        self.cacheProgressLabel = CaptionLabel(lang.get("ready"))
        self.cacheProgressLabel.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.cacheProgressBar)
        progress_layout.addWidget(self.cacheProgressLabel)

        control_layout.addLayout(progress_layout)

        # Action button
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        self.clearCacheButton = PrimaryPushButton(FluentIcon.DELETE, lang.get("clear_cache"))
        self.clearCacheButton.setFixedHeight(40)
        self.clearCacheButton.clicked.connect(self.clearAudioCache)

        self.cancelClearButton = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        self.cancelClearButton.setFixedHeight(40)
        self.cancelClearButton.clicked.connect(self.cancelClearCache)
        self.cancelClearButton.hide()

        button_layout.addWidget(self.clearCacheButton)
        button_layout.addWidget(self.cancelClearButton)
        button_layout.addStretch()

        control_layout.addLayout(progress_layout)
        control_layout.addLayout(button_layout)
        content_layout.addWidget(control_card)

        # log area
        log_card = CardWidget()
        log_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.cacheLogText = TextEdit()
        self.cacheLogText.setReadOnly(True)
        self.cacheLogText.setFixedHeight(220)
        log_layout.addWidget(self.cacheLogText)

        content_layout.addWidget(log_card)

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.clearCacheInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Create log handler
        self.cacheLogHandler = LogHandler(self.cacheLogText)

        # Apply styles
        self.setCacheStyles()

    def setCacheStyles(self):
        """Set cache interface style"""
        theme = self.config_manager.get("theme", "dark")

        if theme == "light":
            self.clearCacheInterface.setStyleSheet("""
                #cacheTitle {
                    color: rgb(0, 0, 0);
                    font-size: 24px;
                    font-weight: bold;
                }
            """)
        else:
            self.clearCacheInterface.setStyleSheet("""
                #cacheTitle {
                    color: rgb(255, 255, 255);
                    font-size: 24px;
                    font-weight: bold;
                }
            """)

    def setupHistoryInterface(self):
        """Set history interface"""
        # Create scroll area
        scroll = ScrollArea(self.historyInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # Historical statistics card
        stats_card = CardWidget()
        stats_card.setMaximumHeight(220)  # Limit the maximum height to prevent abnormal amplification
        stats_layout = QVBoxLayout(stats_card)
        stats_layout.setContentsMargins(25, 20, 25, 20)
        stats_layout.setSpacing(15)

        # Title
        stats_title = TitleLabel(lang.get("history_stats"))
        stats_title.setObjectName("historyTitle")
        stats_layout.addWidget(stats_title)

        # Statistics
        history_size = self.download_history.get_history_size()

        # File number display
        count_row = QHBoxLayout()
        count_icon = IconWidget(FluentIcon.DOCUMENT)
        count_icon.setFixedSize(24, 24)
        self.historyCountLabel = SubtitleLabel(lang.get("files_recorded", history_size))
        self.historyCountLabel.setObjectName("historyCount")

        count_row.addWidget(count_icon)
        count_row.addWidget(self.historyCountLabel)
        count_row.addStretch()

        stats_layout.addLayout(count_row)

        # Historical file location label (fixed display)
        self.historyLocationLabel = CaptionLabel("")
        self.historyLocationLabel.setWordWrap(True)
        self.historyLocationLabel.setStyleSheet(
            "QLabel { background-color: rgba(255, 255, 255, 0.05); padding: 8px; border-radius: 4px; }")
        stats_layout.addWidget(self.historyLocationLabel)

        # Update location label based on whether it has history
        if history_size > 0:
            history_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "extracted_history.json")
            self.historyLocationLabel.setText(lang.get("history_file_location", history_file))
            self.historyLocationLabel.show()
        else:
            self.historyLocationLabel.hide()

        # Action button row
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        button_layout.setContentsMargins(0, 10, 0, 0)

        # Clear history button (always shown)
        self.clearHistoryButton = PrimaryPushButton(FluentIcon.DELETE, lang.get("clear_history"))
        self.clearHistoryButton.setFixedHeight(40)
        self.clearHistoryButton.clicked.connect(self.clearHistory)
        button_layout.addWidget(self.clearHistoryButton)

        # View history file button (displayed based on conditions)
        self.viewHistoryButton = PushButton(FluentIcon.VIEW, lang.get("view_history_file"))
        self.viewHistoryButton.setFixedHeight(40)
        self.viewHistoryButton.clicked.connect(
            lambda: open_directory(os.path.dirname(self.download_history.history_file)))
        button_layout.addWidget(self.viewHistoryButton)

        # Show/hide view button based on whether there is history
        if history_size > 0:
            self.viewHistoryButton.show()
        else:
            self.viewHistoryButton.hide()

        button_layout.addStretch()
        stats_layout.addLayout(button_layout)

        content_layout.addWidget(stats_card)

        # History overview card (fixed structure)
        self.historyOverviewCard = CardWidget()
        self.historyOverviewCard.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)  # Key: adaptive width
        self.historyOverviewCard.setMaximumHeight(120)
        overview_layout = QVBoxLayout(self.historyOverviewCard)
        overview_layout.setContentsMargins(20, 15, 20, 15)

        overview_title = StrongBodyLabel(lang.get("history_overview"))
        overview_layout.addWidget(overview_title)

        self.historyStatsLabel = CaptionLabel("")
        overview_layout.addWidget(self.historyStatsLabel)

        # Add flex space
        overview_layout.addStretch()

        content_layout.addWidget(self.historyOverviewCard)

        # log area
        log_card = CardWidget()
        log_card.setFixedHeight(300)

        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.historyLogText = TextEdit()
        self.historyLogText.setReadOnly(True)
        self.historyLogText.setFixedHeight(220)
        log_layout.addWidget(self.historyLogText)

        content_layout.addWidget(log_card)

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.historyInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Create log handler
        self.historyLogHandler = LogHandler(self.historyLogText)

        # Apply styles
        self.setHistoryStyles()

    def updateHistoryOverview(self, history_size):
        """Update historical overview information"""
        if history_size > 0:
            avg_files = history_size // max(1, history_size // 50)
            try:
                file_size = os.path.getsize(self.download_history.history_file) / 1024
            except:
                file_size = 0

            stats_info = f"""
• {lang.get('total_files', history_size)}
• {lang.get('avg_files_per_extraction', avg_files)}
• {lang.get('history_file_size', f"{file_size:.1f}")}
            """.strip()

            self.historyStatsLabel.setText(stats_info)
            self.historyOverviewCard.show()
        else:
            self.historyOverviewCard.hide()

    def onInterfaceChanged(self, index):
        """Interface switching event handling"""
        try:
            current_widget = self.stackedWidget.widget(index)
            # If you switch to the history interface, refresh the data
            if current_widget == self.historyInterface:
                self.refreshHistoryInterface()
            # If you switch to the extraction interface, update the thread number setting
            elif current_widget == self.extractInterface:
                # Read the default number of threads from the configuration and update the interface
                default_threads = self.config_manager.get("threads", min(32, multiprocessing.cpu_count() * 2))
                if hasattr(self, 'threadsSpinBox'):
                    self.threadsSpinBox.setValue(default_threads)
        except Exception as e:
            pass

    def setupHistoryButtons(self, history_size):
        """Set buttons for the history interface"""
        # Clear old layout
        if self.historyButtonContainer.layout():
            while self.historyButtonContainer.layout().count():
                child = self.historyButtonContainer.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

        # Create new layout
        button_layout = QHBoxLayout(self.historyButtonContainer)
        button_layout.setSpacing(15)
        button_layout.setContentsMargins(0, 0, 0, 0)

        # Clear history button (always shown)
        self.clearHistoryButton = PrimaryPushButton(FluentIcon.DELETE, lang.get("clear_history"))
        self.clearHistoryButton.setFixedHeight(40)
        self.clearHistoryButton.clicked.connect(self.clearHistory)
        button_layout.addWidget(self.clearHistoryButton)

        # View history file button (only displayed when there is a file)
        if history_size > 0:
            view_history_btn = PushButton(FluentIcon.VIEW, lang.get("view_history_file"))
            view_history_btn.setFixedHeight(40)
            view_history_btn.clicked.connect(
                lambda: open_directory(os.path.dirname(self.download_history.history_file)))
            button_layout.addWidget(view_history_btn)

        button_layout.addStretch()

    def refreshHistoryInterface(self):
        """Refresh the history interface display"""
        try:
            # Get the latest number of historical records
            history_size = self.download_history.get_history_size()

            # Update count display
            if hasattr(self, 'historyCountLabel'):
                self.historyCountLabel.setText(lang.get("files_recorded", history_size))

            # Update location label
            if hasattr(self, 'historyLocationLabel'):
                if history_size > 0:
                    history_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor",
                                                "extracted_history.json")
                    self.historyLocationLabel.setText(lang.get("history_file_location", history_file))
                    self.historyLocationLabel.show()
                else:
                    self.historyLocationLabel.hide()

            # Update view button show/hide
            if hasattr(self, 'viewHistoryButton'):
                if history_size > 0:
                    self.viewHistoryButton.show()
                else:
                    self.viewHistoryButton.hide()

            # Update overview information
            if hasattr(self, 'updateHistoryOverview'):
                self.updateHistoryOverview(history_size)

        except Exception as e:
            print(f"Error refreshing history interface: {e}")

    def setHistoryStyles(self):
        """Set history interface style"""
        theme = self.config_manager.get("theme", "dark")

        if theme == "light":
            self.historyInterface.setStyleSheet("""
                #historyTitle {
                    color: rgb(0, 0, 0);
                    font-size: 24px;
                    font-weight: bold;
                }
                #historyCount {
                    color: rgb(0, 120, 215);
                    font-size: 20px;
                    font-weight: 600;
                }
            """)
        else:
            self.historyInterface.setStyleSheet("""
                #historyTitle {
                    color: rgb(255, 255, 255);
                    font-size: 24px;
                    font-weight: bold;
                }
                #historyCount {
                    color: rgb(0, 212, 255);
                    font-size: 20px;
                    font-weight: 600;
                }
            """)

    def setupSettingsInterface(self):
        """Settings setting interface"""
        # If CustomThemeColorCard is imported, set the global lang variable
        if CustomThemeColorCard is not None:
            try:
                import src.components.cards.Settings.custom_theme_color_card as custom_theme_color_card
            except ImportError:
                try:
                    import src.components.cards.custom_theme_color_card as custom_theme_color_card
                except ImportError:
                    try:
                        import custom_theme_color_card
                    except ImportError:
                        pass
            if 'custom_theme_color_card' in globals() or 'custom_theme_color_card' in locals():
                custom_theme_color_card.lang = lang
            
        # If VersionCheckCard is imported, set the global lang variable
        if VersionCheckCard is not None:
            try:
                import src.components.cards.Settings.version_check_card as version_check_card
            except ImportError:
                try:
                    import src.components.cards.version_check_card as version_check_card
                except ImportError:
                    try:
                        import version_check_card
                    except ImportError:
                        pass
            if 'version_check_card' in globals() or 'version_check_card' in locals():
                version_check_card.lang = lang

        # Create scroll area
        scroll = ScrollArea(self.settingsInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # Application settings group
        app_group = QWidget()
        app_group_layout = QVBoxLayout(app_group)
        
        # Move the title here, before the Debug mode card
        group_title = TitleLabel(lang.get("app_settings"))
        app_group_layout.addWidget(group_title)
        
        # Debug mode card
        if DebugModeCard is not None:
            try:
                # Set global language variables
                import src.components.cards.Settings.debug_mode_card as debug_mode_card
                debug_mode_card.lang = lang
                
                debug_mode_card = DebugModeCard(
                    parent=self.settingsInterface,
                    lang=lang,
                    config_manager=self.config_manager
                )
                app_group_layout.addWidget(debug_mode_card)
            except Exception as e:
                print(f"Error adding Debug Mode card: {e}")
                if hasattr(self, 'settingsLogHandler'):
                    self.settingsLogHandler.error(f"Error adding Debug Mode card: {e}")

        # Language settings card
        language_card = CardWidget()
        lang_card_widget = QWidget()
        lang_card_layout = QVBoxLayout(lang_card_widget)
        lang_card_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lang_card_layout.setContentsMargins(20, 15, 20, 15)
        lang_card_layout.setSpacing(15)

        # Then add lang_card_widget to language_card
        language_card_layout = QVBoxLayout(language_card)
        language_card_layout.addWidget(lang_card_widget)

        # Current language display
        current_lang_row = QHBoxLayout()
 
        # Add language icon
        current_lang_icon = IconWidget(FluentIcon.LANGUAGE)
        current_lang_icon.setFixedSize(16, 16)
        current_lang_label = BodyLabel(lang.get("current_language"))
        current_lang_value = StrongBodyLabel(lang.get_language_name())
        current_lang_row.addWidget(current_lang_icon)

        current_lang_label = BodyLabel(lang.get("current_language"))
        current_lang_value = StrongBodyLabel(lang.get_language_name())
   
        current_lang_row.addWidget(current_lang_label)
        current_lang_row.addStretch()
        current_lang_row.addWidget(current_lang_value)

        lang_card_layout.addLayout(current_lang_row)

        # Language selection
        lang_select_row = QHBoxLayout()
        lang_select_label = BodyLabel(lang.get("select_language"))
        self.languageCombo = ComboBox()
        self.languageCombo.addItems(["English"])
        self.languageCombo.setCurrentText(lang.get_language_name())
        self.languageCombo.setFixedWidth(150)

        lang_select_row.addWidget(lang_select_label)
        lang_select_row.addStretch()
        lang_select_row.addWidget(self.languageCombo)

        lang_card_layout.addLayout(lang_select_row)

        # Apply language button
        apply_lang_layout = QHBoxLayout()
        self.applyLangButton = PrimaryPushButton(FluentIcon.SAVE, lang.get("save"))
        self.applyLangButton.clicked.connect(self.applyLanguage)
        apply_lang_layout.addStretch()
        apply_lang_layout.addWidget(self.applyLangButton)

        lang_card_layout.addLayout(apply_lang_layout)
        app_group_layout.addWidget(language_card)

        # Appearance settings card
        appearance_card = CardWidget()
        appearance_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)  # Correct
        appearance_card_layout = QVBoxLayout(appearance_card)
        appearance_card_layout.setContentsMargins(20, 15, 20, 15)
        appearance_card_layout.setSpacing(15)

        # theme selection
        theme_row = QHBoxLayout()
        theme_label = BodyLabel(lang.get("theme_settings"))
        self.themeCombo = ComboBox()
        self.themeCombo.addItems([
            lang.get("theme_dark"),
            lang.get("theme_light"),
            lang.get("theme_system")
        ])

        # Set current theme
        current_theme = self.config_manager.get("theme", "dark")
        if current_theme == "dark":
            self.themeCombo.setCurrentIndex(0)
        elif current_theme == "light":
            self.themeCombo.setCurrentIndex(1)
        else:
            self.themeCombo.setCurrentIndex(2)

        self.themeCombo.currentTextChanged.connect(self.onThemeChanged)
        self.themeCombo.setFixedWidth(150)

        theme_row.addWidget(theme_label)
        theme_row.addStretch()
        theme_row.addWidget(self.themeCombo)

        appearance_card_layout.addLayout(theme_row)
        
        # Add a custom theme color card
        if CustomThemeColorCard is not None:
            self.themeColorCard = CustomThemeColorCard(self.config_manager)
            appearance_card_layout.addWidget(self.themeColorCard)
        
        app_group_layout.addWidget(appearance_card)

        # Performance settings card
        performance_card = CardWidget()
        performance_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        perf_card_layout = QVBoxLayout(performance_card)  # Correct: define perf_card_layout
        perf_card_layout.setContentsMargins(20, 15, 20, 15)
        perf_card_layout.setSpacing(15)

        # Default thread number setting
        threads_row = QHBoxLayout()
 
        # Add thread icon
        threads_icon = IconWidget(FluentIcon.SPEED_OFF)
        threads_icon.setFixedSize(16, 16)

   
        threads_label = BodyLabel(lang.get("default_threads"))
        self.defaultThreadsSpinBox = SpinBox()
        self.defaultThreadsSpinBox.setRange(1, 128)
        self.defaultThreadsSpinBox.setValue(
            self.config_manager.get("threads", min(32, multiprocessing.cpu_count() * 2)))
        self.defaultThreadsSpinBox.setFixedWidth(120)
        self.defaultThreadsSpinBox.valueChanged.connect(self.saveThreadsConfig)

 
        threads_row.addWidget(threads_icon)

   
        threads_row.addWidget(threads_label)
        threads_row.addStretch()
        threads_row.addWidget(self.defaultThreadsSpinBox)

        perf_card_layout.addLayout(threads_row)
        app_group_layout.addWidget(performance_card)
        
        # Output directory settings card
        output_card = CardWidget()
        output_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        output_layout = QVBoxLayout(output_card)
        output_layout.setContentsMargins(20, 15, 20, 15)
        output_layout.setSpacing(15)
        
        output_title = StrongBodyLabel(lang.get("output_settings"))
        output_layout.addWidget(output_title)
        
        # Global input path settings
        try:
            # Set global language variables
            import src.components.cards.Settings.global_input_path_card as global_input_path_card
            global_input_path_card.lang = lang
            
            # Directly import the GlobalInputPathCard class
            from src.components.cards.Settings.global_input_path_card import GlobalInputPathCard
            
            # If no global input path is set, the default Roblox path is used
            if not self.config_manager.get("global_input_path", ""):
                default_roblox_dir = get_roblox_default_dir()
                if default_roblox_dir:
                    self.config_manager.set("global_input_path", default_roblox_dir)
                    self.config_manager.save_config()
                    if hasattr(self, 'settingsLogHandler'):
                        self.settingsLogHandler.info(lang.get("default_roblox_path_set", "Default Roblox path set") + f": {default_roblox_dir}")
            
            self.globalInputPathCard = GlobalInputPathCard(self.config_manager)
            # Connect the input path change signal to the update path function
            self.globalInputPathCard.inputPathChanged.connect(self.updateGlobalInputPath)
            # Connect to restore default path signal
            self.globalInputPathCard.restoreDefaultPath.connect(self.restoreDefaultInputPath)
            output_layout.addWidget(self.globalInputPathCard)
        except Exception as e:
            print(f"Error adding global input path card: {e}")
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"Error adding global input path card: {e}")
        
        # Custom output path settings
        custom_output_row = QHBoxLayout()
        custom_output_label = BodyLabel(lang.get("custom_output_dir"))
        custom_output_row.addWidget(custom_output_label)
        custom_output_row.addStretch()
        
        output_layout.addLayout(custom_output_row)
        
        # Output path input box and browse button
        output_path_layout = QHBoxLayout()
        self.customOutputPath = LineEdit()
        self.customOutputPath.setText(self.config_manager.get("custom_output_dir", ""))
        self.customOutputPath.setPlaceholderText(lang.get("output_dir_placeholder"))
        
        browse_output_btn = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse"))
        browse_output_btn.setFixedSize(80, 33)
        browse_output_btn.clicked.connect(self.browseOutputDirectory)
        
        output_path_layout.addWidget(self.customOutputPath)
        output_path_layout.addWidget(browse_output_btn)
        
        output_layout.addLayout(output_path_layout)
        
        # Save log options
        save_logs_row = QHBoxLayout()
        save_logs_label = BodyLabel(lang.get("save_logs"))
        self.saveLogsSwitch = SwitchButton()
        self.saveLogsSwitch.setChecked(self.config_manager.get("save_logs", False))
        self.saveLogsSwitch.checkedChanged.connect(self.toggleSaveLogs)
        
        save_logs_row.addWidget(save_logs_label)
        save_logs_row.addStretch()
        save_logs_row.addWidget(self.saveLogsSwitch)
        
        output_layout.addLayout(save_logs_row)
        
        # Automatically open output directory options
        auto_open_row = QHBoxLayout()
        auto_open_label = BodyLabel(lang.get("auto_open_output_dir"))
        self.autoOpenSwitch = SwitchButton()
        self.autoOpenSwitch.setChecked(self.config_manager.get("auto_open_output_dir", True))
        self.autoOpenSwitch.checkedChanged.connect(self.toggleAutoOpenOutputDir)
        
        auto_open_row.addWidget(auto_open_label)
        auto_open_row.addStretch()
        auto_open_row.addWidget(self.autoOpenSwitch)
        
        output_layout.addLayout(auto_open_row)
        
        # Add output settings card
        app_group_layout.addWidget(output_card)
        
        # Add version detection card
        if VersionCheckCard is not None:
            version_card = CardWidget()
            version_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
            version_card_layout = QVBoxLayout(version_card)
            version_card_layout.setContentsMargins(0, 0, 0, 0)  # Let VersionCheckCard handle padding
            
            # Get the current version number (extracted from comments)
            current_version = VERSION  # Use unified version constants
            
            # Create version detection card
            self.versionCheckCard = VersionCheckCard(self.config_manager, current_version)
            version_card_layout.addWidget(self.versionCheckCard)
            
            # Add version detection card
            app_group_layout.addWidget(version_card)

        # Add FFmpeg status detection card
        if FFmpegStatusCard is not None:
            # Set global language variables
            try:
                import src.components.cards.Settings.ffmpeg_status_card as ffmpeg_status_card
                ffmpeg_status_card.lang = lang
            except ImportError:
                try:
                    import src.components.cards.ffmpeg_status_card as ffmpeg_status_card
                    ffmpeg_status_card.lang = lang
                except ImportError:
                    try:
                        import ffmpeg_status_card
                        ffmpeg_status_card.lang = lang
                    except ImportError:
                        pass
            
            ffmpeg_card = CardWidget()
            ffmpeg_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
            ffmpeg_card_layout = QVBoxLayout(ffmpeg_card)
            ffmpeg_card_layout.setContentsMargins(0, 0, 0, 0)  # Let FFmpegStatusCard handle padding
            
            # Create FFmpeg status card
            self.ffmpegStatusCard = FFmpegStatusCard()
            ffmpeg_card_layout.addWidget(self.ffmpegStatusCard)
            
            # Add FFmpeg status card
            app_group_layout.addWidget(ffmpeg_card)
            
        # Add avatar settings card
        try:
            from src.components.cards.Settings.avatar_setting_card import AvatarSettingCard
            # Set global language variables
            import src.components.cards.Settings.avatar_setting_card as avatar_setting_card
            avatar_setting_card.lang = lang
            
            avatar_card = CardWidget()
            avatar_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
            avatar_card_layout = QVBoxLayout(avatar_card)
            avatar_card_layout.setContentsMargins(0, 0, 0, 0)  # Let AvatarSettingCard handle padding
            
            # Create an avatar settings card
            self.avatarSettingCard = AvatarSettingCard(self.config_manager)
            avatar_card_layout.addWidget(self.avatarSettingCard)
            
            # Add avatar settings card
            app_group_layout.addWidget(avatar_card)
        except Exception as e:
            print(f"Error adding avatar settings card: {e}")

        # Log management card
        if LogControlCard is not None:
            log_control_card = LogControlCard(
                parent=self.settingsInterface,
                lang=lang,
                central_log_handler=CentralLogHandler.getInstance()
            )
            app_group_layout.addWidget(log_control_card)

        content_layout.addWidget(app_group)

        # log area
        log_card = CardWidget()
        log_card.setFixedHeight(250)

        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(20, 10, 20, 15)
        log_layout.setSpacing(10)

        log_title = StrongBodyLabel(lang.get("recent_activity"))
        log_layout.addWidget(log_title)

        self.settingsLogText = TextEdit()
        self.settingsLogText.setReadOnly(True)
        self.settingsLogText.setFixedHeight(170)
        log_layout.addWidget(self.settingsLogText)

        content_layout.addWidget(log_card)

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.settingsInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Create log handler
        self.settingsLogHandler = LogHandler(self.settingsLogText)

    def setupAboutInterface(self):
        """Setting about interface"""
        # Create scroll area
        scroll = ScrollArea(self.aboutInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # About app cards
        about_card = CardWidget()
        about_card.setMaximumHeight(200)  # Add maximum height value
        about_layout = QVBoxLayout(about_card)
        # Application header
        header_layout = QHBoxLayout()

        # Left: icons and basic information
        info_layout = QVBoxLayout()
        info_layout.setSpacing(8)

        app_title = DisplayLabel("Roblox Audio Extractor")
        app_title.setObjectName("aboutTitle")

        version_label = SubtitleLabel(lang.get("about_version"))
        version_label.setObjectName("aboutVersion")

        author_label = BodyLabel(lang.get("about_author"))
        license_label = CaptionLabel(lang.get("about_license"))

        info_layout.addWidget(app_title)
        info_layout.addWidget(version_label)
        info_layout.addSpacing(10)
        info_layout.addWidget(author_label)
        info_layout.addWidget(license_label)

        # Right: application icon
        icon_widget = QWidget()
        icon_widget.setFixedSize(120, 120)
        icon_layout = QVBoxLayout(icon_widget)
        icon_layout.setContentsMargins(0, 0, 0, 0)

        self.about_icon_label = QLabel()
        self.about_icon_label.setAlignment(Qt.AlignCenter)
        self.loadAboutIcon()
        icon_layout.addWidget(self.about_icon_label)

        header_layout.addLayout(info_layout, 2)
        header_layout.addWidget(icon_widget, 1)

        about_layout.addLayout(header_layout)

        # divider
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("QFrame { color: rgba(255, 255, 255, 0.2); }")
        about_layout.addWidget(separator)

        # Application description
        desc_label = BodyLabel(lang.get("about_description"))
        desc_label.setWordWrap(True)
        about_layout.addWidget(desc_label)






        content_layout.addWidget(about_card)

        # Links and support cards
        links_card = CardWidget()
        links_card.setMaximumHeight(180)  # Limit the maximum height to prevent abnormal amplification
        links_layout = QVBoxLayout(links_card)
        links_layout.setContentsMargins(20, 15, 20, 15)
        links_layout.setSpacing(15)

        links_title = StrongBodyLabel(lang.get("links_and_support"))
        links_layout.addWidget(links_title)

        # GitHub link
        github_layout = QHBoxLayout()
        github_btn = HyperlinkButton(
            "https://github.com/bloonkyyrr/Roblox-Cache-Extractor",
            lang.get("github_link")
        )
        github_btn.setIcon(FluentIcon.GITHUB)
        github_layout.addWidget(github_btn)
        github_layout.addStretch()

        links_layout.addLayout(github_layout)

        # technical information
        tech_info = f"""
{lang.get('tech_stack')}: Python 3.x + PyQt5 + PyQt-Fluent-Widgets
{lang.get('purpose')}: Roblox {lang.get('extract_audio')}
{lang.get('license')}: GNU AGPLv3
        """.strip()

        tech_label = CaptionLabel(tech_info)
        links_layout.addWidget(tech_label)

        content_layout.addWidget(links_card)

        # System information card
        system_card = CardWidget()
        system_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)  # Key: Prevent highly abnormal stretching

        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(20, 15, 20, 15)
        system_layout.setSpacing(10)

        system_title = StrongBodyLabel(lang.get("system_info"))
        system_layout.addWidget(system_title)

        # Gather system information
        system_info = f"""
{lang.get('operating_system')}: Windows ({platform.system()} {platform.release()})
{lang.get('python_version')}: {sys.version.split()[0]}
{lang.get('cpu_cores')}: {multiprocessing.cpu_count()}
{lang.get('ffmpeg_status')}: {lang.get('available') if is_ffmpeg_available() else lang.get('not_available')}
        """.strip()

        system_info_label = CaptionLabel(system_info)
        system_layout.addWidget(system_info_label)

        content_layout.addWidget(system_card)

        # Set scroll area
        scroll.setWidget(content_widget)

        # main layout
        main_layout = QVBoxLayout(self.aboutInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Apply styles
        self.setAboutStyles()

    def setAboutStyles(self):
        """Set about page style"""
        theme = self.config_manager.get("theme", "dark")

        if theme == "light":
            self.aboutInterface.setStyleSheet("""
                #aboutTitle {
                    color: rgb(0, 0, 0);
                    font-size: 32px;
                    font-weight: bold;
                }
                #aboutVersion {
                    color: rgb(0, 120, 215);
                    font-size: 18px;
                    font-weight: 600;
                }
            """)
        else:
            self.aboutInterface.setStyleSheet("""
                #aboutTitle {
                    color: rgb(255, 255, 255);
                    font-size: 32px;
                    font-weight: bold;
                }
                #aboutVersion {
                    color: rgb(0, 212, 255);
                    font-size: 18px;
                    font-weight: 600;
                }
            """)

    def loadAboutIcon(self):
        """Load about page icon"""
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                pixmap = QPixmap(icon_path)
                scaled_pixmap = pixmap.scaled(
                    100, 100,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.about_icon_label.setPixmap(scaled_pixmap)
            else:
                # Use default icon
                self.about_icon_label.setText("♪")
                font = QFont()
                font.setPointSize(64)
                self.about_icon_label.setFont(font)
                self.about_icon_label.setAlignment(Qt.AlignCenter)
        except Exception as e:
            print(f"Failed to load About page icon: {e}")

    def add_welcome_message(self):
        """Add welcome message to homepage log"""
        log = LogHandler(self.homeLogText)
        log.info(lang.get('welcome_message'))
        log.info(lang.get('about_version'))
        log.info(f"{lang.get('default_dir')}: {self.default_dir}")
        log.success(lang.get("ui_upgraded"))
        log.info(lang.get("config_file_location", self.config_manager.config_file))
    def browseDirectory(self):
        """Browse Directory Dialog"""
        directory = QFileDialog.getExistingDirectory(self, lang.get("directory"), self.dirInput.text())
        if directory:
            self.dirInput.setText(directory)
            self.config_manager.set("last_directory", directory)

    def browseCacheAssetDirectory(self, page_key):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        directory = QFileDialog.getExistingDirectory(
            self, lang.get("directory"), ui["input"].text()
        )
        if directory:
            ui["input"].setText(directory)

    def updateCacheAssetOutputHint(self, page_key, input_directory):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            output_dir = os.path.join(os.path.abspath(custom_output_dir), "CacheAssets")
        else:
            output_dir = os.path.join(os.path.abspath(input_directory or "."), "extracted_assets")
        ui["output_hint"].setText(lang.get("asset_output_directory", output_dir))

    def startCacheAssetExtraction(self, page_key):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        if any(worker.isRunning() for worker in self.asset_extraction_workers.values()):
            ui["log"].warning(lang.get("task_running"))
            return

        global_input_path = self.config_manager.get("global_input_path", "")
        selected_dir = global_input_path or ui["input"].text().strip()
        if global_input_path and ui["input"].text() != global_input_path:
            ui["input"].setText(global_input_path)
        self.updateCacheAssetOutputHint(page_key, selected_dir)
        if not os.path.isdir(selected_dir):
            message = lang.get("dir_not_exist", selected_dir)
            ui["log"].error(message)
            InfoBar.error(
                title=lang.get("task_failed"),
                content=message,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self,
            )
            return

        worker = CacheAssetExtractionWorker(
            selected_dir,
            self.config_manager.get("custom_output_dir", ""),
            ui["categories"],
            lang,
            ui["convert_ktx2_to_png"].isChecked()
            if ui.get("convert_ktx2_to_png") is not None else False,
        )
        self.asset_extraction_workers[page_key] = worker
        worker.progressUpdated.connect(
            lambda current, total, key=page_key: self.updateCacheAssetProgress(key, current, total)
        )
        worker.finished.connect(
            lambda result, key=page_key: self.cacheAssetExtractionFinished(key, result)
        )
        worker.logMessage.connect(
            lambda message, kind, key=page_key: self.handleCacheAssetLog(key, message, kind)
        )
        ui["start"].hide()
        ui["cancel"].show()
        ui["progress"].setValue(0)
        ui["progress_label"].setText(lang.get("processing"))
        worker.start()

    def cancelCacheAssetExtraction(self, page_key):
        worker = self.asset_extraction_workers.get(page_key)
        if worker and worker.isRunning():
            worker.cancel()
            self.asset_extraction_ui[page_key]["log"].warning(lang.get("canceled_by_user"))

    def updateCacheAssetProgress(self, page_key, current, total):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        progress = min(100, int((current / total) * 100)) if total else 0
        ui["progress"].setValue(progress)
        ui["progress_label"].setText(lang.get("asset_progress", current, total))

    def handleCacheAssetLog(self, page_key, message, msg_type="info"):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        if msg_type == "success":
            ui["log"].success(message)
        elif msg_type == "warning":
            ui["log"].warning(message)
        elif msg_type == "error":
            ui["log"].error(message)
        else:
            ui["log"].info(message)

    def cacheAssetExtractionFinished(self, page_key, result):
        ui = self.asset_extraction_ui.get(page_key)
        if not ui:
            return
        ui["cancel"].hide()
        ui["start"].show()
        ui["progress"].setValue(0)
        ui["progress_label"].setText(lang.get("ready"))
        if not result.get("success", False):
            error = result.get("error", "Unknown error")
            ui["log"].error(error)
            return

        processed = result.get("processed", 0)
        found = result.get("found", 0)
        errors = result.get("errors", 0)
        output_dir = result.get("output_dir", "")
        if processed:
            ui["log"].success(lang.get("asset_extraction_complete", processed, output_dir))
            if self.config_manager.get("auto_open_output_dir", True) and os.path.isdir(output_dir):
                open_directory(output_dir)
        if errors:
            ui["log"].warning(lang.get("asset_copy_errors", errors))
        if not found and not result.get("cancelled", False):
            ui["log"].warning(lang.get("asset_no_files_found"))
        elif result.get("cancelled", False):
            ui["log"].warning(lang.get("canceled_by_user"))

    def browseMeshDirectory(self):
        """Choose the cache folder to scan for Roblox meshes."""
        directory = QFileDialog.getExistingDirectory(
            self, lang.get("directory"), self.meshDirInput.text()
        )
        if directory:
            self.meshDirInput.setText(directory)

    def updateMeshOutputHint(self, input_directory):
        """Keep the displayed mesh output path in sync with the chosen cache."""
        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            output_dir = os.path.join(os.path.abspath(custom_output_dir), "Meshes")
        else:
            output_dir = os.path.join(os.path.abspath(input_directory or "."), "extracted_meshes")
        if hasattr(self, "meshOutputHint"):
            self.meshOutputHint.setText(lang.get("mesh_output_directory", output_dir))

    def startMeshExtraction(self):
        """Start scanning the selected cache directory for mesh files."""
        global_input_path = self.config_manager.get("global_input_path", "")
        selected_dir = global_input_path if global_input_path else self.meshDirInput.text().strip()
        if global_input_path and self.meshDirInput.text() != global_input_path:
            self.meshDirInput.setText(global_input_path)
        self.updateMeshOutputHint(selected_dir)

        if not os.path.isdir(selected_dir):
            self.meshLogHandler.error(f"{lang.get('directory')}: {selected_dir}")
            InfoBar.error(
                title=lang.get("task_failed"),
                content=lang.get("dir_not_exist", selected_dir),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self,
            )
            return

        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        self.mesh_extraction_worker = MeshExtractionWorker(selected_dir, custom_output_dir)
        self.mesh_extraction_worker.progressUpdated.connect(self.updateMeshExtractionProgress)
        self.mesh_extraction_worker.finished.connect(self.meshExtractionFinished)
        self.mesh_extraction_worker.logMessage.connect(self.handleMeshExtractionLog)

        self.meshExtractButton.hide()
        self.meshCancelButton.show()
        self.meshProgressBar.setValue(0)
        self.meshProgressLabel.setText(lang.get("processing"))
        self.mesh_extraction_worker.start()

    def cancelMeshExtraction(self):
        if self.mesh_extraction_worker and self.mesh_extraction_worker.isRunning():
            self.mesh_extraction_worker.cancel()
            self.meshLogHandler.warning(lang.get("canceled_by_user"))

    def updateMeshExtractionProgress(self, current, total):
        progress = min(100, int((current / total) * 100)) if total else 0
        self.meshProgressBar.setValue(progress)
        self.meshProgressLabel.setText(lang.get("mesh_progress", current, total))

    def meshExtractionFinished(self, result):
        self.meshCancelButton.hide()
        self.meshExtractButton.show()
        self.meshProgressBar.setValue(0)
        self.meshProgressLabel.setText(lang.get("ready"))

        if not result.get("success", False):
            error = result.get("error", "Unknown error")
            self.meshLogHandler.error(error)
            InfoBar.error(
                title=lang.get("task_failed"),
                content=error,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self,
            )
            return

        processed = result.get("processed", 0)
        found = result.get("found", 0)
        errors = result.get("errors", 0)
        output_dir = result.get("output_dir", "")
        if processed:
            self.meshLogHandler.success(lang.get("mesh_extraction_complete", processed, output_dir))
            if self.config_manager.get("auto_open_output_dir", True) and os.path.isdir(output_dir):
                open_directory(output_dir)
        if errors:
            self.meshLogHandler.warning(lang.get("mesh_copy_errors", errors))
        if not found and not result.get("cancelled", False):
            self.meshLogHandler.warning(lang.get("mesh_no_files_found"))
        elif result.get("cancelled", False):
            self.meshLogHandler.warning(lang.get("canceled_by_user"))

    def updateClassificationInfo(self):
        """Update classification information labels"""
        if self.durationRadio.isChecked():
            self.classInfoLabel.setText(lang.get("info_duration_categories"))
        else:
            self.classInfoLabel.setText(lang.get("info_size_categories"))

    def onThemeChanged(self, theme_name):
        """Theme change event handling"""
        try:
            # Save theme settings to configuration file
            if theme_name == lang.get("theme_dark"):
                theme_value = "dark"
                self.config_manager.set("theme", theme_value)
                # Update central log processor theme settings
                CentralLogHandler.getInstance().set_theme(theme_value)
            elif theme_name == lang.get("theme_light"):
                theme_value = "light"
                self.config_manager.set("theme", theme_value)
                # Update central log processor theme settings
                CentralLogHandler.getInstance().set_theme(theme_value)
            else:
                theme_value = "auto"
                self.config_manager.set("theme", theme_value)
                # For automatic mode, set to auto
                CentralLogHandler.getInstance().set_theme(theme_value)
                
            # Use lazy calling to apply themes to avoid modifying the dictionary during dictionary iteration
            QTimer.singleShot(10, lambda: self._applyThemeChange(theme_value, theme_name))
        except Exception as e:
            print(f"Theme switch error: {e}")
            # Logging theme change errors
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"Theme switch error: {e}")
    
    
    def _applyThemeChange(self, theme_value, theme_name):
        """Apply theme changes securely"""
        try:
            # Apply theme
            if theme_value == "dark":
                setTheme(Theme.DARK)
            elif theme_value == "light":
                setTheme(Theme.LIGHT)
            else:
                setTheme(Theme.AUTO)
                
            # Reapply all interface styles
            self.updateAllStyles()
            
            # Log topic changes
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.success(lang.get("theme_changed", theme_name))
        except Exception as e:
            print(f"Error applying theme change: {e}")
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"Error applying theme change: {e}")

    def updateAllStyles(self):
        """Update the styles of all interfaces to match the current theme"""
        try:
            theme = self.config_manager.get("theme", "dark")

            # Set main window background
            if theme == "light":
                main_bg = "rgb(243, 243, 243)"
                text_color = "rgb(0, 0, 0)"
                subtitle_color = "rgba(0, 0, 0, 0.7)"
                accent_color = "rgb(0, 120, 215)"
            else:
                main_bg = "rgb(32, 32, 32)"
                text_color = "rgb(255, 255, 255)"
                subtitle_color = "rgba(255, 255, 255, 0.8)"
                accent_color = "rgb(0, 212, 255)"

            # Apply main window style
            self.setStyleSheet(f"""
                FluentWindow {{
                    background-color: {main_bg};
                }}
                QWidget {{
                    background-color: transparent;
                }}
                QScrollArea {{
                    background-color: transparent;
                    border: none;
                }}
                QScrollArea > QWidget > QWidget {{
                    background-color: transparent;
                }}
            """)

            # Update homepage style
            if hasattr(self, 'homeInterface'):
                self.setHomeStyles()

            # Update clear cache interface style
            if hasattr(self, 'clearCacheInterface'):
                self.setCacheStyles()

            # Update history interface style
            if hasattr(self, 'historyInterface'):
                self.setHistoryStyles()

            # Update about interface style
            if hasattr(self, 'aboutInterface'):
                self.setAboutStyles()

        except Exception as e:
            print(f"Error updating styles: {e}")

    def saveThreadsConfig(self, value):
        """Save thread number configuration"""
        self.config_manager.set("threads", value)
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("saved", f"{lang.get('default_threads')}: {value}"))

    def startExtraction(self):
        """Start extracting audio"""
        # Get the global input path (if set)
        global_input_path = self.config_manager.get("global_input_path", "")
        
        # Get the directory selected by the user
        selected_dir = global_input_path if global_input_path else self.dirInput.text()
        
        # If a global input path is used, update the display of the input box
        if global_input_path and self.dirInput.text() != global_input_path:
            self.dirInput.setText(global_input_path)
            self.extractLogHandler.info(lang.get("using_global_input_path", "Use global input path") + f": {global_input_path}")

        # Check if directory exists
        if not os.path.exists(selected_dir):
            result = MessageBox(
                lang.get("create_dir_prompt"),
                lang.get("dir_not_exist", selected_dir),
                self
            )

            if result.exec():
                try:
                    os.makedirs(selected_dir, exist_ok=True)
                    self.extractLogHandler.success(lang.get("dir_created", selected_dir))
                except Exception as e:
                    self.extractLogHandler.error(lang.get("dir_create_failed", str(e)))
                    return
            else:
                self.extractLogHandler.warning(lang.get("operation_cancelled"))
                return

        # Get the number of threads
        try:
            num_threads = self.threadsSpinBox.value()
            if num_threads < 1:
                self.extractLogHandler.warning(lang.get("threads_min_error"))
                num_threads = min(32, multiprocessing.cpu_count() * 2)
                self.threadsSpinBox.setValue(num_threads)

            if num_threads > 64:
                result = MessageBox(
                    lang.get("confirm_high_threads"),
                    lang.get("threads_high_warning"),
                    self
                )

                if not result.exec():
                    num_threads = min(32, multiprocessing.cpu_count() * 2)
                    self.threadsSpinBox.setValue(num_threads)
                    self.extractLogHandler.info(lang.get("threads_adjusted", num_threads))
        except ValueError:
            self.extractLogHandler.warning(lang.get("input_invalid"))
            num_threads = min(32, multiprocessing.cpu_count() * 2)
            self.threadsSpinBox.setValue(num_threads)

        # Get classification method
        classification_method = ClassificationMethod.DURATION if self.durationRadio.isChecked() else ClassificationMethod.SIZE

        # If duration category is selected but there is no ffmpeg, a warning is displayed
        if classification_method == ClassificationMethod.DURATION and not is_ffmpeg_available():
            result = MessageBox(
                lang.get("confirm"),
                lang.get("ffmpeg_not_installed"),
                self
            )

            if not result.exec():
                self.extractLogHandler.warning(lang.get("operation_cancelled"))
                return

        # Get custom output directory
        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        
        # Create and start the extraction thread
        self.extraction_worker = ExtractionWorker(
            selected_dir,
            num_threads,
            self.download_history,
            classification_method,
            custom_output_dir  # Pass custom output directory parameters
        )

        # Connect signal
        self.extraction_worker.progressUpdated.connect(self.updateExtractionProgress)
        self.extraction_worker.finished.connect(self.extractionFinished)
        self.extraction_worker.logMessage.connect(self.handleExtractionLog)

        # Update UI state
        self.extractButton.hide()
        self.cancelButton.show()
        self.progressBar.setValue(0)
        self.progressLabel.setText(lang.get("processing"))

        # Create a task status reminder
        self.extractionStateTooltip = StateToolTip(
            lang.get("task_running"),
            lang.get("processing"),
            self
        )
        self.extractionStateTooltip.show()

        # Start thread
        self.extraction_worker.start()
    def cancelExtraction(self):
        """Cancel extraction operation"""
        if self.extraction_worker and self.extraction_worker.isRunning():
            self.extraction_worker.cancel()

            # update status
            if hasattr(self, 'extractionStateTooltip'):
                self.extractionStateTooltip.setContent(lang.get("task_canceled"))
                self.extractionStateTooltip.setState(True)
                # Close status prompt after 2 seconds
                QTimer.singleShot(2000, self.extractionStateTooltip.close)

            # Restore UI
            self.cancelButton.hide()
            self.extractButton.show()

            # Reset progress bar
            self.progressBar.setValue(0)
            self.progressLabel.setText(lang.get("ready"))

            self.handleExtractionLog(lang.get("canceled_by_user"), "warning")

    def updateExtractionProgress(self, current, total, elapsed, speed):
        """Update extraction progress"""
        # Calculate progress percentage
        progress = min(100, int((current / total) * 100)) if total > 0 else 0

        # Calculate remaining time
        remaining = (total - current) / speed if speed > 0 else 0
        remaining_str = f"{int(remaining // 60)}m {int(remaining % 60)}s"

        # Build status text
        status_text = f"{progress}% - {current}/{total} | {speed:.1f} files/s"

        # Update UI
        self.progressBar.setValue(progress)
        self.progressLabel.setText(status_text)
        # Update status prompt
        if hasattr(self, 'extractionStateTooltip'):
            self.extractionStateTooltip.setContent(status_text)

    def extractionFinished(self, result):
        """Extraction completed processing"""
        # Restore UI state
        self.cancelButton.hide()
        self.extractButton.show()

        # Reset progress bar to 0 instead of 100
        self.progressBar.setValue(0)
        self.progressLabel.setText(lang.get("ready"))

        if result.get("success", False):
            # Show extraction results
            if "processed" in result and result["processed"] > 0:
                self.extractLogHandler.success(lang.get("extraction_complete"))
                self.extractLogHandler.info(lang.get("processed", result['processed']))
                self.extractLogHandler.info(lang.get("skipped_duplicates", result.get('duplicates', 0)))
                self.extractLogHandler.info(lang.get("skipped_already_processed", result.get('already_processed', 0)))
                self.extractLogHandler.info(lang.get("errors", result.get('errors', 0)))
                self.extractLogHandler.info(lang.get("time_spent", result.get('duration', 0)))
                self.extractLogHandler.info(lang.get("files_per_sec", result.get('files_per_second', 0)))
                self.extractLogHandler.info(lang.get("output_dir", result.get('output_dir', '')))

                # Output directory
                final_dir = result.get("output_dir", "")
                # Audio output folder path
                audio_dir = os.path.join(final_dir, "Audio")

                # Determine whether to automatically open the directory based on settings
                if final_dir and os.path.exists(final_dir) and self.config_manager.get("auto_open_output_dir", True):
                    # Open the Audio folder first, if it exists
                    if os.path.exists(audio_dir):
                        open_success = open_directory(audio_dir)
                        if open_success:
                            self.extractLogHandler.info(lang.get("opening_output_dir", "Audio total folder"))
                        else:
                            self.extractLogHandler.info(lang.get("manual_navigate", audio_dir))
                    else:
                        # If the Audio folder does not exist, open the root output directory
                        open_success = open_directory(final_dir)
                        if open_success:
                            self.extractLogHandler.info(lang.get("opening_output_dir", lang.get("ogg_category")))
                        else:
                            self.extractLogHandler.info(lang.get("manual_navigate", final_dir))

                # Update status prompt
                if hasattr(self, 'extractionStateTooltip'):
                    self.extractionStateTooltip.setContent(lang.get("extraction_complete"))
                    self.extractionStateTooltip.setState(True)
                    # Close status prompt after 2 seconds
                    QTimer.singleShot(2000, self.extractionStateTooltip.close)

                # Show completion message
                InfoBar.success(
                    title=lang.get("task_completed"),
                    content=lang.get("extraction_complete"),
                    orient=Qt.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )

                # Refresh the history interface to display the latest number of files
                self.refreshHistoryInterface()
            else:
                self.extractLogHandler.warning(lang.get("no_files_processed"))

                # Update status prompt
                if hasattr(self, 'extractionStateTooltip'):
                    self.extractionStateTooltip.setContent(lang.get("no_files_processed"))
                    self.extractionStateTooltip.setState(True)
                    # Close status prompt after 2 seconds
                    QTimer.singleShot(2000, self.extractionStateTooltip.close)
        else:
            # Show error
            self.extractLogHandler.error(lang.get("error_occurred", result.get('error', '')))

            # Update status prompt
            if hasattr(self, 'extractionStateTooltip'):
                self.extractionStateTooltip.setContent(lang.get("task_failed"))
                self.extractionStateTooltip.setState(False)
                # Close status prompt after 2 seconds
                QTimer.singleShot(2000, self.extractionStateTooltip.close)

            # Show error message
            InfoBar.error(
                title=lang.get("task_failed"),
                content=result.get('error', lang.get('error_occurred', '')),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self
            )

    def handleMeshExtractionLog(self, message, msg_type="info"):
        """Display cache mesh worker messages."""
        if msg_type == "info":
            self.meshLogHandler.info(message)
        elif msg_type == "success":
            self.meshLogHandler.success(message)
        elif msg_type == "warning":
            self.meshLogHandler.warning(message)
        elif msg_type == "error":
            self.meshLogHandler.error(message)

    def handleExtractionLog(self, message, msg_type="info"):
        """Handle log messages during extraction"""
        if msg_type == "info":
            self.extractLogHandler.info(message)
        elif msg_type == "success":
            self.extractLogHandler.success(message)
        elif msg_type == "warning":
            self.extractLogHandler.warning(message)
        elif msg_type == "error":
            self.extractLogHandler.error(message)

    def clearAudioCache(self):
        """Clear audio cache"""
        # Confirmation dialog
        result = MessageBox(
            lang.get("clear_cache"),
            lang.get("confirm_clear_cache"),
            self
        )

        if not result.exec():
            self.cacheLogHandler.info(lang.get("operation_cancelled"))
            return

        # Create and start cache cleaning thread
        self.cache_clear_worker = CacheClearWorker(self.default_dir)

        # Connect signal
        self.cache_clear_worker.progressUpdated.connect(self.updateCacheProgress)
        self.cache_clear_worker.finished.connect(self.cacheClearFinished)

        # Update UI state
        self.clearCacheButton.hide()
        self.cancelClearButton.show()
        self.cacheProgressBar.setValue(0)
        self.cacheProgressLabel.setText(lang.get("processing"))

        # Create a task status reminder
        self.cacheStateTooltip = StateToolTip(
            lang.get("task_running"),
            lang.get("processing"),
            self
        )
        self.cacheStateTooltip.show()

        # Start thread
        self.cache_clear_worker.start()

    def cancelClearCache(self):
        """Cancel cache cleaning operation"""
        if self.cache_clear_worker and self.cache_clear_worker.isRunning():
            self.cache_clear_worker.cancel()

            # update status
            if hasattr(self, 'cacheStateTooltip'):
                self.cacheStateTooltip.setContent(lang.get("task_canceled"))
                self.cacheStateTooltip.setState(True)
                # Close status prompt after 2 seconds
                QTimer.singleShot(2000, self.cacheStateTooltip.close)

            # Restore UI
            self.cancelClearButton.hide()
            self.clearCacheButton.show()

            # Reset progress bar
            self.cacheProgressBar.setValue(0)
            self.cacheProgressLabel.setText(lang.get("ready"))

            self.cacheLogHandler.warning(lang.get("canceled_by_user"))

    def updateCacheProgress(self, current, total):
        """Update cache cleaning progress"""
        # Calculate progress percentage
        progress = min(100, int((current / total) * 100)) if total > 0 else 0

        # Build status text
        status_text = f"{progress}% - {current}/{total}"

        # Update UI
        self.cacheProgressBar.setValue(progress)
        self.cacheProgressLabel.setText(status_text)

        # Update status prompt
        if hasattr(self, 'cacheStateTooltip'):
            self.cacheStateTooltip.setContent(status_text)

    def cacheClearFinished(self, success, cleared_files, total_files, error_msg):
        """Cache cleaning completed"""
        # Restore UI state
        self.cancelClearButton.hide()
        self.clearCacheButton.show()

        # Reset progress bar to 0 instead of 100
        self.cacheProgressBar.setValue(0)
        self.cacheProgressLabel.setText(lang.get("ready"))

        if success:
            if cleared_files > 0:
                self.cacheLogHandler.success(lang.get("cache_cleared", cleared_files, total_files))

                # Update status prompt
                if hasattr(self, 'cacheStateTooltip'):
                    self.cacheStateTooltip.setContent(lang.get("cache_cleared", cleared_files, total_files))
                    self.cacheStateTooltip.setState(True)
                    # Close status prompt after 2 seconds
                    QTimer.singleShot(2000, self.cacheStateTooltip.close)

                # Show completion message
                InfoBar.success(
                    title=lang.get("task_completed"),
                    content=lang.get('cache_cleared', cleared_files, total_files),
                    orient=Qt.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )
            else:
                self.cacheLogHandler.warning(lang.get("no_cache_found"))

                # Update status prompt
                if hasattr(self, 'cacheStateTooltip'):
                    self.cacheStateTooltip.setContent(lang.get("no_cache_found"))
                    self.cacheStateTooltip.setState(True)
                    # Close status prompt after 2 seconds
                    QTimer.singleShot(2000, self.cacheStateTooltip.close)
        else:
            # Show error
            self.cacheLogHandler.error(lang.get("clear_cache_failed", error_msg))

            # Update status prompt
            if hasattr(self, 'cacheStateTooltip'):
                self.cacheStateTooltip.setContent(lang.get("task_failed"))
                self.cacheStateTooltip.setState(False)
                # Close status prompt after 2 seconds
                QTimer.singleShot(2000, self.cacheStateTooltip.close)

            # Show error message
            InfoBar.error(
                title=lang.get("task_failed"),
                content=lang.get('clear_cache_failed', error_msg),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self
            )

    def clearHistory(self):
        """Clear extraction history"""
        # Confirmation dialog
        result = MessageBox(
            lang.get("clear_history"),
            lang.get("confirm_clear_history"),
            self
        )

        if not result.exec():
            self.historyLogHandler.info(lang.get("operation_cancelled"))
            return
            
        try:
            # clear history
            self.download_history.clear_history()

            # Delay refreshing the interface to avoid problems caused by immediately updating the UI
            QTimer.singleShot(100, self.refreshHistoryInterfaceAfterClear)

            # Show success message
            if hasattr(self, 'historyLogHandler'):
                self.historyLogHandler.success(lang.get("history_cleared"))

            # Delay display of notifications to avoid blocking
            QTimer.singleShot(200, lambda: InfoBar.success(
                title=lang.get("task_completed"),
                content=lang.get('history_cleared'),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            ))
        except Exception as e:
            # Show error message
            if hasattr(self, 'historyLogHandler'):
                self.historyLogHandler.error(lang.get("error_occurred", str(e)))
            traceback.print_exc()

            # Delay display of error notifications
            QTimer.singleShot(200, lambda: InfoBar.error(
                title=lang.get("task_failed"),
                content=lang.get('error_occurred', str(e)),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self
            ))

    def refreshHistoryInterfaceAfterClear(self):
        """Refresh the interface after clearing history"""
        try:
            # Reload historical data
            self.download_history.load_history()
            # Refresh interface
            self.refreshHistoryInterface()
        except Exception as e:
            print(f"Error refreshing after clear: {e}")

    def applyLanguage(self):
        """Apply the language setting. The application uses English only."""
        lang.save_language_setting("en")

        # Log the saved setting.
        self.settingsLogHandler.success(lang.get("language_saved"))

    def setResponsiveContentWidget(self, scroll_area):
        """Apply responsive layout settings to content containers within the scroll area to prevent abnormal card spacing"""
        if not scroll_area or not isinstance(scroll_area, ScrollArea):
            return
            
        content_widget = scroll_area.widget()
        if not content_widget:
            return
            
        # Set the vertical size policy to the minimum value to prevent unnecessary expansion in the vertical direction
        content_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)
        
        # Make sure the layout is set to top alignment
        if content_widget.layout():
            content_widget.layout().setAlignment(Qt.AlignTop)
            
            # Make sure there are flex items at the end of the layout
            if isinstance(content_widget.layout(), QVBoxLayout):
                has_stretch = False
                for i in range(content_widget.layout().count()):
                    item = content_widget.layout().itemAt(i)
                    if item and item.spacerItem():
                        has_stretch = True
                        break
                        
                if not has_stretch:
                    content_widget.layout().addStretch()

    def applyResponsiveLayoutToAllInterfaces(self):
        """Apply responsive layout to all interface pages"""
        # Handle every interface
        for interface in [self.homeInterface, self.extractInterface, self.clearCacheInterface, 
                        self.historyInterface, self.settingsInterface, self.aboutInterface]:
            if not interface or not interface.layout():
                continue
                
            # Find ScrollArea in every interface
            for i in range(interface.layout().count()):
                item = interface.layout().itemAt(i)
                if item and item.widget() and isinstance(item.widget(), ScrollArea):
                    # Apply responsive layout
                    self.setResponsiveContentWidget(item.widget())

    def browseOutputDirectory(self):
        """Browse Output Directory Dialog Box"""
        directory = QFileDialog.getExistingDirectory(self, lang.get("directory"), self.customOutputPath.text())
        if directory:
            self.customOutputPath.setText(directory)
            self.config_manager.set("custom_output_dir", directory)

    def toggleSaveLogs(self):
        """Toggle save log option"""
        self.config_manager.set("save_logs", self.saveLogsSwitch.isChecked())
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("log_save_option_toggled"))

    def toggleAutoOpenOutputDir(self):
        """Toggle automatically open output directory option"""
        self.config_manager.set("auto_open_output_dir", self.autoOpenSwitch.isChecked())
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("auto_open_toggled"))

    def updateGlobalInputPath(self, path):
        """Update global input path"""
        self.config_manager.set("global_input_path", path)
        
        # Update all places that need to use this path
        
        # Update the input path box of the extraction interface
        if hasattr(self, 'dirInput') and self.dirInput:
            self.dirInput.setText(path)
        if hasattr(self, 'meshDirInput') and self.meshDirInput:
            self.meshDirInput.setText(path)
        for asset_ui in getattr(self, "asset_extraction_ui", {}).values():
            asset_ui["input"].setText(path)
            
        # Show success message
        if hasattr(self, 'settingsLogHandler') and self.settingsLogHandler:
            self.settingsLogHandler.success(f"Global input path updated: {path}")
            
        # Save configuration
        self.config_manager.save_config()

    def restoreDefaultInputPath(self):
        """Restore default input path"""
        # Get default Roblox path
        default_roblox_dir = get_roblox_default_dir()
        if default_roblox_dir:
            # Update global input path
            self.config_manager.set("global_input_path", default_roblox_dir)
            self.config_manager.save_config()
            
            # Update input box display
            if hasattr(self, 'globalInputPathCard') and hasattr(self.globalInputPathCard, 'inputPathEdit'):
                self.globalInputPathCard.inputPathEdit.setText(default_roblox_dir)
            
            # Call update path function
            self.updateGlobalInputPath(default_roblox_dir)
            
            # Show success message
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.success(lang.get("default_path_restored") + f": {default_roblox_dir}")


class RbxmMeshExportWorker(QThread):
    """Mesh export worker thread"""
    progressUpdated = pyqtSignal(int, int)  # Progress update signal (current progress, total)
    finished = pyqtSignal(dict)  # completion signal(result dictionary)
    logMessage = pyqtSignal(str, str)  # log message signal(message, type)

    MODEL_EXTENSIONS = (".rbxm", ".rbxmx", ".rbxl")

    def __init__(self, source_path, output_dir, export_rbxm=True, export_obj=False, export_fbx=False):
        super().__init__()
        self.source_path = source_path
        self.output_dir = output_dir
        self.export_rbxm = export_rbxm
        self.export_obj = export_obj
        self.export_fbx = export_fbx
        self.is_cancelled = False

    def cancel(self):
        """Cancel export"""
        self.is_cancelled = True

    def collect_files(self):
        """Collect model files to be exported"""
        if os.path.isfile(self.source_path):
            return [self.source_path]

        found = []
        for root, _dirs, files in os.walk(self.source_path):
            for name in sorted(files):
                if name.lower().endswith(self.MODEL_EXTENSIONS):
                    found.append(os.path.join(root, name))
        return found

    def run(self):
        """Running thread: Export model to RBXM/OBJ/FBX"""
        try:
            from src.core import rbxm_mesh
        except Exception as e:
            self.logMessage.emit(lang.get("error_occurred", str(e)), "error")
            self.finished.emit({"success": False, "error": str(e)})
            return

        try:
            files = self.collect_files()
            total = len(files)

            if not total:
                self.logMessage.emit(lang.get("no_rbxm_files"), "warning")
                self.finished.emit({
                    "success": True,
                    "total": 0,
                    "exported": 0,
                    "errors": 0,
                    "output_dir": self.output_dir
                })
                return

            exported = 0
            errors = 0

            for index, path in enumerate(files, start=1):
                if self.is_cancelled:
                    break

                self.logMessage.emit(lang.get("mesh_processing_file", os.path.basename(path)), "info")
                try:
                    result = rbxm_mesh.export_model(
                        path,
                        self.output_dir,
                        self.export_rbxm,
                        self.export_obj,
                        self.export_fbx
                    )
                    for note in result.get("notes", []):
                        self.logMessage.emit(note, "warning")
                    written_names = ", ".join(os.path.basename(f) for f in result.get("files", []))
                    self.logMessage.emit(
                        lang.get("mesh_files_written", written_names, result.get("parts", 0), result.get("triangles", 0)),
                        "success"
                    )
                    exported += 1
                except Exception as e:
                    errors += 1
                    self.logMessage.emit(lang.get("mesh_export_failed", os.path.basename(path), str(e)), "error")

                self.progressUpdated.emit(index, total)

            self.finished.emit({
                "success": True,
                "total": total,
                "exported": exported,
                "errors": errors,
                "output_dir": self.output_dir
            })

        except Exception as e:
            self.logMessage.emit(lang.get("error_occurred", str(e)), "error")
            traceback.print_exc()
            self.finished.emit({"success": False, "error": str(e)})


def main():
    """Main function - program entry point, using the GUI interface"""
    try:
        # Check and clean the restart flag file
        restart_flag_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "restart_flag.txt")
        is_restart = False
        if os.path.exists(restart_flag_file):
            is_restart = True
            try:
                os.remove(restart_flag_file)
            except Exception as e:
                print(f"Failed to delete restart flag file: {e}")
                
        # If restarting, wait a while to ensure that the previous process exits completely.
        if is_restart:
            time.sleep(0.5)  # Wait an additional 0.5 seconds

        # Set high DPI scaling
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)

        # Make sure the directories and resources in the application exist
        app_data_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        os.makedirs(app_data_dir, exist_ok=True)
        
        # Clean up old restart scripts that may exist
        for old_script in ["restart.bat", "restart.vbs"]:
            old_script_path = os.path.join(app_data_dir, old_script)
            if os.path.exists(old_script_path):
                try:
                    os.remove(old_script_path)
                except Exception:
                    pass
        
        icon_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "res", "icons")
        os.makedirs(icon_dir, exist_ok=True)

        # Create application instance
        app = QApplication(sys.argv)

        # Set application information
        app.setApplicationName("Roblox Audio Extractor")
        app.setApplicationDisplayName("Roblox Audio Extractor")
        app.setApplicationVersion(VERSION)
        app.setOrganizationName("bloonkyyrr")

        # Set app icon
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                app.setWindowIcon(QIcon(icon_path))
        except Exception as e:
            print(f"Failed to set application icon: {e}")

        # Create main window instance
        main_window = MainWindow()

        # Show splash screen (optional)
        try:
            splash_icon = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(splash_icon):
                splash = SplashScreen(QIcon(splash_icon), main_window)
                splash.setIconSize(QSize(150, 150))
                splash.raise_()

                # Show splash screen and then close after 2 seconds
                QTimer.singleShot(1000, splash.finish)
        except Exception as e:
            print(f"Failed to show splash screen: {e}")

        # Show main window
        main_window.show()

        # Run application
        return app.exec_()
    except Exception as e:
        logger.error(f"Program error: {e}")
        traceback.print_exc()
        
        # Save crash log
        try:
            CentralLogHandler.getInstance().save_crash_log(str(e), traceback.format_exc())
        except Exception as log_e:
            print(f"Failed to save crash log: {log_e}")
            
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        # Logging errors in terminal mode
        logger.error(f"An error occurred: {str(e)}")
        traceback.print_exc()
        
        # Save crash log
        crash_log_path = None
        try:
            crash_log_path = CentralLogHandler.getInstance().save_crash_log(str(e), traceback.format_exc())
        except Exception as log_e:
            print(f"Failed to save crash log: {str(log_e)}")

        # Try showing an error dialog
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            from PyQt5.QtWidgets import QMessageBox

            error_dialog = QMessageBox()
            error_dialog.setIcon(QMessageBox.Critical)
            error_dialog.setWindowTitle("Error")
            error_dialog.setText(f"An error occurred: {str(e)}")
            
            # Add details
            detailed_text = traceback.format_exc()
            if crash_log_path:
                detailed_text += f"\n\nCrash log saved to: {crash_log_path}"
            error_dialog.setDetailedText(detailed_text)
            
            error_dialog.exec_()
        except:
            pass

        sys.exit(1)
