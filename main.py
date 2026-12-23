#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Roblox音频提取器 - 从Roblox缓存中提取音频文件并按音频长度或大小分类
Roblox Audio Extractor - Extract audio files from Roblox cache and classify by audio duration or size
作者/Author: bloonkyyrr
版本/Version: 0.15.1
许可/License: GNU Affero General Public License v3.0 (AGPLv3)
"""

# 统一的版本号常量
VERSION = "0.15.1"

import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import os
import sys

# 导入自定义主题颜色卡片
try:
    from src.components.cards.Settings.custom_theme_color_card import CustomThemeColorCard
except ImportError:
    CustomThemeColorCard = None
    print("无法导入CustomThemeColorCard，将禁用自定义主题颜色功能")

# 导入版本检测卡片
try:
    from src.components.cards.Settings.version_check_card import VersionCheckCard
except ImportError:
    VersionCheckCard = None
    print("无法导入VersionCheckCard，将禁用版本检测功能")

# 导入日志控制卡片
try:
    from src.components.cards.Settings.log_control_card import LogControlCard
except ImportError:
    LogControlCard = None
    print("无法导入LogControlCard，将禁用日志管理功能")

# 导入FFmpeg状态卡片
try:
    from src.components.cards.Settings.ffmpeg_status_card import FFmpegStatusCard
except ImportError:
    FFmpegStatusCard = None
    print("无法导入FFmpegStatusCard，将禁用FFmpeg状态检测功能")

# 导入头像设置卡片
try:
    from src.components.cards.Settings.avatar_setting_card import AvatarSettingCard
except ImportError:
    AvatarSettingCard = None
    print("无法导入AvatarSettingCard，将禁用头像设置功能")

# 导入Debug模式卡片
try:
    from src.components.cards.Settings.debug_mode_card import DebugModeCard
except ImportError:
    DebugModeCard = None
    print("无法导入DebugModeCard，将禁用Debug模式功能")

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

# 设置日志记录
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# 中央日志处理系统
class CentralLogHandler:
    """中央日志处理系统，管理所有界面的日志显示"""

    _instance = None  # 单例实例
    _log_entries = []  # 存储所有日志条目
    _text_edits = []   # 所有要更新的TextEdit控件
    _max_entries = 200  # 最大日志条目数
    _theme = "auto"    # 默认主题
    _config_manager = None  # 配置管理器
    _log_file_path = None  # 日志文件路径

    @classmethod
    def getInstance(cls):
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = CentralLogHandler()
        return cls._instance
    
    def init_with_config(self, config_manager):
        """使用配置管理器初始化日志处理器"""
        self._config_manager = config_manager
        # 设置日志文件路径
        custom_output_dir = config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # 使用自定义路径
            log_dir = os.path.join(custom_output_dir, "logs")
        else:
            # 使用默认路径
            log_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "logs")
        
        os.makedirs(log_dir, exist_ok=True)
        self._log_file_path = os.path.join(log_dir, f"app_log_{datetime.datetime.now().strftime('%Y%m%d')}.txt")

    def register_text_edit(self, text_edit):
        """注册TextEdit控件以接收日志更新"""
        if text_edit not in self._text_edits:
            self._text_edits.append(text_edit)
            # 初始化显示已有日志
            text_edit.clear()
            # 根据当前主题重新生成所有日志条目
            self._refresh_logs_in_text_edit(text_edit)

    def _refresh_logs_in_text_edit(self, text_edit):
        """根据当前主题刷新TextEdit中的所有日志"""
        text_edit.clear()
        for entry in self._log_entries:
            # 解析纯文本日志以提取前缀和消息
            parts = entry.split("] ", 1)
            if len(parts) == 2:
                timestamp = parts[0] + "] "
                rest = parts[1]
                
                # 检查前缀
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
                
                # 根据前缀和当前主题确定颜色
                if prefix == "✓ ":
                    color = "#2ECC71"  # 成功消息 - 绿色
                elif prefix == "⚠ ":
                    color = "#FF8C00"  # 警告消息 - 橙色
                elif prefix == "✗ ":
                    color = "#FF0000"  # 错误消息 - 红色
                else:
                    # 根据当前主题设置默认颜色
                    if self._theme == "light":
                        color = "black"  # 浅色模式下默认黑色
                    else:
                        color = "white"  # 深色模式下默认白色
                
                # 创建HTML格式的日志条目
                html_entry = f'<span style="color:{color}">{timestamp}{prefix}{message}</span>'
                text_edit.append(html_entry)
            else:
                # 如果无法解析，直接添加原始条目
                text_edit.append(entry)
        
        text_edit.ensureCursorVisible()

    def set_theme(self, theme):
        """设置当前主题并刷新所有日志显示"""
        # 只有当主题实际变化时才进行刷新
        if self._theme != theme:
            self._theme = theme
            # 刷新所有TextEdit控件中的日志
            for text_edit in self._text_edits:
                try:
                    self._refresh_logs_in_text_edit(text_edit)
                except Exception:
                    pass  # 忽略刷新失败的控件

    def add_log(self, message, prefix=""):
        """添加日志条目并更新所有TextEdit控件"""
        # 添加时间戳
        timestamp = datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S] ")
        
        # 根据前缀确定消息类型和颜色
        # 根据当前主题设置默认颜色
        if self._theme == "light":
            color = "black"  # 浅色模式下默认黑色
        else:
            color = "white"  # 深色模式下默认白色
            
        # 特殊消息类型覆盖默认颜色
        if prefix == "✓ ":
            color = "#008800"  # 成功消息 - 绿色
        elif prefix == "⚠ ":
            color = "#FF8C00"  # 警告消息 - 橙色
        elif prefix == "✗ ":
            color = "#FF0000"  # 错误消息 - 红色
            
        # 创建带颜色的HTML格式日志条目
        html_entry = f'<span style="color:{color}">{timestamp}{prefix}{message}</span>'
        plain_entry = f"{timestamp}{prefix}{message}"
        
        # 添加到日志条目列表 (保存纯文本版本用于后续处理)
        self._log_entries.append(plain_entry)
        
        # 限制日志条目数量
        if len(self._log_entries) > self._max_entries:
            self._log_entries = self._log_entries[-self._max_entries:]
            
        # 更新所有TextEdit控件
        for text_edit in self._text_edits:
            try:
                text_edit.append(html_entry)
                text_edit.ensureCursorVisible()
            except Exception:
                pass  # 忽略更新失败的控件
                
        # 如果启用了日志保存，保存到文件
        self._save_log_to_file(plain_entry)

    def clear_logs(self):
        """清除所有日志"""
        self._log_entries.clear()
        for text_edit in self._text_edits:
            try:
                text_edit.clear()
            except Exception:
                pass
                
    def _save_log_to_file(self, log_entry):
        """将日志保存到文件"""
        if not self._config_manager or not self._config_manager.get("save_logs", False):
            return
            
        if not self._log_file_path:
            return
            
        try:
            with open(self._log_file_path, 'a', encoding='utf-8') as f:
                f.write(f"{log_entry}\n")
        except Exception as e:
            # 避免递归错误，不记录保存日志时的错误
            pass
            
    def save_crash_log(self, error_info, traceback_info):
        """保存崩溃日志到文件，如果Debug模式开启"""
        # 检查Debug模式是否开启
        if not self._config_manager or not self._config_manager.get("debug_mode_enabled", True):
            return None
            
        # 获取输出路径
        custom_output_dir = self._config_manager.get("custom_output_dir", "")
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # 使用自定义路径
            crash_log_dir = os.path.join(custom_output_dir, "crash_logs")
        else:
            # 使用默认路径
            crash_log_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "crash_logs")
            
        # 确保目录存在
        os.makedirs(crash_log_dir, exist_ok=True)
        
        # 生成崩溃日志文件名（包含时间戳）
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        crash_log_path = os.path.join(crash_log_dir, f"crash_log_{timestamp}.txt")
        
        try:
            with open(crash_log_path, 'w', encoding='utf-8') as f:
                # 写入错误信息
                f.write("=== Roblox Audio Extractor 崩溃报告 ===\n")
                f.write(f"时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"错误: {error_info}\n\n")
                f.write("=== 详细堆栈跟踪 ===\n")
                f.write(f"{traceback_info}\n\n")
                
                # 写入所有日志记录
                f.write("=== 日志记录 ===\n")
                for entry in self._log_entries:
                    f.write(f"{entry}\n")
                    
            return crash_log_path
        except Exception:
            return None

# 延迟导入库列表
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


# 配置文件管理
class ConfigManager:
    """配置文件管理器"""

    def __init__(self):
        self.config_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        self.config_file = os.path.join(self.config_dir, "config.json")
        os.makedirs(self.config_dir, exist_ok=True)
        
        # PyQt-Fluent-Widgets配置文件路径
        self.qfluent_config_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
        self.qfluent_config_file = os.path.join(self.qfluent_config_dir, "config.json")
        os.makedirs(self.qfluent_config_dir, exist_ok=True)
        
        self.config = self.load_config()

    def load_config(self):
        """加载配置文件"""
        default_config = {
            "language": "auto",  # auto, en, zh
            "theme": "auto",  # light, dark, auto
            "last_directory": "",
            "threads": min(32, multiprocessing.cpu_count() * 2),
            "classification_method": "duration",
            "custom_output_dir": "",  # 自定义输出目录，空字符串表示使用默认路径
            "save_logs": False,  # 是否保存日志
            "auto_open_output_dir": True,  # 提取完成后是否自动打开输出目录
            "use_custom_theme_color": False,  # 是否使用自定义主题颜色
            "theme_color": "#0078d4",  # 默认主题颜色
            "export_as_rbxm": True,  # 网格导出：是否输出 RBXM
            "export_as_obj": True,  # 网格导出：是否输出 OBJ
            "export_as_fbx": False  # 网格导出：是否输出 FBX
        }

        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 合并默认配置，确保所有必需的键都存在
                    for key, value in default_config.items():
                        if key not in config:
                            config[key] = value
                    return config
            else:
                return default_config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return default_config

    def save_config(self):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
                
            # 同步主题色和主题模式到PyQt-Fluent-Widgets配置
            self.sync_theme_to_qfluent()
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")

    def sync_theme_to_qfluent(self):
        """同步主题设置到PyQt-Fluent-Widgets配置文件"""
        try:
            # 默认配置
            qfluent_config = {
                "QFluentWidgets": {
                    "ThemeMode": "Auto",
                    "ThemeColor": "#ff0078d4"
                }
            }
            
            # 读取现有配置（如果存在）
            if os.path.exists(self.qfluent_config_file):
                try:
                    with open(self.qfluent_config_file, 'r', encoding='utf-8') as f:
                        qfluent_config = json.load(f)
                except:
                    pass
            
            # 确保QFluentWidgets键存在
            if "QFluentWidgets" not in qfluent_config:
                qfluent_config["QFluentWidgets"] = {}
                
            # 同步主题模式
            theme_mode = self.config.get("theme", "auto")
            if theme_mode == "dark":
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Dark"
            elif theme_mode == "light":
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Light"
            else:
                qfluent_config["QFluentWidgets"]["ThemeMode"] = "Auto"
                
            # 同步主题色
            use_custom_color = self.config.get("use_custom_theme_color", False)
            if use_custom_color:
                # 获取自定义主题色，确保是带#前缀的十六进制颜色格式
                theme_color = self.config.get("theme_color", "#0078d4")
                if not theme_color.startswith('#'):
                    theme_color = f"#{theme_color}"
                
                # PyQt-Fluent-Widgets需要带ff前缀的ARGB格式
                if len(theme_color) == 7:  # #RRGGBB 格式
                    theme_color = f"#ff{theme_color[1:]}"
                    
                qfluent_config["QFluentWidgets"]["ThemeColor"] = theme_color
            
            # 保存到PyQt-Fluent-Widgets配置文件
            with open(self.qfluent_config_file, 'w', encoding='utf-8') as f:
                json.dump(qfluent_config, f, indent=4, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"同步主题到PyQt-Fluent-Widgets失败: {e}")

    def get(self, key, default=None):
        """获取配置值"""
        return self.config.get(key, default)

    def set(self, key, value):
        """设置配置值"""
        self.config[key] = value
        self.save_config()


# 分类方法枚举
class ClassificationMethod(Enum):
    """音频分类方法枚举"""
    DURATION = auto()  # 按时长分类
    SIZE = auto()  # 按大小分类


def import_libs():
    """按需导入库，减少启动时间和内存占用"""
    global gzip, shutil, hashlib, multiprocessing
    global subprocess, ThreadPoolExecutor, Fore, Style, init, _LIBS_IMPORTED

    if _LIBS_IMPORTED:
        return

    # 导入标准库
    import gzip
    import shutil
    import hashlib
    import multiprocessing
    import subprocess

    # 导入第三方库
    try:
        from colorama import init
        init()
    except ImportError:
        # 创建假的colorama对象
        class DummyColorama:
            def __getattr__(self, name):
                return ""

        Fore = DummyColorama()
        Style = DummyColorama()

        def dummy_init():
            pass

        init = dummy_init
        logger.warning("未找到colorama库，将不显示彩色输出。请使用 pip install colorama 安装。")
        logger.warning(
            "Colorama library not found, colored output won't be displayed. Install with: pip install colorama.")

    _LIBS_IMPORTED = True


def get_roblox_default_dir():
    """获取Roblox默认目录路径，根据不同操作系统返回不同的路径"""
    try:
        if os.name == 'nt':  # Windows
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
        elif sys.platform == 'darwin':  # macOS
            user_home = os.path.expanduser("~")
            temp_dir = os.environ.get("TMPDIR", "/tmp")
            candidates = [
                os.path.join(temp_dir, "Roblox", "rbx-storage"),
                os.path.join(user_home, "Library", "Roblox", "rbx-storage"),
                os.path.join(user_home, "Library", "Caches", "Roblox", "http"),
            ]
        else:  # Linux及其他系统
            user_home = os.path.expanduser("~")
            temp_dir = os.environ.get("TMPDIR", "/tmp")
            candidates = [
                os.path.join(user_home, ".var", "app", "org.vinegarhq.Sober", "data", "sober", "appData", "cache", "rbx-storage"),
                os.path.join(user_home, ".var", "app", "org.vinegarhq.Sober", "cache", "sober", "rbx-storage"),
                os.path.join(temp_dir, "Roblox", "rbx-storage"),
                os.path.join(temp_dir, "Roblox", "http"),
                os.path.join(user_home, ".wine", "drive_c", "users", os.environ.get("USER", "user"), "AppData", "Local", "Roblox", "rbx-storage"),
            ]

        for candidate in candidates:
            if os.path.isdir(candidate):
                return candidate
        return candidates[0]
    except Exception as e:
        # 出错时返回空字符串
        print(f"获取Roblox默认路径时出错: {e}")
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
            creationflags=getattr(process, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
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
    """支持的语言枚举类"""
    ENGLISH = auto()
    CHINESE = auto()


class LanguageManager:
    """语言管理器，处理翻译和语言切换"""

    def __init__(self, config_manager=None):
        """初始化语言管理器，设置支持的语言和翻译"""
        self.ENGLISH = Language.ENGLISH
        self.CHINESE = Language.CHINESE
        self.config_manager = config_manager

        # 翻译字典 - 使用嵌套字典结构更高效
        self._load_translations()

        # 设置当前语言
        if config_manager:
            lang_setting = config_manager.get("language", "auto")
            if lang_setting == "en":
                self.current_language = self.ENGLISH
            elif lang_setting == "zh":
                self.current_language = self.CHINESE
            else:
                self.current_language = self._detect_system_language()
        else:
            self.current_language = self._detect_system_language()

        self._cache = {}  # 添加缓存以提高性能

    def _load_translations(self):
        """加载翻译文件"""
        self.translations = {
            # 头像设置相关
            "avatar_settings": {
                self.CHINESE: "头像设置", 
                self.ENGLISH: "Avatar Settings"
            },
            "disable_avatar_auto_update": {
                self.CHINESE: "禁用侧边栏头像自动更新",
                self.ENGLISH: "Disable Sidebar Avatar Auto-Update"
            },
            "avatar_auto_update_tip": {
                self.CHINESE: "增快程序启动速度",
                self.ENGLISH: "Speed up program startup time"
            },
            
            "app_name": {
                self.CHINESE: "Roblox音频提取器",
                self.ENGLISH: "Roblox Audio Extractor"
            },
            "title": {
                self.ENGLISH: f"Roblox Audio Extractor v{VERSION}",
                self.CHINESE: f"Roblox Audio Extractor v{VERSION}"
            },
            "welcome_message": {
                self.ENGLISH: "Welcome to Roblox Audio Extractor!",
                self.CHINESE: "欢迎使用 Roblox Audio Extractor！"
            },
            "extract_audio": {
                self.ENGLISH: "Extract Audio",
                self.CHINESE: "提取音频"
            },
            "extract": {
                self.ENGLISH: "Extract",
                self.CHINESE: "提取"
            },
            "extract_images": {
                self.ENGLISH: "Extract Images",
                self.CHINESE: "提取图像"
            },
            "extract_textures": {
                self.ENGLISH: "Extract Textures",
                self.CHINESE: "提取纹理"
            },
            "extract_meshes": {
                self.ENGLISH: "Extract Meshes",
                self.CHINESE: "提取网格模型"
            },
            "extract_rbxm_meshes": {
                self.ENGLISH: "Export RBXM Meshes",
                self.CHINESE: "导出 RBXM 网格"
            },
            "mesh_source": {
                self.ENGLISH: "RBXM file or folder",
                self.CHINESE: "RBXM 文件或文件夹"
            },
            "mesh_source_placeholder": {
                self.ENGLISH: "Path to a .rbxm/.rbxmx file, or a folder with models",
                self.CHINESE: "输入 .rbxm/.rbxmx 文件路径，或包含模型的文件夹"
            },
            "select_rbxm_file": {
                self.ENGLISH: "Select RBXM file",
                self.CHINESE: "选择 RBXM 文件"
            },
            "select_rbxm_folder": {
                self.ENGLISH: "Select model folder",
                self.CHINESE: "选择模型文件夹"
            },
            "browse_file": {
                self.ENGLISH: "File",
                self.CHINESE: "文件"
            },
            "browse_folder": {
                self.ENGLISH: "Folder",
                self.CHINESE: "文件夹"
            },
            "export_formats": {
                self.ENGLISH: "Export formats",
                self.CHINESE: "导出格式"
            },
            "export_as_rbxm": {
                self.ENGLISH: "Export as RBXM",
                self.CHINESE: "导出为 RBXM"
            },
            "export_as_obj": {
                self.ENGLISH: "Export as OBJ",
                self.CHINESE: "导出为 OBJ"
            },
            "export_as_fbx": {
                self.ENGLISH: "Export as FBX",
                self.CHINESE: "导出为 FBX"
            },
            "start_mesh_export": {
                self.ENGLISH: "Export Meshes",
                self.CHINESE: "导出网格"
            },
            "mesh_hint": {
                self.ENGLISH: "Every part is triangulated from its CFrame, Size and shape. RBXM files only store mesh asset ids, so MeshParts and unions are exported as bounding boxes.",
                self.CHINESE: "每个部件都会根据 CFrame、Size 和形状进行三角化。RBXM 文件只保存网格资产 ID 而非三角面，因此 MeshPart 和联合体将按包围盒导出。"
            },
            "select_export_format": {
                self.ENGLISH: "Select at least one export format",
                self.CHINESE: "请至少选择一种导出格式"
            },
            "no_rbxm_files": {
                self.ENGLISH: "No .rbxm, .rbxmx or .rbxl files were found",
                self.CHINESE: "未找到 .rbxm、.rbxmx 或 .rbxl 文件"
            },
            "mesh_processing_file": {
                self.ENGLISH: "Exporting {}...",
                self.CHINESE: "正在导出 {}..."
            },
            "mesh_files_written": {
                self.ENGLISH: "Wrote {} ({} parts, {} triangles)",
                self.CHINESE: "已写入 {}（{} 个部件，{} 个三角形）"
            },
            "mesh_export_failed": {
                self.ENGLISH: "Failed to export {}: {}",
                self.CHINESE: "导出 {} 失败：{}"
            },
            "mesh_export_complete": {
                self.ENGLISH: "Mesh export completed!",
                self.CHINESE: "网格导出完成！"
            },
            "mesh_export_summary": {
                self.ENGLISH: "Models: {} | Exported: {} | Errors: {}",
                self.CHINESE: "模型：{} | 已导出：{} | 错误：{}"
            },
            "extract_other_assets": {
                self.ENGLISH: "Extract Models & More",
                self.CHINESE: "提取模型及其他资源"
            },
            "extract_all_assets": {
                self.ENGLISH: "Extract All Assets",
                self.CHINESE: "提取所有资源"
            },
            "asset_extract_description": {
                self.ENGLISH: "Scan Roblox cache payloads and export supported images, textures, sounds, videos, models, animations, fonts, metadata, and unrecognized data. Cache wrappers are removed, meshes are converted to OBJ when possible, and asset IDs are added to file names when available.",
                self.CHINESE: "扫描 Roblox 缓存内容并导出图像、纹理、音频、视频、模型、动画、字体、元数据及无法识别的数据。会去除缓存封装，尽可能将网格模型转换为 OBJ，并在可获取时于文件名末尾添加资产 ID。"
            },
            "other_asset_extract_description": {
                self.ENGLISH: "Extract Roblox models and places, animation sequences, fonts, cached videos, translation and playlist metadata, plus unrecognized payloads. Meshes are converted to OBJ when possible and asset IDs are added to file names.",
                self.CHINESE: "提取 Roblox 模型和场景、动画序列、字体、缓存视频、翻译和播放列表元数据，以及无法识别的数据。尽可能将网格模型转换为 OBJ，并在文件名末尾添加资产 ID。"
            },
            "image_extract_description": {
                self.ENGLISH: "Find and export cached PNG, JPEG, GIF, BMP, and WebP images, including thumbnails.",
                self.CHINESE: "查找并导出缓存中的 PNG、JPEG、GIF、BMP 和 WebP 图像，包括缩略图。"
            },
            "texture_extract_description": {
                self.ENGLISH: "Export cached KTX and DDS textures. Choose whether to also create PNGs from supported KTX2 textures.",
                self.CHINESE: "导出缓存中的 KTX 和 DDS 纹理。可选择是否为受支持的 KTX2 纹理另外生成 PNG。"
            },
            "convert_ktx2_to_png_option": {
                self.ENGLISH: "Also export KTX2 textures as PNG (keep the original .ktx2)",
                self.CHINESE: "同时将 KTX2 纹理导出为 PNG（保留原始 .ktx2）"
            },
            "ktx2_conversion_success": {
                self.ENGLISH: "Created PNG texture: {}",
                self.CHINESE: "已生成 PNG 纹理：{}"
            },
            "ktx2_conversion_warning": {
                self.ENGLISH: "Could not convert KTX2 texture {}: {}. The original file was kept.",
                self.CHINESE: "无法转换 KTX2 纹理 {}：{}。原始文件已保留。"
            },
            "asset_scanning": {
                self.ENGLISH: "Scanning cache payloads...",
                self.CHINESE: "正在扫描缓存资源..."
            },
            "asset_found": {
                self.ENGLISH: "Found {} matching cache assets.",
                self.CHINESE: "找到 {} 个匹配的缓存资源。"
            },
            "asset_extraction_complete": {
                self.ENGLISH: "Extracted {} assets to {}.",
                self.CHINESE: "已提取 {} 个资源到 {}。"
            },
            "asset_copy_errors": {
                self.ENGLISH: "Could not export {} assets.",
                self.CHINESE: "有 {} 个资源导出失败。"
            },
            "asset_no_files_found": {
                self.ENGLISH: "No matching cache assets were found.",
                self.CHINESE: "未找到匹配的缓存资源。"
            },
            "asset_progress": {
                self.ENGLISH: "{} / {} assets",
                self.CHINESE: "{} / {} 个资源"
            },
            "asset_output_directory": {
                self.ENGLISH: "Output directory: {}",
                self.CHINESE: "输出目录：{}"
            },
            "mesh_extract_description": {
                self.ENGLISH: "Scan Roblox cache files for mesh data and convert supported versions to readable OBJ files. Original versions that cannot be decoded are saved as .mesh. Asset IDs are added to file names when available.",
                self.CHINESE: "扫描 Roblox 缓存文件中的网格模型并转换为可读的 OBJ 文件。无法解码的版本会保存为 .mesh。若可获取资产 ID，会在文件名末尾添加。"
            },
            "mesh_output_directory": {
                self.ENGLISH: "Output directory: {}",
                self.CHINESE: "输出目录：{}"
            },
            "mesh_scanning": {
                self.ENGLISH: "Scanning cache for Roblox meshes...",
                self.CHINESE: "正在缓存中扫描 Roblox 网格模型..."
            },
            "mesh_found": {
                self.ENGLISH: "Found {} Roblox mesh files.",
                self.CHINESE: "找到 {} 个 Roblox 网格模型文件。"
            },
            "mesh_extraction_complete": {
                self.ENGLISH: "Converted {} mesh files to {}.",
                self.CHINESE: "已将 {} 个网格模型文件转换到 {}。"
            },
            "mesh_copy_errors": {
                self.ENGLISH: "Could not convert {} mesh files.",
                self.CHINESE: "有 {} 个网格模型文件转换失败。"
            },
            "mesh_parse_warning": {
                self.ENGLISH: "Could not convert {} ({}); saved the original .mesh file instead.",
                self.CHINESE: "无法转换 {}（{}）；已改为保存原始 .mesh 文件。"
            },
            "mesh_no_files_found": {
                self.ENGLISH: "No Roblox mesh files were found in this directory.",
                self.CHINESE: "在此目录中未找到 Roblox 网格模型文件。"
            },
            "mesh_progress": {
                self.ENGLISH: "{} / {} mesh files",
                self.CHINESE: "{} / {} 个网格模型文件"
            },
            "view_history": {
                self.ENGLISH: "History",
                self.CHINESE: "提取历史"
            },
            "clear_history": {
                self.ENGLISH: "Clear History",
                self.CHINESE: "清除历史"
            },
            "language_settings": {
                self.ENGLISH: "Settings",
                self.CHINESE: "设置"
            },
            "about": {
                self.ENGLISH: "About",
                self.CHINESE: "关于"
            },
            'clear_cache': {
                self.ENGLISH: "Cache",
                self.CHINESE: "清除缓存"
            },
            'cache_description': {
                self.ENGLISH: "Clear all audio cache files with 'oggs' in their names from the default cache directory.\n\nUse this when you want to extract audio from a specific game: clear the cache first, then run the game until it's fully loaded before extracting.",
                self.CHINESE: "清除默认缓存目录中所有带'oggs'字样的音频缓存文件。\n\n当你想要提取某一特定游戏的音频时使用：先清除缓存，然后运行游戏直至完全加载后再进行提取。"
            },
            'confirm_clear_cache': {
                self.ENGLISH: "Are you sure you want to clear all audio cache files?\n\nThis operation cannot be undone.",
                self.CHINESE: "确定要清除所有音频缓存文件吗？\n\n此操作无法撤销。"
            },
            'cache_cleared': {
                self.ENGLISH: "Successfully cleared {0} of {1} audio cache files.",
                self.CHINESE: "成功清除了 {0} 个缓存文件，共 {1} 个。"
            },
            'no_cache_found': {
                self.ENGLISH: "No audio cache files found.",
                self.CHINESE: "未找到音频缓存文件。"
            },
            'clear_cache_failed': {
                self.ENGLISH: "Failed to clear cache: {0}",
                self.CHINESE: "清除缓存失败：{0}"
            },
            'cache_location': {
                self.ENGLISH: "Cache Directory",
                self.CHINESE: "缓存目录"
            },
            'cache_dir_not_found': {
                self.ENGLISH: "Cache directory not found.",
                self.CHINESE: "未找到缓存目录。"
            },
            "error_occurred": {
                self.ENGLISH: "An error occurred: {}",
                self.CHINESE: "发生错误：{}"
            },
            "history_stats": {
                self.ENGLISH: "Extract History Statistics",
                self.CHINESE: "提取历史统计"
            },
            "files_recorded": {
                self.ENGLISH: "Files recorded: {}",
                self.CHINESE: "已记录文件：{}"
            },
            "history_file_location": {
                self.ENGLISH: "History file: {}",
                self.CHINESE: "历史文件：{}"
            },
            "confirm_clear_history": {
                self.ENGLISH: "Are you sure you want to clear all extraction history?\n\nThis operation cannot be undone.",
                self.CHINESE: "确定要清除所有提取历史吗？\n\n此操作无法撤销。"
            },
            "history_cleared": {
                self.ENGLISH: "Extraction history has been cleared.",
                self.CHINESE: "提取历史已清除。"
            },
            "operation_cancelled": {
                self.ENGLISH: "Operation cancelled.",
                self.CHINESE: "操作已取消。"
            },
            # 新增分类方法相关翻译
            "classification_method": {
                self.ENGLISH: "Classification Method",
                self.CHINESE: "分类方法"
            },
            "classify_by_duration": {
                self.ENGLISH: "By audio duration (requires FFmpeg)",
                self.CHINESE: "按音频时长分类（需要 FFmpeg）"
            },
            "classify_by_size": {
                self.ENGLISH: "By file size",
                self.CHINESE: "按文件大小分类"
            },
            "ffmpeg_not_found_warning": {
                self.ENGLISH: "⚠ FFmpeg not found. Duration classification may not work correctly.",
                self.CHINESE: "⚠ 未找到 FFmpeg。按时长分类可能无法正常工作。"
            },
            # 语言设置相关
            "restart_required": {
                self.ENGLISH: "Restart Required",
                self.CHINESE: "需要重启"
            },
            "restart_message": {
                self.ENGLISH: "The language change will take effect after restarting the application.\n\nWould you like to restart now?",
                self.CHINESE: "语言更改将在重启应用程序后生效。\n\n您想要现在重启吗？"
            },
            "language_saved": {
                self.ENGLISH: "Language setting saved. Please restart the application.",
                self.CHINESE: "语言设置已保存。请重启应用程序。"
            },
            "current_language": {
                self.ENGLISH: "Current language",
                self.CHINESE: "当前语言"
            },
            "select_language": {
                self.ENGLISH: "Select language",
                self.CHINESE: "选择语言"
            },
            # 主题设置
            "theme_settings": {
                self.ENGLISH: "Theme Settings",
                self.CHINESE: "主题设置"
            },
            "theme_light": {
                self.ENGLISH: "Light Theme",
                self.CHINESE: "浅色主题"
            },
            "theme_dark": {
                self.ENGLISH: "Dark Theme",
                self.CHINESE: "深色主题"
            },
            "theme_system": {
                self.ENGLISH: "Follow System",
                self.CHINESE: "跟随系统"
            },
            "theme_changed": {
                self.ENGLISH: "Theme changed to: {}",
                self.CHINESE: "主题已更改为：{}"
            },
            # 通用UI文本
            "browse": {
                self.ENGLISH: "Browse",
                self.CHINESE: "浏览"
            },
            "start_extraction": {
                self.ENGLISH: "Start Extraction",
                self.CHINESE: "开始提取"
            },
            "processing": {
                self.ENGLISH: "Processing...",
                self.CHINESE: "处理中..."
            },
            "apply": {
                self.ENGLISH: "Apply",
                self.CHINESE: "应用"
            },
            "save": {
                self.ENGLISH: "Save",
                self.CHINESE: "保存"
            },
            "cancel": {
                self.ENGLISH: "Cancel",
                self.CHINESE: "取消"
            },
            "confirm": {
                self.ENGLISH: "Confirm",
                self.CHINESE: "确认"
            },
            "settings": {
                self.ENGLISH: "Settings",
                self.CHINESE: "设置"
            },
            "home": {
                self.ENGLISH: "Home",
                self.CHINESE: "首页"
            },
            "directory": {
                self.ENGLISH: "Directory",
                self.CHINESE: "目录"
            },
            "task_running": {
                self.ENGLISH: "Task Running",
                self.CHINESE: "任务运行中"
            },
            "task_completed": {
                self.ENGLISH: "Task Completed",
                self.CHINESE: "任务完成"
            },
            "task_failed": {
                self.ENGLISH: "Task Failed",
                self.CHINESE: "任务失败"
            },
            "task_canceled": {
                self.ENGLISH: "Task Canceled",
                self.CHINESE: "任务已取消"
            },
            "ready": {
                self.ENGLISH: "Ready",
                self.CHINESE: "就绪"
            },
            "restart_now": {
                self.ENGLISH: "Restart Now",
                self.CHINESE: "立即重启"
            },
            "restart_later": {
                self.ENGLISH: "Restart Later",
                self.CHINESE: "稍后重启"
            },
            "about_description": {
                self.ENGLISH: "An open-source tool for extracting audio files from Roblox cache. Files can be classified by audio duration or file size.",
                self.CHINESE: "一个用于从 Roblox 缓存中提取音频文件的开源工具。文件可以按音频时长或文件大小分类。"
            },
            "features": {
                self.ENGLISH: "Features",
                self.CHINESE: "功能特色"
            },
            "feature_1": {
                self.ENGLISH: "Fast multithreaded extraction",
                self.CHINESE: "快速多线程提取"
            },
            "feature_2": {
                self.ENGLISH: "Auto duplicate detection",
                self.CHINESE: "重复检测"
            },
            "feature_3": {
                self.ENGLISH: "Audio classification by duration or size",
                self.CHINESE: "按时长或大小分类音频"
            },
            "feature_4": {
                self.ENGLISH: "Automatic MP3 conversion",
                self.CHINESE: "自动 MP3 转换"
            },
            "default_dir": {
                self.ENGLISH: "Default directory",
                self.CHINESE: "默认目录"
            },
            "input_dir": {
                self.ENGLISH: "Enter directory (press Enter for default)",
                self.CHINESE: "输入目录（按回车使用默认值）"
            },
            "dir_not_exist": {
                self.ENGLISH: "Directory does not exist: {}",
                self.CHINESE: "目录不存在：{}"
            },
            "create_dir_prompt": {
                self.ENGLISH: "Create directory?",
                self.CHINESE: "创建目录吗？"
            },
            "dir_created": {
                self.ENGLISH: "Directory created: {}",
                self.CHINESE: "目录已创建：{}"
            },
            "dir_create_failed": {
                self.ENGLISH: "Failed to create directory: {}",
                self.CHINESE: "创建目录失败：{}"
            },
            "processing_info": {
                self.ENGLISH: "Processing Options",
                self.CHINESE: "处理选项"
            },
            "info_duration_categories": {
                self.ENGLISH: "Files will be organized by audio duration into different folders",
                self.CHINESE: "文件将按音频时长分类到不同文件夹中"
            },
            "info_size_categories": {
                self.ENGLISH: "Files will be organized by file size into different folders",
                self.CHINESE: "文件将按文件大小分类到不同文件夹中"
            },
            "info_mp3_conversion": {
                self.ENGLISH: "You can convert OGG files to MP3 after extraction",
                self.CHINESE: "提取后可以将 OGG 文件转换为 MP3"
            },
            "info_skip_downloaded": {
                self.ENGLISH: "Previously extracted files will be skipped automatically",
                self.CHINESE: "将自动跳过之前提取过的文件"
            },
            "threads_prompt": {
                self.ENGLISH: "Number of threads",
                self.CHINESE: "线程数"
            },
            "threads_min_error": {
                self.ENGLISH: "Number of threads must be at least 1",
                self.CHINESE: "线程数必须至少为 1"
            },
            "threads_high_warning": {
                self.ENGLISH: "Using a high number of threads may slow down your computer",
                self.CHINESE: "使用过多线程可能会降低计算机性能"
            },
            "confirm_high_threads": {
                self.ENGLISH: "Continue with high thread count anyway?",
                self.CHINESE: "是否仍使用这么多线程？"
            },
            "threads_adjusted": {
                self.ENGLISH: "Thread count adjusted to: {}",
                self.CHINESE: "线程数已调整为：{}"
            },
            "input_invalid": {
                self.ENGLISH: "Invalid input, using default value",
                self.CHINESE: "输入无效，使用默认值"
            },
            "extraction_complete": {
                self.ENGLISH: "Extraction completed successfully!",
                self.CHINESE: "提取成功完成！"
            },
            "processed": {
                self.ENGLISH: "Processed: {} files",
                self.CHINESE: "已处理：{} 个文件"
            },
            "skipped_duplicates": {
                self.ENGLISH: "Skipped duplicates: {} files",
                self.CHINESE: "跳过重复：{} 个文件"
            },
            "skipped_already_processed": {
                self.ENGLISH: "Skipped already processed: {} files",
                self.CHINESE: "跳过已处理：{} 个文件"
            },
            "errors": {
                self.ENGLISH: "Errors: {} files",
                self.CHINESE: "错误：{} 个文件"
            },
            "time_spent": {
                self.ENGLISH: "Time spent: {:.2f} seconds",
                self.CHINESE: "耗时：{:.2f} 秒"
            },
            "files_per_sec": {
                self.ENGLISH: "Processing speed: {:.2f} files/second",
                self.CHINESE: "处理速度：{:.2f} 文件/秒"
            },
            "output_dir": {
                self.ENGLISH: "Output directory: {}",
                self.CHINESE: "输出目录：{}"
            },
            "convert_to_mp3_prompt": {
                self.ENGLISH: "Convert to MP3 after extraction",
                self.CHINESE: "提取后转换为 MP3"
            },
            "mp3_conversion_complete": {
                self.ENGLISH: "MP3 conversion completed!",
                self.CHINESE: "MP3 转换完成！"
            },
            "converted": {
                self.ENGLISH: "Converted: {} of {} files",
                self.CHINESE: "已转换：{} / {} 个文件"
            },
            "mp3_conversion_failed": {
                self.ENGLISH: "MP3 conversion failed: {}",
                self.CHINESE: "MP3 转换失败：{}"
            },
            "opening_output_dir": {
                self.ENGLISH: "Opening {} output directory...",
                self.CHINESE: "正在打开 {} 输出目录..."
            },
            "manual_navigate": {
                self.ENGLISH: "Please navigate manually to: {}",
                self.CHINESE: "请手动导航到：{}"
            },
            "no_files_processed": {
                self.ENGLISH: "No files were processed",
                self.CHINESE: "没有处理任何文件"
            },
            "total_runtime": {
                self.ENGLISH: "Total runtime: {:.2f} seconds",
                self.CHINESE: "总运行时间：{:.2f} 秒"
            },
            "canceled_by_user": {
                self.ENGLISH: "Operation canceled by user",
                self.CHINESE: "操作被用户取消"
            },
            "scanning_files": {
                self.ENGLISH: "Scanning for files...",
                self.CHINESE: "正在扫描文件..."
            },
            "found_files": {
                self.ENGLISH: "Found {} files in {:.2f} seconds",
                self.CHINESE: "找到 {} 个文件，耗时 {:.2f} 秒"
            },
            "no_files_found": {
                self.ENGLISH: "No files found in the specified directory",
                self.CHINESE: "在指定目录中未找到文件"
            },
            "processing_with_threads": {
                self.ENGLISH: "Processing with {} threads...",
                self.CHINESE: "使用 {} 个线程处理..."
            },
            "mp3_category": {
                self.ENGLISH: "MP3",
                self.CHINESE: "MP3"
            },
            "ogg_category": {
                self.ENGLISH: "OGG",
                self.CHINESE: "OGG"
            },
            "readme_title": {
                self.ENGLISH: "Roblox Audio Files - Classification Information",
                self.CHINESE: "Roblox 音频文件 - 分类信息"
            },
            "ffmpeg_not_installed": {
                self.ENGLISH: "FFmpeg is not installed. Please install FFmpeg to convert files and get duration information.",
                self.CHINESE: "未安装 FFmpeg。请安装 FFmpeg 以转换文件并获取时长信息。"
            },
            "no_ogg_files": {
                self.ENGLISH: "No OGG files found to convert",
                self.CHINESE: "未找到要转换的 OGG 文件"
            },
            "mp3_conversion": {
                self.ENGLISH: "Converting {} OGG files to MP3...",
                self.CHINESE: "正在将 {} 个 OGG 文件转换为 MP3..."
            },
            "language_set": {
                self.ENGLISH: "Language set to: {}",
                self.CHINESE: "语言设置为：{}"
            },
            "about_title": {
                self.ENGLISH: "About Roblox Audio Extractor",
                self.CHINESE: "关于 Roblox 音频提取器"
            },
            "about_version": {
                self.ENGLISH: f"Version {VERSION}",
                self.CHINESE: f"版本 {VERSION}"
            },
            "about_author": {
                self.ENGLISH: "Created by bloonkyyrr",
                self.CHINESE: "由 bloonkyyrr 制作"
            },
            "about_license": {
                self.ENGLISH: "License: GNU AGPLv3",
                self.CHINESE: "许可协议：GNU AGPLv3"
            },
            "github_link": {
                self.ENGLISH: "View on GitHub",
                self.CHINESE: "在 GitHub 上查看"
            },
            "mp3_conversion_info": {
                self.ENGLISH: "Starting MP3 conversion...",
                self.CHINESE: "开始 MP3 转换..."
            },
            "getting_duration": {
                self.ENGLISH: "Getting audio duration...",
                self.CHINESE: "正在获取音频时长..."
            },
            "duration_unknown": {
                self.ENGLISH: "Unknown duration",
                self.CHINESE: "未知时长"
            },
            "readme_duration_title": {
                self.ENGLISH: "Audio Duration Categories:",
                self.CHINESE: "音频时长分类："
            },
            "readme_size_title": {
                self.ENGLISH: "File Size Categories:",
                self.CHINESE: "文件大小分类："
            },
            "classification_method_used": {
                self.ENGLISH: "Classification method: {}",
                self.CHINESE: "分类方法：{}"
            },
            "classification_by_duration": {
                self.ENGLISH: "by audio duration",
                self.CHINESE: "按音频时长"
            },
            "classification_by_size": {
                self.ENGLISH: "by file size",
                self.CHINESE: "按文件大小"
            },
            "quick_start": {
                self.ENGLISH: "Quick Start",
                self.CHINESE: "快速开始"
            },
            "recent_activity": {
                self.ENGLISH: "Recent Activity",
                self.CHINESE: "最近活动"
            },
            "system_info": {
                self.ENGLISH: "System Information",
                self.CHINESE: "系统信息"
            },
            "cpu_cores": {
                self.ENGLISH: "CPU Cores",
                self.CHINESE: "CPU 核心"
            },
            "recommended_threads": {
                self.ENGLISH: "Recommended Threads",
                self.CHINESE: "推荐线程数"
            },
            "ffmpeg_status": {
                self.ENGLISH: "FFmpeg Status",
                self.CHINESE: "FFmpeg 状态"
            },
            "available": {
                self.ENGLISH: "Available",
                self.CHINESE: "可用"
            },
            "not_available": {
                self.ENGLISH: "Not Available",
                self.CHINESE: "不可用"
            },
            "open_directory": {
                self.ENGLISH: "Open Directory",
                self.CHINESE: "打开目录"
            },
            "copy_path": {
                self.ENGLISH: "Copy Path",
                self.CHINESE: "复制路径"
            },
            "app_settings": {
                self.ENGLISH: "Application Settings",
                self.CHINESE: "应用设置"
            },
            "language_region": {
                self.ENGLISH: "Language & Region",
                self.CHINESE: "语言和地区"
            },
            "appearance": {
                self.ENGLISH: "Appearance",
                self.CHINESE: "外观"
            },
            "performance": {
                self.ENGLISH: "Performance",
                self.CHINESE: "性能"
            },
            "about_section": {
                self.ENGLISH: "About",
                self.CHINESE: "关于"
            },
            "view_history_file": {
                self.ENGLISH: "View History File",
                self.CHINESE: "查看历史文件"
            },
            "history_overview": {
                self.ENGLISH: "History Overview",
                self.CHINESE: "历史记录概览"
            },
            "tech_stack": {
                self.ENGLISH: "Tech Stack",
                self.CHINESE: "技术栈"
            },
            "purpose": {
                self.ENGLISH: "Purpose",
                self.CHINESE: "用途"
            },
            "packaging": {
                self.ENGLISH: "Packaging",
                self.CHINESE: "打包"
            },
            "license": {
                self.ENGLISH: "License",
                self.CHINESE: "开源协议"
            },
            "operating_system": {
                self.ENGLISH: "Operating System",
                self.CHINESE: "操作系统"
            },
            "python_version": {
                self.ENGLISH: "Python Version",
                self.CHINESE: "Python 版本"
            },
            "ui_upgraded": {
                self.ENGLISH: "UI upgraded to PyQt-Fluent-Widget",
                self.CHINESE: "UI 已升级到 PyQt-Fluent-Widgets"
            },
            "config_file_location": {
                self.ENGLISH: "Config file location: {}",
                self.CHINESE: "配置文件位置: {}"
            },
            "total_files": {
                self.ENGLISH: "Total extraction files: {}",
                self.CHINESE: "总提取文件数: {}"
            },
            "avg_files_per_extraction": {
                self.ENGLISH: "Average per extraction: {} files",
                self.CHINESE: "平均每次提取: {} 文件"
            },
            "history_file_size": {
                self.ENGLISH: "History file size: {} KB",
                self.CHINESE: "历史记录大小: {} KB"
            },
            "links_and_support": {
                self.ENGLISH: "Links and Support",
                self.CHINESE: "链接和支持"
            },
            "default_threads": {
                self.ENGLISH: "Default thread count",
                self.CHINESE: "默认线程数"
            },
            "default_mp3_conversion": {
                self.ENGLISH: "Default MP3 conversion",
                self.CHINESE: "默认 MP3 转换"
            },
            "enabled": {
                self.ENGLISH: "Enabled",
                self.CHINESE: "启用"
            },
            "disabled": {
                self.ENGLISH: "Disabled",
                self.CHINESE: "禁用"
            },
            "saved": {
                self.ENGLISH: "Saved: {}",
                self.CHINESE: "已保存: {}"
            },
            "yes": {
                self.ENGLISH: "Yes",
                self.CHINESE: "是"
            },
            "no": {
                self.ENGLISH: "No",
                self.CHINESE: "否"
            },
            # 主题颜色设置相关的翻译
            "theme_color_settings": {
                self.ENGLISH: "Theme Color Settings",
                self.CHINESE: "主题颜色设置"
            },
            "theme_color_default": {
                self.ENGLISH: "Default Color",
                self.CHINESE: "默认颜色"
            },
            "theme_color_custom": {
                self.ENGLISH: "Custom Color",
                self.CHINESE: "自定义颜色"
            },
            "theme_color_choose": {
                self.ENGLISH: "Choose Color",
                self.CHINESE: "选择颜色"
            },
            # 新增翻译项
            "output_settings": {
                self.ENGLISH: "Output Settings",
                self.CHINESE: "输出设置"
            },
            "custom_output_dir": {
                self.ENGLISH: "Custom Output Directory",
                self.CHINESE: "自定义输出目录"
            },
            "output_dir_placeholder": {
                self.ENGLISH: "Default: extracted_oggs folder under extraction directory",
                self.CHINESE: "默认使用提取目录下的extracted_oggs文件夹"
            },
            "save_logs": {
                self.ENGLISH: "Save logs to file",
                self.CHINESE: "保存日志到文件"
            },
            "log_save_option_toggled": {
                self.ENGLISH: "Log save option toggled",
                self.CHINESE: "日志保存选项已切换"
            },
            # 版本检测卡片相关翻译
            "version_check_settings": {
                self.ENGLISH: "Version Check Settings",
                self.CHINESE: "版本检测设置"
            },
            "auto_check_update": {
                self.ENGLISH: "Auto-check for updates on startup",
                self.CHINESE: "启动时自动检测更新"
            },
            "check_update_now": {
                self.ENGLISH: "Check Now",
                self.CHINESE: "立即检查更新"
            },
            "checking_update": {
                self.ENGLISH: "Checking for updates...",
                self.CHINESE: "正在检查更新..."
            },
            "latest_version": {
                self.ENGLISH: "Latest version: {}",
                self.CHINESE: "最新版本: {}"
            },
            "current_version": {
                self.ENGLISH: "Current version: {}",
                self.CHINESE: "当前版本: {}"
            },
            "update_available": {
                self.ENGLISH: "New Version Available!",
                self.CHINESE: "有新版本可用！"
            },
            "already_latest": {
                self.ENGLISH: "You have the latest version",
                self.CHINESE: "您已经使用的是最新版本"
            },
            "check_failed": {
                self.ENGLISH: "Update check failed: {}",
                self.CHINESE: "检查更新失败: {}"
            },
            "release_notes": {
                self.ENGLISH: "Release Notes",
                self.CHINESE: "更新内容"
            },
            "go_to_update": {
                self.ENGLISH: "Get Update",
                self.CHINESE: "获取更新"
            },
            "close": {
                self.ENGLISH: "Close",
                self.CHINESE: "关闭"
            },
            # 日志管理相关翻译
            "log_management": {
                self.ENGLISH: "Log Management",
                self.CHINESE: "日志管理"
            },
            "export_logs": {
                self.ENGLISH: "Export Logs",
                self.CHINESE: "导出日志"
            },
            "clear_logs": {
                self.ENGLISH: "Clear Logs",
                self.CHINESE: "清空日志"
            },
            "confirm_clear_logs": {
                self.ENGLISH: "Confirm Clear Logs",
                self.CHINESE: "确认清空日志"
            },
            "confirm_clear_logs_message": {
                self.ENGLISH: "Are you sure you want to clear all logs? This operation cannot be undone.",
                self.CHINESE: "确定要清空所有日志吗？此操作无法撤销。"
            },
            "logs_cleared": {
                self.ENGLISH: "All logs have been cleared",
                self.CHINESE: "所有日志已清空"
            },
            "clear_successful": {
                self.ENGLISH: "Clear Successful",
                self.CHINESE: "清空成功"
            },
            "clear_failed": {
                self.ENGLISH: "Clear Failed",
                self.CHINESE: "清空失败"
            },
            "error_clearing_logs": {
                self.ENGLISH: "Error clearing logs: {}",
                self.CHINESE: "清空日志时出错：{}"
            },
            "save_log_file": {
                self.ENGLISH: "Save Log File",
                self.CHINESE: "保存日志文件"
            },
            "logs_exported_to": {
                self.ENGLISH: "Logs exported to: {}",
                self.CHINESE: "日志已导出至：{}"
            },
            "export_successful": {
                self.ENGLISH: "Export Successful",
                self.CHINESE: "导出成功"
            },
            "export_failed": {
                self.ENGLISH: "Export Failed",
                self.CHINESE: "导出失败"
            },
            "error_exporting_logs": {
                self.ENGLISH: "Error exporting logs: {}",
                self.CHINESE: "导出日志时出错：{}"
            },
            # FFmpeg状态卡片相关翻译
            "ffmpeg_status_title": {
                self.ENGLISH: "FFmpeg Status",
                self.CHINESE: "FFmpeg 状态"
            },
            "detect_ffmpeg": {
                self.ENGLISH: "Detect FFmpeg",
                self.CHINESE: "检测 FFmpeg"
            },
            "browse_ffmpeg": {
                self.ENGLISH: "Browse FFmpeg",
                self.CHINESE: "浏览 FFmpeg"
            },
            "detecting": {
                self.ENGLISH: "Detecting",
                self.CHINESE: "正在检测"
            },
            "detecting_ffmpeg": {
                self.ENGLISH: "Detecting FFmpeg...",
                self.CHINESE: "正在检测 FFmpeg..."
            },
            "verifying": {
                self.ENGLISH: "Verifying",
                self.CHINESE: "正在验证"
            },
            "verifying_ffmpeg": {
                self.ENGLISH: "Verifying FFmpeg...",
                self.CHINESE: "正在验证 FFmpeg..."
            },
            "ffmpeg_detected": {
                self.ENGLISH: "FFmpeg detected",
                self.CHINESE: "FFmpeg 检测完成"
            },
            "ffmpeg_not_detected": {
                self.ENGLISH: "FFmpeg not detected",
                self.CHINESE: "未检测到 FFmpeg"
            },
            "ffmpeg_available": {
                self.ENGLISH: "FFmpeg Available",
                self.CHINESE: "FFmpeg 可用"
            },
            "ffmpeg_available_message": {
                self.ENGLISH: "FFmpeg is installed. Duration classification feature can work properly.",
                self.CHINESE: "FFmpeg 已安装，按时长分类功能可以正常工作。"
            },
            "ffmpeg_not_available": {
                self.ENGLISH: "FFmpeg Not Available",
                self.CHINESE: "FFmpeg 不可用"
            },
            "ffmpeg_not_available_message": {
                self.ENGLISH: "FFmpeg not detected. Duration classification may not work properly. Please click 'Browse FFmpeg' to set manually.",
                self.CHINESE: "未检测到 FFmpeg，按时长分类功能可能无法正常工作。请点击'浏览 FFmpeg'手动设置。"
            },
            "ffmpeg_available_info": {
                self.ENGLISH: "FFmpeg is available. Duration classification feature can work properly.",
                self.CHINESE: "FFmpeg 可用，按时长分类功能可以正常工作。"
            },
            "ffmpeg_available_info_path": {
                self.ENGLISH: "FFmpeg is available at: {}. Duration classification feature can work properly.",
                self.CHINESE: "FFmpeg 可用，路径：{}。按时长分类功能可以正常工作。"
            },
            "success": {
                self.ENGLISH: "Success",
                self.CHINESE: "成功"
            },
            "error": {
                self.ENGLISH: "Error",
                self.CHINESE: "错误"
            },
            "ffmpeg_set_success": {
                self.ENGLISH: "FFmpeg path set successfully",
                self.CHINESE: "FFmpeg 路径设置成功"
            },
            "invalid_ffmpeg": {
                self.ENGLISH: "The selected file is not a valid FFmpeg executable",
                self.CHINESE: "所选文件不是有效的 FFmpeg 可执行文件"
            },
            "ffmpeg_error": {
                self.ENGLISH: "FFmpeg verification failed: {}",
                self.CHINESE: "FFmpeg 验证失败: {}"
            },
            "select_ffmpeg": {
                self.ENGLISH: "Select FFmpeg Executable",
                self.CHINESE: "选择 FFmpeg 可执行文件"
            },
            # 新增翻译项
            "auto_open_output_dir": {
                self.ENGLISH: "Auto open output directory after extraction",
                self.CHINESE: "提取完成后自动打开输出目录"
            },
            "auto_open_toggled": {
                self.ENGLISH: "Auto open directory option toggled",
                self.CHINESE: "自动打开目录选项已切换"
            },
            # bloonkyyrr 头像组件翻译
            "visit_github": {
                self.ENGLISH: "Visit GitHub",
                self.CHINESE: "访问GitHub"
            },
            "confirm_visit_github": {
                self.ENGLISH: "Do you want to visit bloonkyyrr's GitHub page?",
                self.CHINESE: "是否跳转至 bloonkyyrr 的 GitHub 主页？"
            },
            # Debug模式相关翻译
            "debug_mode": {
                self.ENGLISH: "Debug Mode",
                self.CHINESE: "调试模式"
            },
            "debug_mode_description": {
                self.ENGLISH: "Generate error logs when application crashes",
                self.CHINESE: "在程序崩溃时生成错误日志"
            },
            "debug_mode_tip": {
                self.ENGLISH: "",
                self.CHINESE: ""
            },
            "debug_mode_enabled": {
                self.ENGLISH: "Debug Mode Enabled",
                self.CHINESE: "调试模式已启用"
            },
            "debug_mode_disabled": {
                self.ENGLISH: "Debug Mode Disabled",
                self.CHINESE: "调试模式已禁用"
            },
            "debug_mode_enabled_tip": {
                self.ENGLISH: "The application will generate detailed error logs when crashes occur",
                self.CHINESE: "程序将在崩溃时生成详细的错误日志"
            },
            "debug_mode_disabled_tip": {
                self.ENGLISH: "No error logs will be generated when crashes occur",
                self.CHINESE: "程序崩溃时不会生成错误日志"
            },
            "open_error_logs_folder": {
                self.ENGLISH: "Open Error Logs",
                self.CHINESE: "打开崩溃日志"
            },
            "open_folder_success": {
                self.ENGLISH: "Open Folder Success",
                self.CHINESE: "打开文件夹成功"
            },
            "error_logs_folder_opened": {
                self.ENGLISH: "Error logs folder has been opened",
                self.CHINESE: "已打开错误日志文件夹"
            },
            "open_folder_failed": {
                self.ENGLISH: "Open Folder Failed",
                self.CHINESE: "打开文件夹失败"
            },
            "error_opening_folder": {
                self.ENGLISH: "Error opening folder: {}",
                self.CHINESE: "打开文件夹时出错: {}"
            },
            "click_for_more_info": {
                self.ENGLISH: "Click for more information",
                self.CHINESE: "点击获取更多信息"
            },
            "debug_mode_help": {
                self.ENGLISH: "Debug Mode Information",
                self.CHINESE: "调试模式说明"
            },
            "app_settings": {
                self.ENGLISH: "Application Settings",
                self.CHINESE: "应用程序设置"
            },
            # 全局输入路径相关
            "global_input_path_title": {
                self.ENGLISH: "Global Input Path",
                self.CHINESE: "全局输入路径"
            },
            "global_input_path_description": {
                self.ENGLISH: "Set a global unified input path that will be applied to all extraction operations",
                self.CHINESE: "设置全局统一的输入路径，将应用于所有提取操作"
            },
            "input_dir_placeholder": {
                self.ENGLISH: "Enter folder path",
                self.CHINESE: "输入文件夹路径"
            },
            "global_input_path_hint": {
                self.ENGLISH: "When set, this will override the default Roblox path",
                self.CHINESE: "设置后将覆盖默认的Roblox路径"
            },
            "select_directory": {
                self.ENGLISH: "Select Directory",
                self.CHINESE: "选择目录"
            },
            "default_roblox_path_set": {
                self.ENGLISH: "Default Roblox path set",
                self.CHINESE: "已设置默认Roblox路径"
            },
            "using_global_input_path": {
                self.ENGLISH: "Using global input path",
                self.CHINESE: "使用全局输入路径"
            },
            "restore_default_path_hint": {
                self.ENGLISH: "Press Enter to restore default Roblox path",
                self.CHINESE: "按Enter键恢复默认Roblox路径"
            },
            "default_path_restored": {
                self.ENGLISH: "Default Roblox path restored",
                self.CHINESE: "已恢复默认Roblox路径"
            },
            "press_enter_restore_path": {
                self.ENGLISH: "Press Enter to restore default Roblox Cache path",
                self.CHINESE: "按Enter恢复默认Roblox缓存路径"
            },
        }

    @lru_cache(maxsize=128)
    def _detect_system_language(self) -> Language:
        """检测系统语言并返回相应的语言枚举"""
        try:
            import locale
            system_lang = locale.getdefaultlocale()[0]
            if system_lang and ('zh_' in system_lang.lower() or 'cn' in system_lang.lower()):
                return self.CHINESE
            return self.ENGLISH
        except:
            return self.ENGLISH

    def get(self, key: str, *args) -> str:
        """获取指定键的翻译并应用格式化参数"""
        # 检查缓存
        cache_key = (key, self.current_language, args)
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 如果键不存在，返回键本身
        if key not in self.translations:
            return key

        translations = self.translations[key]
        if self.current_language not in translations:
            # 回退到英语
            if self.ENGLISH in translations:
                message = translations[self.ENGLISH]
            else:
                # 使用任何可用的翻译
                message = next(iter(translations.values()))
        else:
            message = translations[self.current_language]

        # 应用格式化参数
        if args:
            try:
                message = message.format(*args)
            except:
                pass

        # 更新缓存
        if len(self._cache) > 1000:  # 避免缓存无限增长
            self._cache.clear()
        self._cache[cache_key] = message
        return message


    def get_language_name(self) -> str:
        """获取当前语言的名称"""
        return "中文" if self.current_language == self.CHINESE else "English"

    def save_language_setting(self, language_code: str):
        """保存语言设置到配置文件"""
        if self.config_manager:
            self.config_manager.set("language", language_code)


class ExtractedHistory:
    """管理提取历史，避免重复处理文件"""

    def __init__(self, history_file: str):
        """初始化提取历史"""
        import_libs()  # 确保已导入所需库
        self.history_file = history_file
        self.file_hashes: Set[str] = set()
        self.modified = False  # 跟踪是否修改过，避免不必要的保存
        self._lock = threading.Lock()  # 添加锁以保证线程安全
        self.load_history()

    def load_history(self) -> None:
        """从JSON文件加载历史记录"""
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
        """将历史记录保存到JSON文件"""
        with self._lock:
            try:
                import json
                # 确保目录存在
                os.makedirs(os.path.dirname(self.history_file), exist_ok=True)

                # 保存历史记录
                with open(self.history_file, 'w') as f:
                    json.dump(list(self.file_hashes), f)
                self.modified = False
                logger.info(f"History saved: {len(self.file_hashes)} files recorded")
            except Exception as e:
                logger.error(f"Error saving history: {str(e)}")

    def add_hash(self, file_hash: str) -> None:
        """添加文件哈希到历史记录"""
        with self._lock:
            if file_hash not in self.file_hashes:
                self.file_hashes.add(file_hash)
                self.modified = True

    def is_processed(self, file_hash: str) -> bool:
        """检查文件是否已处理"""
        with self._lock:
            return file_hash in self.file_hashes

    def clear_history(self) -> None:
        """清除所有提取历史"""
        with self._lock:
            try:
                # 清空内存中的历史记录
                self.file_hashes = set()
                self.modified = True

                # 确保目录存在
                os.makedirs(os.path.dirname(self.history_file), exist_ok=True)

                # 写入空的历史记录文件
                with open(self.history_file, 'w') as f:
                    json.dump([], f)

                logger.info("History cleared successfully")
            except Exception as e:
                logger.error(f"Error clearing history: {str(e)}")
                raise

    def get_history_size(self) -> int:
        """获取历史记录中的文件数量"""
        with self._lock:
            return len(self.file_hashes)


class ContentHashCache:
    """缓存文件内容哈希以检测重复"""

    def __init__(self):
        """初始化哈希缓存"""
        self.hashes: Set[str] = set()
        self.lock = threading.Lock()

    def is_duplicate(self, content_hash: str) -> bool:
        """检查内容哈希是否重复"""
        with self.lock:
            if content_hash in self.hashes:
                return True
            self.hashes.add(content_hash)
            return False

    def clear(self) -> None:
        """清除缓存"""
        with self.lock:
            self.hashes.clear()


class ProcessingStats:
    """跟踪处理统计信息"""

    def __init__(self):
        """初始化统计对象"""
        self.stats = {}
        self.lock = threading.Lock()
        self.reset()
        self._last_update_time = 0
        self._update_interval = 0.1  # 限制更新频率，单位秒

    def reset(self) -> None:
        """重置所有统计数据"""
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
        """增加特定统计计数"""
        # 限制更新频率，减少锁争用
        current_time = time.time()
        if current_time - self._last_update_time < self._update_interval:
            return  # 如果距离上次更新时间太短，直接返回

        with self.lock:
            if stat_key in self.stats:
                self.stats[stat_key] += amount
                self.stats['last_update'] = current_time
            else:
                self.stats[stat_key] = amount
            self._last_update_time = current_time

    def get(self, stat_key: str) -> int:
        """获取特定统计计数"""
        with self.lock:
            return self.stats.get(stat_key, 0)

    def get_all(self) -> Dict[str, int]:
        """获取所有统计数据"""
        with self.lock:
            return self.stats.copy()


class RobloxAudioExtractor:
    """从Roblox临时文件中提取音频的主类"""

    def __init__(self, base_dir: str, num_threads: int = None, keyword: str = "oggs",
                 download_history: Optional['ExtractedHistory'] = None,
                 classification_method: ClassificationMethod = ClassificationMethod.DURATION,
                 custom_output_dir: Optional[str] = None):
        """初始化提取器"""
        import_libs()  # 确保已导入所需库

        self.base_dir = os.path.abspath(base_dir)
        self.num_threads = num_threads or min(32, multiprocessing.cpu_count() * 2)
        self.keyword = keyword
        self.download_history = download_history
        self.classification_method = classification_method

        # 输出目录
        if custom_output_dir and os.path.isdir(custom_output_dir):
            # 使用自定义输出路径
            self.output_dir = os.path.abspath(custom_output_dir)
        else:
            # 使用默认输出路径
            self.output_dir = os.path.join(self.base_dir, "extracted_oggs")
        
        # 创建Audio总文件夹
        self.audio_dir = os.path.join(self.output_dir, "Audio")
        self.logs_dir = os.path.join(self.output_dir, "logs")

        # 创建日志和音频总文件夹
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.audio_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)

        # 初始化处理对象
        self.stats = ProcessingStats()
        self.hash_cache = ContentHashCache()
        self.file_lock = threading.Lock()
        self.filename_lock = threading.Lock()
        self.next_output_number = 1

        # 文件计数器，使用原子操作而不是锁
        self.processed_count = 0
        self.cancelled = False

        # 按音频时长分类文件 (秒)
        self.duration_categories = {
            "ultra_short_0-5s": (0, 5),  # 0-5秒 (音效、提示音)
            "short_5-15s": (5, 15),  # 5-15秒 (短音效、通知音)
            "medium_15-60s": (15, 60),  # 15-60秒 (循环音乐、短背景音)
            "long_60-300s": (60, 300),  # 1-5分钟 (完整音乐、长背景音)
            "ultra_long_300s+": (300, float('inf'))  # 5分钟+ (长音乐、语音)
        }

        # 按文件大小分类 (字节)
        self.size_categories = {
            "ultra_small_0-50KB": (0, 50 * 1024),  # 0-50KB
            "small_50-200KB": (50 * 1024, 200 * 1024),  # 50KB-200KB
            "medium_200KB-1MB": (200 * 1024, 1024 * 1024),  # 200KB-1MB
            "large_1MB-5MB": (1024 * 1024, 5 * 1024 * 1024),  # 1MB-5MB
            "ultra_large_5MB+": (5 * 1024 * 1024, float('inf'))  # 5MB+
        }

        # 为每个类别创建目录
        self.category_dirs = {}

        # 根据分类方法选择要使用的类别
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
        """查找需要处理的文件 - 使用os.scandir优化性能"""
        files_to_process = []
        output_path_norm = os.path.normpath(self.output_dir)
        audio_path_norm = os.path.normpath(self.audio_dir)
        mesh_output_path_norm = os.path.normpath(os.path.join(self.base_dir, "extracted_meshes"))
        asset_output_path_norm = os.path.normpath(os.path.join(self.base_dir, "extracted_assets"))

        def scan_directory(dir_path):
            """递归扫描目录"""
            try:
                with os.scandir(dir_path) as entries:
                    for entry in entries:
                        # 如果当前条目是目录
                        if entry.is_dir():
                            # 如果目录不是输出目录和Audio目录
                            entry_path_norm = os.path.normpath(entry.path)
                            if (output_path_norm not in entry_path_norm and 
                                audio_path_norm not in entry_path_norm and
                                mesh_output_path_norm not in entry_path_norm and
                                asset_output_path_norm not in entry_path_norm):
                                scan_directory(entry.path)
                        elif entry.is_file():
                            # 如果文件名中不包含关键字且不以.ogg结尾
                            name = entry.name
                            if self.keyword not in name and not name.endswith('.ogg'):
                                # 使用stat获取文件大小而不是打开文件
                                try:
                                    stat_info = entry.stat()
                                    if stat_info.st_size >= 10:  # 如果文件大小至少为10字节
                                        files_to_process.append(entry.path)
                                except OSError:
                                    # 忽略无法访问的文件
                                    pass
            except (PermissionError, OSError):
                # 忽略无法访问的目录
                pass

        # 开始扫描
        scan_directory(self.base_dir)
        return files_to_process

    def process_files(self) -> Dict[str, Any]:
        """处理目录中的文件"""
        # 扫描文件并记录开始时间
        start_time = time.time()
        print(f"\n• {lang.get('scanning_files')}")

        # 查找要处理的文件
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

        # 重置统计信息
        self.stats.reset()
        self.hash_cache.clear()
        self.processed_count = 0
        self.cancelled = False

        # 处理文件
        processing_start = time.time()
        print(f"\n• {lang.get('processing_with_threads', self.num_threads)}")

        # 创建一个工作队列和一个结果队列
        work_queue = queue.Queue()

        # 填充工作队列
        for file_path in files_to_process:
            work_queue.put(file_path)

        # 创建工作线程
        def worker():
            while not self.cancelled:
                try:
                    # 从队列获取项目，如果队列为空5秒则退出
                    file_path = work_queue.get(timeout=5)
                    try:
                        self.process_file(file_path)
                    finally:
                        work_queue.task_done()
                        # 更新进度
                        self.processed_count += 1
                except queue.Empty:
                    break
                except Exception:
                    # 确保任何一个任务的失败不会中断整个处理
                    pass

        # 启动工作线程
        threads = []
        for _ in range(self.num_threads):
            thread = threading.Thread(target=worker)
            thread.daemon = True
            thread.start()
            threads.append(thread)

        # 等待所有工作完成
        try:
            # 主线程等待工作完成
            work_queue.join()
        except KeyboardInterrupt:
            # 允许用户中断处理
            self.cancelled = True
            print("\n操作被用户取消.")

        # 如果提取历史记录可用，保存它
        if self.download_history:
            self.download_history.save_history()

        # 计算结果统计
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
        """处理单个文件并提取音频"""
        if self.cancelled:
            return False

        try:
            # 计算文件哈希
            file_hash = self._get_file_hash(file_path)

            # 如果文件已经处理过了，则跳过
            if self.download_history and self.download_history.is_processed(file_hash):
                self.stats.increment('already_processed')
                return False

            # 尝试读取文件内容
            file_content = self._extract_ogg_content(file_path)
            if not file_content:
                return False

            # 确保是合法的OGG文件头
            if not self._is_valid_ogg(file_content):
                return False

            # 计算内容哈希以检测重复
            content_hash = hashlib.md5(file_content).hexdigest()
            if self.hash_cache.is_duplicate(content_hash):
                self.stats.increment('duplicate_files')
                return False

            # 保存文件
            output_path = self._save_ogg_file(file_path, file_content)
            if output_path:
                # 成功保存文件，增加处理计数
                self.stats.increment('processed_files')

                # 如果可用，将哈希添加到提取历史记录
                if self.download_history:
                    self.download_history.add_hash(file_hash)

                return True

            return False

        except Exception as e:
            # 增加错误计数
            self.stats.increment('error_files')
            # 将错误写入日志
            self._log_error(file_path, str(e))
            return False

    def _extract_ogg_content(self, file_path: str) -> Optional[bytes]:
        """提取文件中的OGG内容
        
        提取流程:
        1. 定位原始文件：从Roblox缓存目录中读取文件
        2. 文件识别：通过读取前2048字节检查是否包含OggS头部标识
        3. 提取音频数据：找到OggS头部在文件中的位置，从该位置开始截取剩余所有数据
        4. 保存文件：将提取的数据保存为带有.ogg扩展名的新文件
        """
        try:
            # 使用二进制模式打开文件
            with open(file_path, 'rb') as f:
                # 读取前2048字节检查OGG头
                header_chunk = f.read(2048)
                
                # 查找OggS头部标识
                ogg_start = header_chunk.find(b'OggS')
                
                if ogg_start >= 0:
                    # 如果在前2048字节中找到了OggS头部，重置文件指针到头部位置
                    f.seek(ogg_start)
                    # 从该位置开始截取剩余所有数据
                    return f.read()
                
                # 如果前2048字节中没有找到OggS头部，检查整个文件
                f.seek(0)
                content = f.read()
                
                # 查找OggS标记
                ogg_start = content.find(b'OggS')
                if ogg_start >= 0:
                    # 从OggS头部位置开始截取剩余所有数据
                    return content[ogg_start:]
                
                # 尝试作为gzip解压
                try:
                    if gzip is None:
                        import_libs()
                    # 尝试解压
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
        """检查内容是否为有效的OGG文件"""
        # 检查OGG文件头
        return content[:4] == b'OggS'

    def _get_audio_duration(self, file_path: str) -> float:
        """获取音频文件的时长（秒）"""
        try:
            if subprocess is None:
                import_libs()

            subprocess_flags = 0
            if os.name == 'nt':  # Windows
                subprocess_flags = subprocess.CREATE_NO_WINDOW

            # 使用ffprobe获取音频时长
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

            return 0.0  # 默认时长为0，会被分类到最短的类别
        except Exception:
            return 0.0  # 如果获取失败，默认为0秒

    def _get_duration_category(self, file_path: str, duration: Optional[float] = None) -> str:
        """根据音频时长确定类别"""
        if duration is None:
            duration = self._get_audio_duration(file_path)

        for category, (min_duration, max_duration) in self.duration_categories.items():
            if min_duration <= duration < max_duration:
                return category

        # 默认类别：如果没有匹配项，分配到第一个类别
        return next(iter(self.duration_categories.keys()))

    def _get_size_category(self, file_size: int) -> str:
        """根据文件大小确定类别"""
        for category, (min_size, max_size) in self.size_categories.items():
            if min_size <= file_size < max_size:
                return category

        # 默认类别：如果没有匹配项，分配到第一个类别
        return next(iter(self.size_categories.keys()))

    def _save_ogg_file(self, source_path: str, content: bytes) -> Optional[str]:
        """保存提取的OGG文件 - 使用更高效的文件写入"""
        try:
            # Reserve a stable numeric name before writing the temporary audio file.
            sequence_number = self._reserve_output_number()
            temp_name = f"temp_{sequence_number:05d}.ogg"
            temp_path = os.path.join(self.output_dir, temp_name)

            # 保存临时文件
            with open(temp_path, 'wb', buffering=1024 * 8) as f:
                f.write(content)

            # Read duration once for both classification and the output filename.
            duration = self._get_audio_duration(temp_path)

            # 确定分类类别
            if self.classification_method == ClassificationMethod.DURATION:
                # 按时长分类
                category = self._get_duration_category(temp_path, duration)
            else:
                # 按大小分类
                file_size = len(content)
                category = self._get_size_category(file_size)

            output_dir = self.category_dirs[category]

            # Use a readable sequence and duration instead of a randomized name.
            total_seconds = max(0, int(round(duration)))
            minutes, seconds = divmod(total_seconds, 60)
            asset_suffix = _asset_id_suffix(_asset_id_for_cache_file(source_path))
            output_name = f"{sequence_number:05d}-{minutes:02d}M-{seconds:02d}S{asset_suffix}.ogg"
            output_path = os.path.join(output_dir, output_name)

            # 移动文件到正确的类别目录
            if shutil is None:
                import_libs()
            shutil.move(temp_path, output_path)

            return output_path

        except Exception as e:
            # 如果处理失败，删除临时文件
            if 'temp_path' in locals() and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
            self._log_error(source_path, f"Failed to save file: {str(e)}")
            return None

    def _get_file_hash(self, file_path: str) -> str:
        """计算文件的哈希值"""
        # 使用文件路径和修改时间作为简单哈希，避免读取文件内容
        try:
            file_stat = os.stat(file_path)
            return hashlib.md5(f"{file_path}_{file_stat.st_size}_{file_stat.st_mtime}".encode()).hexdigest()
        except Exception:
            # 如果无法获取文件信息，使用文件路径
            return hashlib.md5(file_path.encode()).hexdigest()

    def _log_error(self, file_path: str, error_message: str) -> None:
        """记录处理错误 - 使用缓冲写入"""
        try:
            log_file = os.path.join(self.logs_dir, "extraction_errors.log")
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.file_lock:
                with open(log_file, 'a', encoding='utf-8', buffering=8192) as f:
                    f.write(f"[{timestamp}] {file_path}: {error_message}\n")
        except Exception:
            pass  # 如果日志记录失败，则没有太大影响

    def create_readme(self) -> None:
        """创建README文件解释音频类别"""
        # 方法已移除，不再创建README文件
        pass


def open_directory(path: str) -> bool:
    """在文件资源管理器/Finder中打开目录"""
    try:
        if os.name == 'nt':  # Windows
            os.startfile(path)
        elif os.name == 'posix':  # macOS, Linux
            if sys.platform == 'darwin':  # macOS
                subprocess.call(['open', path])
            else:  # Linux
                subprocess.call(['xdg-open', path])
        return True
    except Exception:
        return False


def is_ffmpeg_available() -> bool:
    """检查FFmpeg是否可用"""
    try:
        if subprocess is None:
            import_libs()

        subprocess_flags = 0
        if os.name == 'nt':  # Windows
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
    """日志处理类，用于记录消息到PyQt的TextEdit控件"""

    def __init__(self, text_edit):
        self.text_edit = text_edit
        # 注册到中央日志系统
        CentralLogHandler.getInstance().register_text_edit(text_edit)

    def info(self, message: str):
        """记录信息消息"""
        CentralLogHandler.getInstance().add_log(message)

    def success(self, message: str):
        """记录成功消息"""
        CentralLogHandler.getInstance().add_log(message, "✓ ")

    def warning(self, message: str):
        """记录警告消息"""
        CentralLogHandler.getInstance().add_log(message, "⚠ ")

    def error(self, message: str):
        """记录错误消息"""
        CentralLogHandler.getInstance().add_log(message, "✗ ")


# ====== PyQt5 实现部分 ======

class ExtractionWorker(QThread):
    """音频提取工作线程"""
    progressUpdated = pyqtSignal(int, int, float, float)  # 进度更新信号(当前进度, 总数, 已用时间, 速度)
    finished = pyqtSignal(dict)  # 完成信号(结果字典)
    logMessage = pyqtSignal(str, str)  # 日志消息信号(消息, 类型)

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
        """运行线程：提取音频文件"""
        try:
            # 更新状态
            self.logMessage.emit(lang.get('scanning_files'), 'info')

            # 创建提取器
            start_time = time.time()
            extractor = RobloxAudioExtractor(
                self.base_dir,
                self.num_threads,
                "oggs",
                self.download_history,
                self.classification_method,
                self.custom_output_dir  # 传入自定义输出路径
            )

            # 设置取消检查函数
            extractor.cancelled = lambda: self.is_cancelled

            # 查找要处理的文件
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

            # 创建一个用于更新进度的函数
            original_process_file = extractor.process_file

            def process_file_with_progress(file_path):
                result = original_process_file(file_path)
                self.processed_count += 1
                elapsed = time.time() - start_time
                speed = self.processed_count / elapsed if elapsed > 0 else 0
                progress = min(100, int((self.processed_count / self.total_files) * 100))
                self.progressUpdated.emit(self.processed_count, self.total_files, elapsed, speed)
                return result

            # 替换原始方法
            extractor.process_file = process_file_with_progress

            # 处理文件
            self.logMessage.emit(lang.get('processing_with_threads', self.num_threads), 'info')

            # 进行处理
            extraction_result = extractor.process_files()

            # 确保历史记录被保存 - 修复：强制保存历史记录
            if self.download_history:
                try:
                    self.download_history.save_history()
                    self.logMessage.emit(f"History saved: {self.download_history.get_history_size()} files", 'info')
                except Exception as e:
                    self.logMessage.emit(f"Failed to save history: {str(e)}", 'error')

            # 设置结果
            extraction_result["success"] = True
            self.finished.emit(extraction_result)

        except Exception as e:
            self.logMessage.emit(lang.get('error_occurred', str(e)), 'error')
            traceback.print_exc()
            self.finished.emit({"success": False, "error": str(e)})

    def cancel(self):
        """取消操作"""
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
                creationflags=getattr(process, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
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
    """缓存清理工作线程"""
    finished = pyqtSignal(bool, int, int, str)  # 完成信号(成功?, 清理数量, 总数, 错误信息)
    progressUpdated = pyqtSignal(int, int)  # 进度更新信号(当前, 总数)

    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.is_cancelled = False

    def run(self):
        """运行线程：清理缓存"""
        try:
            # 计数器
            total_files = 0
            cleared_files = 0
            processed_files = 0

            # 需要排除的文件夹
            exclude_dirs = {'extracted_oggs', 'extracted_meshes', 'extracted_assets', 'cacheassets'}
            files_to_process = []

            # 首先扫描所有文件
            for root, dirs, files in os.walk(self.directory):
                # 跳过排除的目录
                if any(excluded in root.lower() for excluded in exclude_dirs):
                    continue

                for file in files:
                    file_path = os.path.join(root, file)
                    total_files += 1
                    files_to_process.append(file_path)

            # 处理文件
            for file_path in files_to_process:
                if self.is_cancelled:
                    break

                try:
                    # 读取文件的前8KB内容
                    with open(file_path, 'rb') as f:
                        content = f.read(8192)

                    # 检查OGG文件头或其他标识
                    if (b'OggS' in content or  # OGG标识
                            b'.ogg' in content.lower() or  # .ogg扩展名
                            b'audio' in content.lower() or  # 音频关键字
                            b'sound' in content.lower()):  # 声音关键字

                        # 删除文件
                        os.remove(file_path)
                        cleared_files += 1

                except (IOError, OSError, PermissionError):
                    pass

                # 更新进度
                processed_files += 1
                self.progressUpdated.emit(processed_files, total_files)

            # 返回结果
            self.finished.emit(True, cleared_files, total_files, "")

        except Exception as e:
            self.finished.emit(False, 0, 0, str(e))
    def cancel(self):
        """取消操作"""
        self.is_cancelled = True


# 响应式功能特色组件
class ResponsiveFeatureItem(QWidget):
    """响应式功能特色项目组件"""

    def __init__(self, icon, text, parent=None):
        super().__init__(parent)
        self.icon = icon
        self.text = text
        self.setupUI()

    def setupUI(self):
        """设置UI"""
        # 设置大小策略
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumSize(140, 80)
        self.setMaximumSize(220, 80)

        # 创建布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # 图标
        self.icon_widget = IconWidget(self.icon)
        self.icon_widget.setFixedSize(24, 24)

        # 文本
        self.text_label = CaptionLabel(self.text)
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setWordWrap(True)

        # 添加到布局
        layout.addWidget(self.icon_widget, 0, Qt.AlignCenter)
        layout.addWidget(self.text_label)


class MainWindow(FluentWindow):
    """主窗口 - 使用FluentWindow而不是自定义标题栏，增强响应式布局"""

    def __init__(self):
        super().__init__()

        # 初始化配置管理器
        self.config_manager = ConfigManager()

        # 初始化语言管理器
        global lang
        lang = LanguageManager(self.config_manager)

        # 初始化中央日志处理器
        CentralLogHandler.getInstance().init_with_config(self.config_manager)

        # 初始化窗口
        self.initWindow()

        # 初始化数据
        self.default_dir = get_roblox_default_dir()
        
        # 创建应用数据目录
        app_data_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        os.makedirs(app_data_dir, exist_ok=True)
        history_file = os.path.join(app_data_dir, "extracted_history.json")
        
        # 初始化提取历史
        self.download_history = ExtractedHistory(history_file)
        
        # 初始化工作线程
        self.extraction_worker = None
        self.cache_clear_worker = None
        self.mesh_extraction_worker = None
        self.asset_extraction_workers = {}
        self.asset_extraction_ui = {}
        
        # 初始化UI
        self.initUI()
        
        # 显示欢迎消息
        self.add_welcome_message()
        
        # 应用保存的主题设置
        self.applyThemeFromConfig()
        
        # 应用响应式布局到所有界面
        self.applyResponsiveLayoutToAllInterfaces()

    def initWindow(self):
        """初始化窗口设置"""
        # 设置窗口标题和大小
        self.setWindowTitle(lang.get("title"))
        self.resize(990, 700)

        # 设置最小窗口大小
 
        self.setMinimumSize(750, 570)

        self.setMinimumSize(720, 570)
   

        # 设置自动主题
        setTheme(Theme.AUTO)

        # 设置窗口图标
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                self.setWindowIcon(QIcon(icon_path))
        except Exception as e:
            print(f"无法设置窗口图标: {e}")

        # 设置窗口特效和背景
        self.setWindowBackground()

    def setWindowBackground(self):
        """设置窗口背景，确保深色模式正确显示"""
        # 为主窗口设置深色背景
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
        """从配置文件应用主题设置"""
        try:
            # 获取主题设置
            theme_setting = self.config_manager.get("theme", "dark")
            
            # 更新中央日志处理器的主题设置
            CentralLogHandler.getInstance().set_theme(theme_setting)
            
            # 确保在启动时同步配置到PyQt-Fluent-Widgets
            self.config_manager.sync_theme_to_qfluent()
            
            # 使用延迟调用来应用主题，避免在字典迭代过程中修改字典
            QTimer.singleShot(10, lambda: self._safelyApplyTheme(theme_setting))
        except Exception as e:
            print(f"应用主题配置时出错: {e}")
    
    def _safelyApplyTheme(self, theme_setting):
        """安全地应用主题设置"""
        try:
            # 应用主题模式
            if theme_setting == "light":
                setTheme(Theme.LIGHT)
            elif theme_setting == "dark":
                setTheme(Theme.DARK)
            else:  # auto
                setTheme(Theme.AUTO)
            
            # 应用主题颜色
            try:
                # 确保 setThemeColor 函数可用
                if 'setThemeColor' in globals():
                    use_custom_color = self.config_manager.get("use_custom_theme_color", False)
                    if use_custom_color:
                        theme_color = self.config_manager.get("theme_color", "#0078d4")
                        setThemeColor(QColor(theme_color))
                    else:
                        setThemeColor(QColor("#0078d4"))  # 默认蓝色
                else:
                    print("警告: setThemeColor 函数不可用，跳过主题颜色设置")
            except Exception as e:
                print(f"应用主题颜色时出错: {e}")

            # 确保UI已初始化后再更新样式
            QTimer.singleShot(100, self.updateAllStyles)
        except Exception as e:
            print(f"安全应用主题时出错: {e}")

    def initUI(self):
        """初始化UI组件"""
        # 创建主界面
        self.homeInterface = QWidget()
        self.homeInterface.setObjectName("homeInterface")

        self.extractInterface = QWidget()
        self.extractInterface.setObjectName("extractInterface")

        # 添加新的图像和纹理提取界面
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

        # 设置导航 - 使用固定的路由键，而不是翻译后的文本
        self.addSubInterface(self.homeInterface, FluentIcon.HOME, lang.get("home"))
        
        # 添加Extract树形菜单
        extract_tree = self.navigationInterface.addItem(
            routeKey="extract",
            icon=FluentIcon.DOWNLOAD,
            text=lang.get("extract"),
            onClick=None,
            selectable=False,
            position=NavigationItemPosition.TOP
        )
        
        # 先确保接口被添加到堆叠窗口小部件
        self.stackedWidget.addWidget(self.extractInterface)
        
        # 添加子菜单项
        self.navigationInterface.addItem(
            routeKey=self.extractInterface.objectName(),
            icon=FluentIcon.MUSIC,
            text=lang.get("extract_audio"),
            onClick=lambda: self.switchTo(self.extractInterface),
            selectable=True,
            position=NavigationItemPosition.TOP,
            parentRouteKey="extract"
        )
        
        # 同样确保其他接口被添加到堆叠窗口小部件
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
        
        # 默认收起Extract树形菜单
        extract_tree.setExpanded(False)
        
        self.addSubInterface(self.clearCacheInterface, FluentIcon.DELETE, lang.get("clear_cache"))
        self.addSubInterface(self.historyInterface, FluentIcon.HISTORY, lang.get("view_history"))

        # 添加底部导航项 - 顺序很重要
        # 先添加bloonkyyrr头像按钮，确保它在设置按钮上方
        try:
            from src.components.avatar import AvatarWidget
            # 设置avatar_widget模块的lang变量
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
            print(f"添加头像组件时出错: {e}")

        # 然后添加设置和关于按钮
        self.addSubInterface(self.settingsInterface, FluentIcon.SETTING, lang.get("settings"),
                             position=NavigationItemPosition.BOTTOM)
        self.addSubInterface(self.aboutInterface, FluentIcon.INFO, lang.get("about"),
                             position=NavigationItemPosition.BOTTOM)

        # 初始化各个界面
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

        # 设置默认界面 - 使用界面对象而不是文本
        self.switchTo(self.homeInterface)

        # 监听界面切换事件
        self.stackedWidget.currentChanged.connect(self.onInterfaceChanged)

    def setupHomeInterface(self):
        """设置主页界面 - 响应式设计优化版本"""
        # 创建滚动区域
        scroll = ScrollArea(self.homeInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 创建主内容容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 20, 20, 20)  # 减少边距以适应小屏幕
        content_layout.setSpacing(15)  # 减少间距

        # 欢迎横幅卡片 - 响应式设计
        welcome_card = CardWidget()
        welcome_card.setMinimumHeight(180)  # 设置最小高度而不是固定高度
        welcome_layout = QVBoxLayout(welcome_card)
        welcome_layout.setContentsMargins(20, 15, 20, 15)  # 减少内边距

        # 横幅内容 - 使用响应式布局
        banner_content = QHBoxLayout()
        banner_content.setSpacing(15)

        # 左侧：文本内容
        text_container = QWidget()
        text_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(8)

        welcome_title = DisplayLabel(lang.get("welcome_message"))
        welcome_title.setObjectName("welcomeTitle")
        welcome_title.setWordWrap(True)  # 允许文本换行

        welcome_subtitle = BodyLabel(lang.get("about_description"))
        welcome_subtitle.setWordWrap(True)
        welcome_subtitle.setObjectName("welcomeSubtitle")

        text_layout.addWidget(welcome_title)
        text_layout.addWidget(welcome_subtitle)

        # 右侧：图标（在小屏幕上隐藏）
        icon_container = QWidget()
        icon_container.setFixedSize(100, 100)
        icon_container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)

        self.home_icon_label = QLabel()
        self.home_icon_label.setAlignment(Qt.AlignCenter)
        self.loadHomeIcon()
        icon_layout.addWidget(self.home_icon_label)

        # 添加到横幅布局
        banner_content.addWidget(text_container, 3)
        banner_content.addWidget(icon_container, 1)

        # 快速操作按钮 - 响应式排列
        action_container = QWidget()
        # 使用FlowLayout替代固定的水平布局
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

        # 组装欢迎卡片
        welcome_layout.addLayout(banner_content)
        welcome_layout.addWidget(action_container)
        content_layout.addWidget(welcome_card)

        # 功能特色卡片 - 使用响应式FlowLayout
        features_card = CardWidget()
        features_layout = QVBoxLayout(features_card)
        features_layout.setContentsMargins(20, 15, 20, 15)
        features_layout.setSpacing(12)

        features_title = SubtitleLabel(lang.get("features"))
        features_title.setObjectName("featuresTitle")
        features_layout.addWidget(features_title)

        # 创建响应式功能特色容器
        features_container = QWidget()
        self.features_flow_layout = FlowLayout(features_container)
        self.features_flow_layout.setSpacing(10)
        self.features_flow_layout.setContentsMargins(0, 0, 0, 0)

        # 功能特色项目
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

        # 信息行 - 响应式网格布局
        info_container = QWidget()
        info_grid = QGridLayout(info_container)
        info_grid.setSpacing(15)
        info_grid.setContentsMargins(0, 0, 0, 0)

        # 系统信息卡片
        system_card = CardWidget()
        system_card.setMinimumWidth(250)  # 设置最小宽度
        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(20, 15, 20, 15)

        system_title = StrongBodyLabel(lang.get("system_info"))
        system_layout.addWidget(system_title)

        # 系统信息项目
        cpu_info = f"{lang.get('cpu_cores')}: {multiprocessing.cpu_count()}"
        recommended_threads = f"{lang.get('recommended_threads')}: {min(32, multiprocessing.cpu_count() * 2)}"
        ffmpeg_status = f"{lang.get('ffmpeg_status')}: {lang.get('available') if is_ffmpeg_available() else lang.get('not_available')}"

        system_layout.addWidget(CaptionLabel(cpu_info))
        system_layout.addWidget(CaptionLabel(recommended_threads))
        system_layout.addWidget(CaptionLabel(ffmpeg_status))

        # 目录信息卡片
        dir_card = CardWidget()
        dir_card.setMinimumWidth(250)  # 设置最小宽度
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

        # 添加到网格布局（响应式排列）
        info_grid.addWidget(system_card, 0, 0)
        info_grid.addWidget(dir_card, 0, 1)

        # 设置列拉伸，使卡片能够平均分配空间
        info_grid.setColumnStretch(0, 1)
        info_grid.setColumnStretch(1, 1)

        content_layout.addWidget(info_container)

        # 最近活动日志卡片
        log_card = CardWidget()
        log_card.setMinimumHeight(200)  # 使用最小高度而不是固定高度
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

        # 添加伸缩空间
        content_layout.addStretch()

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.homeInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 应用样式
        self.setHomeStyles()

        # 连接窗口大小改变事件来优化布局
        self.resizeEvent = self._create_responsive_resize_handler(self.resizeEvent)

    def _create_responsive_resize_handler(self, original_resize_event):
        """创建响应式调整大小处理程序"""

        def responsive_resize_event(event):
            # 调用原始的调整大小事件
            if original_resize_event:
                original_resize_event(event)

            # 响应式调整
            if hasattr(self, 'homeInterface'):
                self._adjust_responsive_layout(event.size().width())

        return responsive_resize_event

    def _adjust_responsive_layout(self, window_width):
        """根据窗口宽度调整响应式布局"""
        try:
            # 断点设置
            MOBILE_BREAKPOINT = 600
            TABLET_BREAKPOINT = 900

            # 调整功能特色项目的大小和排列
            if hasattr(self, 'features_flow_layout'):
                # 根据窗口宽度调整FlowLayout的项目大小
                for i in range(self.features_flow_layout.count()):
                    item = self.features_flow_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        if isinstance(widget, ResponsiveFeatureItem):
                            if window_width < MOBILE_BREAKPOINT:
                                # 移动设备：更小的项目
                                widget.setMinimumSize(120, 70)
                                widget.setMaximumSize(180, 70)
                            elif window_width < TABLET_BREAKPOINT:
                                # 平板设备：中等大小
                                widget.setMinimumSize(140, 75)
                                widget.setMaximumSize(200, 75)
                            else:
                                # 桌面设备：正常大小
                                widget.setMinimumSize(160, 80)
                                widget.setMaximumSize(220, 80)

            # 在小屏幕上隐藏图标
            if hasattr(self, 'home_icon_label'):
                icon_container = self.home_icon_label.parent()
                if icon_container:
                    if window_width < MOBILE_BREAKPOINT:
                        icon_container.hide()
                    else:
                        icon_container.show()

        except Exception as e:
            # 静默处理异常，避免影响UI正常运行
            pass

    def loadHomeIcon(self):
        """加载主页图标"""
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                pixmap = QPixmap(icon_path)
                scaled_pixmap = pixmap.scaled(
                    80, 80,  # 减小图标尺寸
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.home_icon_label.setPixmap(scaled_pixmap)
            else:
                # 使用默认文字
                self.home_icon_label.setText("♪")
                font = QFont()
                font.setPointSize(36)  # 减小字体
                self.home_icon_label.setFont(font)
                self.home_icon_label.setAlignment(Qt.AlignCenter)
        except Exception as e:
            print(f"无法加载主页图标: {e}")

    def setHomeStyles(self):
        """设置主页样式"""
        # 检查当前主题并设置相应样式
        theme = self.config_manager.get("theme", "dark")

        if theme == "light":
            # 浅色模式样式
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
            # 深色模式样式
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
        """设置提取音频界面"""
        # 创建滚动区域
        scroll = ScrollArea(self.extractInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 主内容容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 目录选择卡片
        dir_card = CardWidget()
        dir_card_layout = QVBoxLayout(dir_card)
        dir_card_layout.setContentsMargins(20, 15, 20, 15)
        dir_card_layout.setSpacing(15)

        dir_title = StrongBodyLabel(lang.get("directory"))
        dir_card_layout.addWidget(dir_title)

        # 目录输入行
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

        # 添加目录提示
        dir_hint = CaptionLabel(f"{lang.get('default_dir')}: {self.default_dir}")
        dir_hint.setWordWrap(True)
        dir_card_layout.addWidget(dir_hint)

        content_layout.addWidget(dir_card)

        # 分类方法卡片
        classification_card = CardWidget()
        class_card_layout = QVBoxLayout(classification_card)
        class_card_layout.setContentsMargins(20, 15, 20, 15)
        class_card_layout.setSpacing(15)

        class_title = StrongBodyLabel(lang.get("classification_method"))
        class_card_layout.addWidget(class_title)

        # 分类方法选择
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

        # FFmpeg警告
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

        # 分类信息标签
        self.classInfoLabel = CaptionLabel(lang.get("info_duration_categories"))
        self.classInfoLabel.setWordWrap(True)
        class_card_layout.addWidget(self.classInfoLabel)

        # 连接分类方法选择事件
        self.durationRadio.toggled.connect(self.updateClassificationInfo)

        content_layout.addWidget(classification_card)

        # 处理选项卡片
        options_card = CardWidget()
        options_card_layout = QVBoxLayout(options_card)
        options_card_layout.setContentsMargins(20, 15, 20, 15)
        options_card_layout.setSpacing(15)

        options_title = StrongBodyLabel(lang.get("processing_info"))
        options_card_layout.addWidget(options_title)

        # 线程数设置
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

        # 添加处理提示
        info_list = [
            lang.get("info_skip_downloaded")
        ]

        for info in info_list:
            info_label = CaptionLabel(f"• {info}")
            info_label.setWordWrap(True)
            options_card_layout.addWidget(info_label)

        content_layout.addWidget(options_card)

        # 操作控制卡片
        control_card = CardWidget()
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(25, 20, 25, 20)
        control_layout.setSpacing(15)

        # 进度显示
        progress_layout = QVBoxLayout()

        # 进度条
        self.progressBar = ProgressBar()
        self.progressBar.setValue(0)
        self.progressBar.setTextVisible(True)

        # 进度信息
        self.progressLabel = CaptionLabel(lang.get("ready"))
        self.progressLabel.setAlignment(Qt.AlignCenter)

        progress_layout.addWidget(self.progressBar)
        progress_layout.addWidget(self.progressLabel)

        # 操作按钮
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        self.extractButton = PrimaryPushButton(FluentIcon.DOWNLOAD, lang.get("start_extraction"))
        self.extractButton.setFixedHeight(40)
        self.extractButton.clicked.connect(self.startExtraction)

        self.cancelButton = PushButton(FluentIcon.CLOSE, lang.get("cancel"))
        self.cancelButton.setFixedHeight(40)
        self.cancelButton.clicked.connect(self.cancelExtraction)
        self.cancelButton.hide()  # 初始隐藏

        button_layout.addWidget(self.extractButton)
        button_layout.addWidget(self.cancelButton)
        button_layout.addStretch()

        control_layout.addLayout(progress_layout)
        control_layout.addLayout(button_layout)
        content_layout.addWidget(control_card)

        # 日志区域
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

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.extractInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 创建日志处理器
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
        """设置网格导出界面"""
        scroll = ScrollArea(self.extractRbxmInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 说明卡片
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

        # 源文件卡片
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

        # 导出格式卡片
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

        # 操作控制卡片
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

        # 日志区域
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
        """选择单个 RBXM 模型文件"""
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
        """选择包含模型的文件夹"""
        start_dir = self.config_manager.get("last_mesh_dir", "") or self.default_dir
        directory = QFileDialog.getExistingDirectory(self, lang.get("select_rbxm_folder"), start_dir)
        if directory:
            self.rbxmSourceInput.setText(directory)
            self.config_manager.set("last_mesh_dir", directory)

    def startRbxmExport(self):
        """开始导出网格"""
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
        """取消网格导出"""
        if getattr(self, "mesh_worker", None) and self.rbxm_worker.isRunning():
            self.rbxm_worker.cancel()
            self.rbxmCancelButton.hide()
            self.rbxmExportButton.show()
            self.rbxmProgressBar.setValue(0)
            self.rbxmProgressLabel.setText(lang.get("ready"))
            self.handleRbxmLog(lang.get("canceled_by_user"), "warning")

    def updateRbxmProgress(self, current, total):
        """更新网格导出进度"""
        progress = min(100, int((current / total) * 100)) if total else 0
        self.rbxmProgressBar.setValue(progress)

        status_text = f"{progress}% - {current}/{total}"
        self.rbxmProgressLabel.setText(status_text)

        if hasattr(self, "meshStateTooltip"):
            self.rbxmStateTooltip.setContent(status_text)

    def handleRbxmLog(self, message, level="info"):
        """处理网格导出日志"""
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
        """网格导出完成处理"""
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
                        if os.name == "nt":
                            os.startfile(target)
                        elif sys.platform == "darwin":
                            subprocess.Popen(["open", target])
                        else:
                            subprocess.Popen(["xdg-open", target])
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
        # 与Extract界面保持一致的边距和间隔
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 缓存信息卡片
        info_card = CardWidget()
        info_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(20, 15, 20, 15)
        info_layout.setSpacing(12)
        content_layout.addWidget(info_card)

        # 标题
        info_title = TitleLabel(lang.get("clear_cache"))
        info_layout.addWidget(info_title)

        # 描述
        desc_label = BodyLabel(lang.get("cache_description"))
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label)

        # 缓存位置信息
        location_row = QHBoxLayout()
        location_icon = IconWidget(FluentIcon.FOLDER)
        location_icon.setFixedSize(20, 20)
        location_label = StrongBodyLabel(lang.get("cache_location"))
        location_row.addWidget(location_icon)
        location_row.addWidget(location_label)
        location_row.addStretch()

        info_layout.addLayout(location_row)

        # 缓存路径
        cache_path_label = CaptionLabel(self.default_dir)
        cache_path_label.setWordWrap(True)
        cache_path_label.setStyleSheet(
            "QLabel { background-color: rgba(255, 255, 255, 0.05); padding: 8px; border-radius: 4px; }")
        info_layout.addWidget(cache_path_label)

        # 快速操作按钮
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


        # 操作控制卡片
        control_card = CardWidget()
        control_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        control_layout = QVBoxLayout(control_card)
        control_layout.setContentsMargins(25, 20, 25, 20)
        control_layout.setSpacing(15)
        content_layout.addWidget(control_card)

        # 进度显示
        progress_layout = QVBoxLayout()
        self.cacheProgressBar = ProgressBar()
        self.cacheProgressBar.setValue(0)
        self.cacheProgressBar.setTextVisible(True)
        self.cacheProgressLabel = CaptionLabel(lang.get("ready"))
        self.cacheProgressLabel.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.cacheProgressBar)
        progress_layout.addWidget(self.cacheProgressLabel)

        control_layout.addLayout(progress_layout)

        # 操作按钮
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

        # 日志区域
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

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.clearCacheInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 创建日志处理器
        self.cacheLogHandler = LogHandler(self.cacheLogText)

        # 应用样式
        self.setCacheStyles()

    def setCacheStyles(self):
        """设置缓存界面样式"""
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
        """设置历史记录界面"""
        # 创建滚动区域
        scroll = ScrollArea(self.historyInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 主内容容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 历史统计卡片
        stats_card = CardWidget()
        stats_card.setMaximumHeight(220)  # 限制最大高度，防止异常放大
        stats_layout = QVBoxLayout(stats_card)
        stats_layout.setContentsMargins(25, 20, 25, 20)
        stats_layout.setSpacing(15)

        # 标题
        stats_title = TitleLabel(lang.get("history_stats"))
        stats_title.setObjectName("historyTitle")
        stats_layout.addWidget(stats_title)

        # 统计信息
        history_size = self.download_history.get_history_size()

        # 文件数量显示
        count_row = QHBoxLayout()
        count_icon = IconWidget(FluentIcon.DOCUMENT)
        count_icon.setFixedSize(24, 24)
        self.historyCountLabel = SubtitleLabel(lang.get("files_recorded", history_size))
        self.historyCountLabel.setObjectName("historyCount")

        count_row.addWidget(count_icon)
        count_row.addWidget(self.historyCountLabel)
        count_row.addStretch()

        stats_layout.addLayout(count_row)

        # 历史文件位置标签（固定显示）
        self.historyLocationLabel = CaptionLabel("")
        self.historyLocationLabel.setWordWrap(True)
        self.historyLocationLabel.setStyleSheet(
            "QLabel { background-color: rgba(255, 255, 255, 0.05); padding: 8px; border-radius: 4px; }")
        stats_layout.addWidget(self.historyLocationLabel)

        # 根据是否有历史记录来更新位置标签
        if history_size > 0:
            history_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "extracted_history.json")
            self.historyLocationLabel.setText(lang.get("history_file_location", history_file))
            self.historyLocationLabel.show()
        else:
            self.historyLocationLabel.hide()

        # 操作按钮行
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        button_layout.setContentsMargins(0, 10, 0, 0)

        # 清除历史按钮（始终显示）
        self.clearHistoryButton = PrimaryPushButton(FluentIcon.DELETE, lang.get("clear_history"))
        self.clearHistoryButton.setFixedHeight(40)
        self.clearHistoryButton.clicked.connect(self.clearHistory)
        button_layout.addWidget(self.clearHistoryButton)

        # 查看历史文件按钮（根据条件显示）
        self.viewHistoryButton = PushButton(FluentIcon.VIEW, lang.get("view_history_file"))
        self.viewHistoryButton.setFixedHeight(40)
        self.viewHistoryButton.clicked.connect(
            lambda: open_directory(os.path.dirname(self.download_history.history_file)))
        button_layout.addWidget(self.viewHistoryButton)

        # 根据是否有历史记录来显示/隐藏查看按钮
        if history_size > 0:
            self.viewHistoryButton.show()
        else:
            self.viewHistoryButton.hide()

        button_layout.addStretch()
        stats_layout.addLayout(button_layout)

        content_layout.addWidget(stats_card)

        # 历史记录概览卡片（固定结构）
        self.historyOverviewCard = CardWidget()
        self.historyOverviewCard.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)  # 关键：自适应宽度
        self.historyOverviewCard.setMaximumHeight(120)
        overview_layout = QVBoxLayout(self.historyOverviewCard)
        overview_layout.setContentsMargins(20, 15, 20, 15)

        overview_title = StrongBodyLabel(lang.get("history_overview"))
        overview_layout.addWidget(overview_title)

        self.historyStatsLabel = CaptionLabel("")
        overview_layout.addWidget(self.historyStatsLabel)

        # 添加弹性空间
        overview_layout.addStretch()

        content_layout.addWidget(self.historyOverviewCard)

        # 日志区域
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

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.historyInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 创建日志处理器
        self.historyLogHandler = LogHandler(self.historyLogText)

        # 应用样式
        self.setHistoryStyles()

    def updateHistoryOverview(self, history_size):
        """更新历史概览信息"""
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
        """界面切换事件处理"""
        try:
            current_widget = self.stackedWidget.widget(index)
            # 如果切换到历史界面，刷新数据
            if current_widget == self.historyInterface:
                self.refreshHistoryInterface()
            # 如果切换到提取界面，更新线程数设置
            elif current_widget == self.extractInterface:
                # 从配置中读取默认线程数并更新界面
                default_threads = self.config_manager.get("threads", min(32, multiprocessing.cpu_count() * 2))
                if hasattr(self, 'threadsSpinBox'):
                    self.threadsSpinBox.setValue(default_threads)
        except Exception as e:
            pass

    def setupHistoryButtons(self, history_size):
        """设置历史界面的按钮"""
        # 清除旧布局
        if self.historyButtonContainer.layout():
            while self.historyButtonContainer.layout().count():
                child = self.historyButtonContainer.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

        # 创建新布局
        button_layout = QHBoxLayout(self.historyButtonContainer)
        button_layout.setSpacing(15)
        button_layout.setContentsMargins(0, 0, 0, 0)

        # 清除历史按钮（始终显示）
        self.clearHistoryButton = PrimaryPushButton(FluentIcon.DELETE, lang.get("clear_history"))
        self.clearHistoryButton.setFixedHeight(40)
        self.clearHistoryButton.clicked.connect(self.clearHistory)
        button_layout.addWidget(self.clearHistoryButton)

        # 查看历史文件按钮（仅当有文件时显示）
        if history_size > 0:
            view_history_btn = PushButton(FluentIcon.VIEW, lang.get("view_history_file"))
            view_history_btn.setFixedHeight(40)
            view_history_btn.clicked.connect(
                lambda: open_directory(os.path.dirname(self.download_history.history_file)))
            button_layout.addWidget(view_history_btn)

        button_layout.addStretch()

    def refreshHistoryInterface(self):
        """刷新历史界面显示"""
        try:
            # 获取最新的历史记录数量
            history_size = self.download_history.get_history_size()

            # 更新计数显示
            if hasattr(self, 'historyCountLabel'):
                self.historyCountLabel.setText(lang.get("files_recorded", history_size))

            # 更新位置标签
            if hasattr(self, 'historyLocationLabel'):
                if history_size > 0:
                    history_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor",
                                                "extracted_history.json")
                    self.historyLocationLabel.setText(lang.get("history_file_location", history_file))
                    self.historyLocationLabel.show()
                else:
                    self.historyLocationLabel.hide()

            # 更新查看按钮的显示/隐藏
            if hasattr(self, 'viewHistoryButton'):
                if history_size > 0:
                    self.viewHistoryButton.show()
                else:
                    self.viewHistoryButton.hide()

            # 更新概览信息
            if hasattr(self, 'updateHistoryOverview'):
                self.updateHistoryOverview(history_size)

        except Exception as e:
            print(f"Error refreshing history interface: {e}")

    def setHistoryStyles(self):
        """设置历史界面样式"""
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
        """设置设置界面"""
        # 如果导入了CustomThemeColorCard，设置全局lang变量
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
            
        # 如果导入了VersionCheckCard，设置全局lang变量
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

        # 创建滚动区域
        scroll = ScrollArea(self.settingsInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 主内容容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 应用设置组
        app_group = QWidget()
        app_group_layout = QVBoxLayout(app_group)
        
        # 将标题移动到这里，在Debug模式卡片之前
        group_title = TitleLabel(lang.get("app_settings"))
        app_group_layout.addWidget(group_title)
        
        # Debug模式卡片
        if DebugModeCard is not None:
            try:
                # 设置全局语言变量
                import src.components.cards.Settings.debug_mode_card as debug_mode_card
                debug_mode_card.lang = lang
                
                debug_mode_card = DebugModeCard(
                    parent=self.settingsInterface,
                    lang=lang,
                    config_manager=self.config_manager
                )
                app_group_layout.addWidget(debug_mode_card)
            except Exception as e:
                print(f"添加Debug模式卡片时出错: {e}")
                if hasattr(self, 'settingsLogHandler'):
                    self.settingsLogHandler.error(f"添加Debug模式卡片时出错: {e}")

        # 语言设置卡片
        language_card = CardWidget()
        lang_card_widget = QWidget()
        lang_card_layout = QVBoxLayout(lang_card_widget)
        lang_card_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lang_card_layout.setContentsMargins(20, 15, 20, 15)
        lang_card_layout.setSpacing(15)

        # 然后将 lang_card_widget 添加到 language_card
        language_card_layout = QVBoxLayout(language_card)
        language_card_layout.addWidget(lang_card_widget)

        # 当前语言显示
        current_lang_row = QHBoxLayout()
 
        # 添加语言图标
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

        # 语言选择
        lang_select_row = QHBoxLayout()
        lang_select_label = BodyLabel(lang.get("select_language"))
        self.languageCombo = ComboBox()
        self.languageCombo.addItems(["中文", "English"])
        self.languageCombo.setCurrentText(lang.get_language_name())
        self.languageCombo.setFixedWidth(150)

        lang_select_row.addWidget(lang_select_label)
        lang_select_row.addStretch()
        lang_select_row.addWidget(self.languageCombo)

        lang_card_layout.addLayout(lang_select_row)

        # 应用语言按钮
        apply_lang_layout = QHBoxLayout()
        self.applyLangButton = PrimaryPushButton(FluentIcon.SAVE, lang.get("save"))
        self.applyLangButton.clicked.connect(self.applyLanguage)
        apply_lang_layout.addStretch()
        apply_lang_layout.addWidget(self.applyLangButton)

        lang_card_layout.addLayout(apply_lang_layout)
        app_group_layout.addWidget(language_card)

        # 外观设置卡片
        appearance_card = CardWidget()
        appearance_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)  # 正确
        appearance_card_layout = QVBoxLayout(appearance_card)
        appearance_card_layout.setContentsMargins(20, 15, 20, 15)
        appearance_card_layout.setSpacing(15)

        # 主题选择
        theme_row = QHBoxLayout()
        theme_label = BodyLabel(lang.get("theme_settings"))
        self.themeCombo = ComboBox()
        self.themeCombo.addItems([
            lang.get("theme_dark"),
            lang.get("theme_light"),
            lang.get("theme_system")
        ])

        # 设置当前主题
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
        
        # 添加自定义主题颜色卡片
        if CustomThemeColorCard is not None:
            self.themeColorCard = CustomThemeColorCard(self.config_manager)
            appearance_card_layout.addWidget(self.themeColorCard)
        
        app_group_layout.addWidget(appearance_card)

        # 性能设置卡片
        performance_card = CardWidget()
        performance_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        perf_card_layout = QVBoxLayout(performance_card)  # 正确：定义 perf_card_layout
        perf_card_layout.setContentsMargins(20, 15, 20, 15)
        perf_card_layout.setSpacing(15)

        # 默认线程数设置
        threads_row = QHBoxLayout()
 
        # 添加线程图标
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
        
        # 输出目录设置卡片
        output_card = CardWidget()
        output_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        output_layout = QVBoxLayout(output_card)
        output_layout.setContentsMargins(20, 15, 20, 15)
        output_layout.setSpacing(15)
        
        output_title = StrongBodyLabel(lang.get("output_settings"))
        output_layout.addWidget(output_title)
        
        # 全局输入路径设置
        try:
            # 设置全局语言变量
            import src.components.cards.Settings.global_input_path_card as global_input_path_card
            global_input_path_card.lang = lang
            
            # 直接导入GlobalInputPathCard类
            from src.components.cards.Settings.global_input_path_card import GlobalInputPathCard
            
            # 如果没有设置全局输入路径，则使用默认的Roblox路径
            if not self.config_manager.get("global_input_path", ""):
                default_roblox_dir = get_roblox_default_dir()
                if default_roblox_dir:
                    self.config_manager.set("global_input_path", default_roblox_dir)
                    self.config_manager.save_config()
                    if hasattr(self, 'settingsLogHandler'):
                        self.settingsLogHandler.info(lang.get("default_roblox_path_set", "已设置默认Roblox路径") + f": {default_roblox_dir}")
            
            self.globalInputPathCard = GlobalInputPathCard(self.config_manager)
            # 连接输入路径改变信号到更新路径函数
            self.globalInputPathCard.inputPathChanged.connect(self.updateGlobalInputPath)
            # 连接恢复默认路径信号
            self.globalInputPathCard.restoreDefaultPath.connect(self.restoreDefaultInputPath)
            output_layout.addWidget(self.globalInputPathCard)
        except Exception as e:
            print(f"添加全局输入路径卡片时出错: {e}")
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"添加全局输入路径卡片时出错: {e}")
        
        # 自定义输出路径设置
        custom_output_row = QHBoxLayout()
        custom_output_label = BodyLabel(lang.get("custom_output_dir"))
        custom_output_row.addWidget(custom_output_label)
        custom_output_row.addStretch()
        
        output_layout.addLayout(custom_output_row)
        
        # 输出路径输入框和浏览按钮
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
        
        # 保存日志选项
        save_logs_row = QHBoxLayout()
        save_logs_label = BodyLabel(lang.get("save_logs"))
        self.saveLogsSwitch = SwitchButton()
        self.saveLogsSwitch.setChecked(self.config_manager.get("save_logs", False))
        self.saveLogsSwitch.checkedChanged.connect(self.toggleSaveLogs)
        
        save_logs_row.addWidget(save_logs_label)
        save_logs_row.addStretch()
        save_logs_row.addWidget(self.saveLogsSwitch)
        
        output_layout.addLayout(save_logs_row)
        
        # 自动打开输出目录选项
        auto_open_row = QHBoxLayout()
        auto_open_label = BodyLabel(lang.get("auto_open_output_dir"))
        self.autoOpenSwitch = SwitchButton()
        self.autoOpenSwitch.setChecked(self.config_manager.get("auto_open_output_dir", True))
        self.autoOpenSwitch.checkedChanged.connect(self.toggleAutoOpenOutputDir)
        
        auto_open_row.addWidget(auto_open_label)
        auto_open_row.addStretch()
        auto_open_row.addWidget(self.autoOpenSwitch)
        
        output_layout.addLayout(auto_open_row)
        
        # 添加输出设置卡片
        app_group_layout.addWidget(output_card)
        
        # 添加版本检测卡片
        if VersionCheckCard is not None:
            version_card = CardWidget()
            version_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
            version_card_layout = QVBoxLayout(version_card)
            version_card_layout.setContentsMargins(0, 0, 0, 0)  # 让VersionCheckCard处理内边距
            
            # 获取当前版本号（从注释中提取）
            current_version = VERSION  # 使用统一的版本常量
            
            # 创建版本检测卡片
            self.versionCheckCard = VersionCheckCard(self.config_manager, current_version)
            version_card_layout.addWidget(self.versionCheckCard)
            
            # 添加版本检测卡片
            app_group_layout.addWidget(version_card)

        # 添加FFmpeg状态检测卡片
        if FFmpegStatusCard is not None:
            # 设置全局语言变量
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
            ffmpeg_card_layout.setContentsMargins(0, 0, 0, 0)  # 让FFmpegStatusCard处理内边距
            
            # 创建FFmpeg状态卡片
            self.ffmpegStatusCard = FFmpegStatusCard()
            ffmpeg_card_layout.addWidget(self.ffmpegStatusCard)
            
            # 添加FFmpeg状态卡片
            app_group_layout.addWidget(ffmpeg_card)
            
        # 添加头像设置卡片
        try:
            from src.components.cards.Settings.avatar_setting_card import AvatarSettingCard
            # 设置全局语言变量
            import src.components.cards.Settings.avatar_setting_card as avatar_setting_card
            avatar_setting_card.lang = lang
            
            avatar_card = CardWidget()
            avatar_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
            avatar_card_layout = QVBoxLayout(avatar_card)
            avatar_card_layout.setContentsMargins(0, 0, 0, 0)  # 让AvatarSettingCard处理内边距
            
            # 创建头像设置卡片
            self.avatarSettingCard = AvatarSettingCard(self.config_manager)
            avatar_card_layout.addWidget(self.avatarSettingCard)
            
            # 添加头像设置卡片
            app_group_layout.addWidget(avatar_card)
        except Exception as e:
            print(f"添加头像设置卡片时出错: {e}")

        # 日志管理卡片
        if LogControlCard is not None:
            log_control_card = LogControlCard(
                parent=self.settingsInterface,
                lang=lang,
                central_log_handler=CentralLogHandler.getInstance()
            )
            app_group_layout.addWidget(log_control_card)

        content_layout.addWidget(app_group)

        # 日志区域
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

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.settingsInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 创建日志处理器
        self.settingsLogHandler = LogHandler(self.settingsLogText)

    def setupAboutInterface(self):
        """设置关于界面"""
        # 创建滚动区域
        scroll = ScrollArea(self.aboutInterface)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 主内容容器
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)

        # 关于应用卡片
        about_card = CardWidget()
        about_card.setMaximumHeight(200)  # 添加最大高度值
        about_layout = QVBoxLayout(about_card)
        # 应用头部
        header_layout = QHBoxLayout()

        # 左侧：图标和基本信息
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

        # 右侧：应用图标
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

        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("QFrame { color: rgba(255, 255, 255, 0.2); }")
        about_layout.addWidget(separator)

        # 应用描述
        desc_label = BodyLabel(lang.get("about_description"))
        desc_label.setWordWrap(True)
        about_layout.addWidget(desc_label)






        content_layout.addWidget(about_card)

        # 链接和支持卡片
        links_card = CardWidget()
        links_card.setMaximumHeight(180)  # 限制最大高度，防止异常放大
        links_layout = QVBoxLayout(links_card)
        links_layout.setContentsMargins(20, 15, 20, 15)
        links_layout.setSpacing(15)

        links_title = StrongBodyLabel(lang.get("links_and_support"))
        links_layout.addWidget(links_title)

        # GitHub链接
        github_layout = QHBoxLayout()
        github_btn = HyperlinkButton(
            "https://github.com/bloonkyyrr/Roblox-Cache-Extractor",
            lang.get("github_link")
        )
        github_btn.setIcon(FluentIcon.GITHUB)
        github_layout.addWidget(github_btn)
        github_layout.addStretch()

        links_layout.addLayout(github_layout)

        # 技术信息
        tech_info = f"""
{lang.get('tech_stack')}: Python 3.x + PyQt5 + PyQt-Fluent-Widgets
{lang.get('purpose')}: Roblox {lang.get('extract_audio')}
{lang.get('license')}: GNU AGPLv3
        """.strip()

        tech_label = CaptionLabel(tech_info)
        links_layout.addWidget(tech_label)

        content_layout.addWidget(links_card)

        # 系统信息卡片
        system_card = CardWidget()
        system_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)  # 关键：防止高度异常拉伸

        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(20, 15, 20, 15)
        system_layout.setSpacing(10)

        system_title = StrongBodyLabel(lang.get("system_info"))
        system_layout.addWidget(system_title)

        # 收集系统信息
        system_info = f"""
{lang.get('operating_system')}: {os.name} ({sys.platform})
{lang.get('python_version')}: {sys.version.split()[0]}
{lang.get('cpu_cores')}: {multiprocessing.cpu_count()}
{lang.get('ffmpeg_status')}: {lang.get('available') if is_ffmpeg_available() else lang.get('not_available')}
        """.strip()

        system_info_label = CaptionLabel(system_info)
        system_layout.addWidget(system_info_label)

        content_layout.addWidget(system_card)

        # 设置滚动区域
        scroll.setWidget(content_widget)

        # 主布局
        main_layout = QVBoxLayout(self.aboutInterface)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # 应用样式
        self.setAboutStyles()

    def setAboutStyles(self):
        """设置关于页面样式"""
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
        """加载关于页面图标"""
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
                # 使用默认图标
                self.about_icon_label.setText("♪")
                font = QFont()
                font.setPointSize(64)
                self.about_icon_label.setFont(font)
                self.about_icon_label.setAlignment(Qt.AlignCenter)
        except Exception as e:
            print(f"无法加载关于页面图标: {e}")

    def add_welcome_message(self):
        """添加欢迎消息到主页日志"""
        log = LogHandler(self.homeLogText)
        log.info(lang.get('welcome_message'))
        log.info(lang.get('about_version'))
        log.info(f"{lang.get('default_dir')}: {self.default_dir}")
        log.success(lang.get("ui_upgraded"))
        log.info(lang.get("config_file_location", self.config_manager.config_file))
    def browseDirectory(self):
        """浏览目录对话框"""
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
        """更新分类信息标签"""
        if self.durationRadio.isChecked():
            self.classInfoLabel.setText(lang.get("info_duration_categories"))
        else:
            self.classInfoLabel.setText(lang.get("info_size_categories"))

    def onThemeChanged(self, theme_name):
        """主题更改事件处理"""
        try:
            # 保存主题设置到配置文件
            if theme_name == lang.get("theme_dark"):
                theme_value = "dark"
                self.config_manager.set("theme", theme_value)
                # 更新中央日志处理器的主题设置
                CentralLogHandler.getInstance().set_theme(theme_value)
            elif theme_name == lang.get("theme_light"):
                theme_value = "light"
                self.config_manager.set("theme", theme_value)
                # 更新中央日志处理器的主题设置
                CentralLogHandler.getInstance().set_theme(theme_value)
            else:
                theme_value = "auto"
                self.config_manager.set("theme", theme_value)
                # 对于自动模式，设置为auto
                CentralLogHandler.getInstance().set_theme(theme_value)
                
            # 使用延迟调用来应用主题，避免在字典迭代过程中修改字典
            QTimer.singleShot(10, lambda: self._applyThemeChange(theme_value, theme_name))
        except Exception as e:
            print(f"主题切换错误: {e}")
            # 记录主题更改错误
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"主题切换错误: {e}")
    
    
    def _applyThemeChange(self, theme_value, theme_name):
        """安全地应用主题变更"""
        try:
            # 应用主题
            if theme_value == "dark":
                setTheme(Theme.DARK)
            elif theme_value == "light":
                setTheme(Theme.LIGHT)
            else:
                setTheme(Theme.AUTO)
                
            # 重新应用所有界面样式
            self.updateAllStyles()
            
            # 记录主题更改
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.success(lang.get("theme_changed", theme_name))
        except Exception as e:
            print(f"应用主题变更时出错: {e}")
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.error(f"应用主题变更时出错: {e}")

    def updateAllStyles(self):
        """更新所有界面的样式以匹配当前主题"""
        try:
            theme = self.config_manager.get("theme", "dark")

            # 设置主窗口背景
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

            # 应用主窗口样式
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

            # 更新主页样式
            if hasattr(self, 'homeInterface'):
                self.setHomeStyles()

            # 更新清除缓存界面样式
            if hasattr(self, 'clearCacheInterface'):
                self.setCacheStyles()

            # 更新历史界面样式
            if hasattr(self, 'historyInterface'):
                self.setHistoryStyles()

            # 更新关于界面样式
            if hasattr(self, 'aboutInterface'):
                self.setAboutStyles()

        except Exception as e:
            print(f"更新样式时出错: {e}")

    def saveThreadsConfig(self, value):
        """保存线程数配置"""
        self.config_manager.set("threads", value)
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("saved", f"{lang.get('default_threads')}: {value}"))

    def startExtraction(self):
        """开始提取音频"""
        # 获取全局输入路径（如果已设置）
        global_input_path = self.config_manager.get("global_input_path", "")
        
        # 获取用户选择的目录
        selected_dir = global_input_path if global_input_path else self.dirInput.text()
        
        # 如果使用了全局输入路径，更新输入框的显示
        if global_input_path and self.dirInput.text() != global_input_path:
            self.dirInput.setText(global_input_path)
            self.extractLogHandler.info(lang.get("using_global_input_path", "使用全局输入路径") + f": {global_input_path}")

        # 检查目录是否存在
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

        # 获取线程数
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

        # 获取分类方法
        classification_method = ClassificationMethod.DURATION if self.durationRadio.isChecked() else ClassificationMethod.SIZE

        # 如果选择时长分类但没有ffmpeg，显示警告
        if classification_method == ClassificationMethod.DURATION and not is_ffmpeg_available():
            result = MessageBox(
                lang.get("confirm"),
                lang.get("ffmpeg_not_installed"),
                self
            )

            if not result.exec():
                self.extractLogHandler.warning(lang.get("operation_cancelled"))
                return

        # 获取自定义输出目录
        custom_output_dir = self.config_manager.get("custom_output_dir", "")
        
        # 创建并启动提取线程
        self.extraction_worker = ExtractionWorker(
            selected_dir,
            num_threads,
            self.download_history,
            classification_method,
            custom_output_dir  # 传递自定义输出目录参数
        )

        # 连接信号
        self.extraction_worker.progressUpdated.connect(self.updateExtractionProgress)
        self.extraction_worker.finished.connect(self.extractionFinished)
        self.extraction_worker.logMessage.connect(self.handleExtractionLog)

        # 更新UI状态
        self.extractButton.hide()
        self.cancelButton.show()
        self.progressBar.setValue(0)
        self.progressLabel.setText(lang.get("processing"))

        # 创建任务状态提示
        self.extractionStateTooltip = StateToolTip(
            lang.get("task_running"),
            lang.get("processing"),
            self
        )
        self.extractionStateTooltip.show()

        # 启动线程
        self.extraction_worker.start()
    def cancelExtraction(self):
        """取消提取操作"""
        if self.extraction_worker and self.extraction_worker.isRunning():
            self.extraction_worker.cancel()

            # 更新状态
            if hasattr(self, 'extractionStateTooltip'):
                self.extractionStateTooltip.setContent(lang.get("task_canceled"))
                self.extractionStateTooltip.setState(True)
                # 2秒后关闭状态提示
                QTimer.singleShot(2000, self.extractionStateTooltip.close)

            # 恢复UI
            self.cancelButton.hide()
            self.extractButton.show()

            # 重置进度条
            self.progressBar.setValue(0)
            self.progressLabel.setText(lang.get("ready"))

            self.handleExtractionLog(lang.get("canceled_by_user"), "warning")

    def updateExtractionProgress(self, current, total, elapsed, speed):
        """更新提取进度"""
        # 计算进度百分比
        progress = min(100, int((current / total) * 100)) if total > 0 else 0

        # 计算剩余时间
        remaining = (total - current) / speed if speed > 0 else 0
        remaining_str = f"{int(remaining // 60)}m {int(remaining % 60)}s"

        # 构建状态文本
        status_text = f"{progress}% - {current}/{total} | {speed:.1f} files/s"

        # 更新UI
        self.progressBar.setValue(progress)
        self.progressLabel.setText(status_text)
        # 更新状态提示
        if hasattr(self, 'extractionStateTooltip'):
            self.extractionStateTooltip.setContent(status_text)

    def extractionFinished(self, result):
        """提取完成处理"""
        # 恢复UI状态
        self.cancelButton.hide()
        self.extractButton.show()

        # 重置进度条为0而不是100
        self.progressBar.setValue(0)
        self.progressLabel.setText(lang.get("ready"))

        if result.get("success", False):
            # 显示提取结果
            if "processed" in result and result["processed"] > 0:
                self.extractLogHandler.success(lang.get("extraction_complete"))
                self.extractLogHandler.info(lang.get("processed", result['processed']))
                self.extractLogHandler.info(lang.get("skipped_duplicates", result.get('duplicates', 0)))
                self.extractLogHandler.info(lang.get("skipped_already_processed", result.get('already_processed', 0)))
                self.extractLogHandler.info(lang.get("errors", result.get('errors', 0)))
                self.extractLogHandler.info(lang.get("time_spent", result.get('duration', 0)))
                self.extractLogHandler.info(lang.get("files_per_sec", result.get('files_per_second', 0)))
                self.extractLogHandler.info(lang.get("output_dir", result.get('output_dir', '')))

                # 输出目录
                final_dir = result.get("output_dir", "")
                # 音频输出文件夹路径
                audio_dir = os.path.join(final_dir, "Audio")

                # 根据设置决定是否自动打开目录
                if final_dir and os.path.exists(final_dir) and self.config_manager.get("auto_open_output_dir", True):
                    # 优先打开Audio文件夹，如果存在
                    if os.path.exists(audio_dir):
                        open_success = open_directory(audio_dir)
                        if open_success:
                            self.extractLogHandler.info(lang.get("opening_output_dir", "音频总文件夹"))
                        else:
                            self.extractLogHandler.info(lang.get("manual_navigate", audio_dir))
                    else:
                        # 如果Audio文件夹不存在，打开根输出目录
                        open_success = open_directory(final_dir)
                        if open_success:
                            self.extractLogHandler.info(lang.get("opening_output_dir", lang.get("ogg_category")))
                        else:
                            self.extractLogHandler.info(lang.get("manual_navigate", final_dir))

                # 更新状态提示
                if hasattr(self, 'extractionStateTooltip'):
                    self.extractionStateTooltip.setContent(lang.get("extraction_complete"))
                    self.extractionStateTooltip.setState(True)
                    # 2秒后关闭状态提示
                    QTimer.singleShot(2000, self.extractionStateTooltip.close)

                # 显示完成消息
                InfoBar.success(
                    title=lang.get("task_completed"),
                    content=lang.get("extraction_complete"),
                    orient=Qt.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )

                # 刷新历史界面以显示最新的文件数量
                self.refreshHistoryInterface()
            else:
                self.extractLogHandler.warning(lang.get("no_files_processed"))

                # 更新状态提示
                if hasattr(self, 'extractionStateTooltip'):
                    self.extractionStateTooltip.setContent(lang.get("no_files_processed"))
                    self.extractionStateTooltip.setState(True)
                    # 2秒后关闭状态提示
                    QTimer.singleShot(2000, self.extractionStateTooltip.close)
        else:
            # 显示错误
            self.extractLogHandler.error(lang.get("error_occurred", result.get('error', '')))

            # 更新状态提示
            if hasattr(self, 'extractionStateTooltip'):
                self.extractionStateTooltip.setContent(lang.get("task_failed"))
                self.extractionStateTooltip.setState(False)
                # 2秒后关闭状态提示
                QTimer.singleShot(2000, self.extractionStateTooltip.close)

            # 显示错误消息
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
        """处理提取过程中的日志消息"""
        if msg_type == "info":
            self.extractLogHandler.info(message)
        elif msg_type == "success":
            self.extractLogHandler.success(message)
        elif msg_type == "warning":
            self.extractLogHandler.warning(message)
        elif msg_type == "error":
            self.extractLogHandler.error(message)

    def clearAudioCache(self):
        """清除音频缓存"""
        # 确认对话框
        result = MessageBox(
            lang.get("clear_cache"),
            lang.get("confirm_clear_cache"),
            self
        )

        if not result.exec():
            self.cacheLogHandler.info(lang.get("operation_cancelled"))
            return

        # 创建并启动缓存清理线程
        self.cache_clear_worker = CacheClearWorker(self.default_dir)

        # 连接信号
        self.cache_clear_worker.progressUpdated.connect(self.updateCacheProgress)
        self.cache_clear_worker.finished.connect(self.cacheClearFinished)

        # 更新UI状态
        self.clearCacheButton.hide()
        self.cancelClearButton.show()
        self.cacheProgressBar.setValue(0)
        self.cacheProgressLabel.setText(lang.get("processing"))

        # 创建任务状态提示
        self.cacheStateTooltip = StateToolTip(
            lang.get("task_running"),
            lang.get("processing"),
            self
        )
        self.cacheStateTooltip.show()

        # 启动线程
        self.cache_clear_worker.start()

    def cancelClearCache(self):
        """取消缓存清理操作"""
        if self.cache_clear_worker and self.cache_clear_worker.isRunning():
            self.cache_clear_worker.cancel()

            # 更新状态
            if hasattr(self, 'cacheStateTooltip'):
                self.cacheStateTooltip.setContent(lang.get("task_canceled"))
                self.cacheStateTooltip.setState(True)
                # 2秒后关闭状态提示
                QTimer.singleShot(2000, self.cacheStateTooltip.close)

            # 恢复UI
            self.cancelClearButton.hide()
            self.clearCacheButton.show()

            # 重置进度条
            self.cacheProgressBar.setValue(0)
            self.cacheProgressLabel.setText(lang.get("ready"))

            self.cacheLogHandler.warning(lang.get("canceled_by_user"))

    def updateCacheProgress(self, current, total):
        """更新缓存清理进度"""
        # 计算进度百分比
        progress = min(100, int((current / total) * 100)) if total > 0 else 0

        # 构建状态文本
        status_text = f"{progress}% - {current}/{total}"

        # 更新UI
        self.cacheProgressBar.setValue(progress)
        self.cacheProgressLabel.setText(status_text)

        # 更新状态提示
        if hasattr(self, 'cacheStateTooltip'):
            self.cacheStateTooltip.setContent(status_text)

    def cacheClearFinished(self, success, cleared_files, total_files, error_msg):
        """缓存清理完成处理"""
        # 恢复UI状态
        self.cancelClearButton.hide()
        self.clearCacheButton.show()

        # 重置进度条为0而不是100
        self.cacheProgressBar.setValue(0)
        self.cacheProgressLabel.setText(lang.get("ready"))

        if success:
            if cleared_files > 0:
                self.cacheLogHandler.success(lang.get("cache_cleared", cleared_files, total_files))

                # 更新状态提示
                if hasattr(self, 'cacheStateTooltip'):
                    self.cacheStateTooltip.setContent(lang.get("cache_cleared", cleared_files, total_files))
                    self.cacheStateTooltip.setState(True)
                    # 2秒后关闭状态提示
                    QTimer.singleShot(2000, self.cacheStateTooltip.close)

                # 显示完成消息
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

                # 更新状态提示
                if hasattr(self, 'cacheStateTooltip'):
                    self.cacheStateTooltip.setContent(lang.get("no_cache_found"))
                    self.cacheStateTooltip.setState(True)
                    # 2秒后关闭状态提示
                    QTimer.singleShot(2000, self.cacheStateTooltip.close)
        else:
            # 显示错误
            self.cacheLogHandler.error(lang.get("clear_cache_failed", error_msg))

            # 更新状态提示
            if hasattr(self, 'cacheStateTooltip'):
                self.cacheStateTooltip.setContent(lang.get("task_failed"))
                self.cacheStateTooltip.setState(False)
                # 2秒后关闭状态提示
                QTimer.singleShot(2000, self.cacheStateTooltip.close)

            # 显示错误消息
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
        """清除提取历史"""
        # 确认对话框
        result = MessageBox(
            lang.get("clear_history"),
            lang.get("confirm_clear_history"),
            self
        )

        if not result.exec():
            self.historyLogHandler.info(lang.get("operation_cancelled"))
            return
            
        try:
            # 清除历史记录
            self.download_history.clear_history()

            # 延迟刷新界面，避免立即更新UI导致的问题
            QTimer.singleShot(100, self.refreshHistoryInterfaceAfterClear)

            # 显示成功消息
            if hasattr(self, 'historyLogHandler'):
                self.historyLogHandler.success(lang.get("history_cleared"))

            # 延迟显示通知，避免阻塞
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
            # 显示错误消息
            if hasattr(self, 'historyLogHandler'):
                self.historyLogHandler.error(lang.get("error_occurred", str(e)))
            traceback.print_exc()

            # 延迟显示错误通知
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
        """清除历史后刷新界面"""
        try:
            # 重新加载历史数据
            self.download_history.load_history()
            # 刷新界面
            self.refreshHistoryInterface()
        except Exception as e:
            print(f"Error refreshing after clear: {e}")

    def applyLanguage(self):
        """应用语言设置"""
        selected_language = self.languageCombo.currentText()

        # 保存语言设置到配置文件
        if selected_language == "English":
            lang.save_language_setting("en")
        else:
            lang.save_language_setting("zh")

        # 记录更改
        self.settingsLogHandler.success(lang.get("language_saved"))

        # 显示重启确认对话框
        restart_dialog = MessageBox(
            lang.get("restart_required"),
            lang.get("restart_message"),
            self
        )

        if restart_dialog.exec():
            # 用户选择立即重启
            # 创建重启标记文件
            restart_flag_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "restart_flag.txt")
            with open(restart_flag_file, 'w', encoding='utf-8') as f:
                f.write(f"restart_timestamp={int(time.time())}")
                
            # 获取应用程序路径
            is_frozen = getattr(sys, 'frozen', False)
            app_path = sys.executable
            
            if os.name == 'nt':  # Windows
                # 使用临时目录来避免路径问题
                import tempfile
                temp_dir = tempfile.gettempdir()
                
                # 创建VBS脚本文件来隐藏CMD窗口，使用简单的文件名
                vbs_file = os.path.join(temp_dir, "rae_restart.vbs")
                with open(vbs_file, 'w', encoding='utf-8') as f:
                    f.write('Set WshShell = CreateObject("WScript.Shell")\n')
                    f.write('WScript.Sleep 2000\n')  # 等待2秒确保原程序完全退出
                    
                    if is_frozen:
                        # 使用完整路径启动应用程序，使用0表示隐藏窗口
                        app_path_escaped = app_path.replace("\\", "\\\\")
                        f.write(f'WshShell.Run """{app_path_escaped}""", 0, False\n')
                    else:
                        # 如果是开发模式，使用python解释器启动
                        script_path = os.path.abspath(sys.argv[0]).replace("\\", "\\\\")
                        python_exe = sys.executable.replace("\\", "\\\\")
                        f.write(f'WshShell.Run """{python_exe}"" ""{script_path}""", 0, False\n')
                    
                    # 等待一会儿再删除自己
                    f.write('WScript.Sleep 3000\n')
                    # 自删除VBS脚本
                    f.write('Set fso = CreateObject("Scripting.FileSystemObject")\n')
                    f.write(f'fso.DeleteFile WScript.ScriptFullName\n')
                
                # 使用最简单的方式启动VBS脚本
                os.system(f'start /b "" wscript.exe "{vbs_file}"')
            else:  # macOS/Linux
                # 创建shell脚本
                shell_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "restart.sh")
                with open(shell_file, 'w') as f:
                    f.write("#!/bin/bash\n")
                    f.write("sleep 2\n")  # 等待2秒
                    if is_frozen:
                        f.write(f"open \"{app_path}\" >/dev/null 2>&1 &\n")
                    else:
                        f.write(f"\"{sys.executable}\" \"{os.path.abspath(sys.argv[0])}\" >/dev/null 2>&1 &\n")
                    f.write("sleep 3\n")  # 等待3秒
                    f.write(f"rm \"$0\"\n")  # 自删除脚本
                
                # 设置可执行权限
                os.chmod(shell_file, 0o755)
                # 启动shell脚本
                try:
                    subprocess.Popen(["sh", shell_file], shell=False,
                                    start_new_session=True)
                except Exception:
                    os.system(f"sh '{shell_file}' &")
            
            # 退出应用
            QApplication.quit()
        else:
            # 用户选择稍后重启
            InfoBar.info(
                title=lang.get("restart_required"),
                content=lang.get("language_saved"),
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self
            )

    def setResponsiveContentWidget(self, scroll_area):
        """为滚动区域内的内容容器应用响应式布局设置，防止卡片间距异常"""
        if not scroll_area or not isinstance(scroll_area, ScrollArea):
            return
            
        content_widget = scroll_area.widget()
        if not content_widget:
            return
            
        # 设置垂直大小策略为最小值，防止垂直方向上不必要的扩展
        content_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.MinimumExpanding)
        
        # 确保布局设置了顶部对齐
        if content_widget.layout():
            content_widget.layout().setAlignment(Qt.AlignTop)
            
            # 确保布局末尾有伸缩项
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
        """为所有接口页面应用响应式布局"""
        # 处理每个界面
        for interface in [self.homeInterface, self.extractInterface, self.clearCacheInterface, 
                        self.historyInterface, self.settingsInterface, self.aboutInterface]:
            if not interface or not interface.layout():
                continue
                
            # 查找每个界面中的ScrollArea
            for i in range(interface.layout().count()):
                item = interface.layout().itemAt(i)
                if item and item.widget() and isinstance(item.widget(), ScrollArea):
                    # 应用响应式布局
                    self.setResponsiveContentWidget(item.widget())

    def browseOutputDirectory(self):
        """浏览输出目录对话框"""
        directory = QFileDialog.getExistingDirectory(self, lang.get("directory"), self.customOutputPath.text())
        if directory:
            self.customOutputPath.setText(directory)
            self.config_manager.set("custom_output_dir", directory)

    def toggleSaveLogs(self):
        """切换保存日志选项"""
        self.config_manager.set("save_logs", self.saveLogsSwitch.isChecked())
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("log_save_option_toggled"))

    def toggleAutoOpenOutputDir(self):
        """切换自动打开输出目录选项"""
        self.config_manager.set("auto_open_output_dir", self.autoOpenSwitch.isChecked())
        if hasattr(self, 'settingsLogHandler'):
            self.settingsLogHandler.info(lang.get("auto_open_toggled"))

    def updateGlobalInputPath(self, path):
        """更新全局输入路径"""
        self.config_manager.set("global_input_path", path)
        
        # 更新所有需要使用这个路径的地方
        
        # 更新提取界面的输入路径框
        if hasattr(self, 'dirInput') and self.dirInput:
            self.dirInput.setText(path)
        if hasattr(self, 'meshDirInput') and self.meshDirInput:
            self.meshDirInput.setText(path)
        for asset_ui in getattr(self, "asset_extraction_ui", {}).values():
            asset_ui["input"].setText(path)
            
        # 显示成功消息
        if hasattr(self, 'settingsLogHandler') and self.settingsLogHandler:
            self.settingsLogHandler.success(f"全局输入路径已更新: {path}")
            
        # 保存配置
        self.config_manager.save_config()

    def restoreDefaultInputPath(self):
        """恢复默认输入路径"""
        # 获取默认的Roblox路径
        default_roblox_dir = get_roblox_default_dir()
        if default_roblox_dir:
            # 更新全局输入路径
            self.config_manager.set("global_input_path", default_roblox_dir)
            self.config_manager.save_config()
            
            # 更新输入框显示
            if hasattr(self, 'globalInputPathCard') and hasattr(self.globalInputPathCard, 'inputPathEdit'):
                self.globalInputPathCard.inputPathEdit.setText(default_roblox_dir)
            
            # 调用更新路径函数
            self.updateGlobalInputPath(default_roblox_dir)
            
            # 显示成功消息
            if hasattr(self, 'settingsLogHandler'):
                self.settingsLogHandler.success(lang.get("default_path_restored") + f": {default_roblox_dir}")


class RbxmMeshExportWorker(QThread):
    """网格导出工作线程"""
    progressUpdated = pyqtSignal(int, int)  # 进度更新信号(当前进度, 总数)
    finished = pyqtSignal(dict)  # 完成信号(结果字典)
    logMessage = pyqtSignal(str, str)  # 日志消息信号(消息, 类型)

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
        """取消导出"""
        self.is_cancelled = True

    def collect_files(self):
        """收集待导出的模型文件"""
        if os.path.isfile(self.source_path):
            return [self.source_path]

        found = []
        for root, _dirs, files in os.walk(self.source_path):
            for name in sorted(files):
                if name.lower().endswith(self.MODEL_EXTENSIONS):
                    found.append(os.path.join(root, name))
        return found

    def run(self):
        """运行线程：把模型导出为 RBXM/OBJ/FBX"""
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
    """主函数 - 程序入口点，使用 GUI 界面"""
    try:
        # 检查并清理重启标志文件
        restart_flag_file = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "restart_flag.txt")
        is_restart = False
        if os.path.exists(restart_flag_file):
            is_restart = True
            try:
                os.remove(restart_flag_file)
            except Exception as e:
                print(f"无法删除重启标志文件: {e}")
                
        # 如果是重启，等待一会儿确保之前的进程完全退出
        if is_restart:
            time.sleep(0.5)  # 额外等待0.5秒

        # 设置高DPI缩放
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)

        # 确保应用中的目录和资源存在
        app_data_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor")
        os.makedirs(app_data_dir, exist_ok=True)
        
        # 清理可能存在的旧重启脚本
        for old_script in ["restart.bat", "restart.vbs", "restart.sh"]:
            old_script_path = os.path.join(app_data_dir, old_script)
            if os.path.exists(old_script_path):
                try:
                    os.remove(old_script_path)
                except Exception:
                    pass
        
        icon_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "res", "icons")
        os.makedirs(icon_dir, exist_ok=True)

        # 创建应用程序实例
        app = QApplication(sys.argv)

        # 设置应用信息
        app.setApplicationName("Roblox Audio Extractor")
        app.setApplicationDisplayName("Roblox Audio Extractor")
        app.setApplicationVersion(VERSION)
        app.setOrganizationName("bloonkyyrr")

        # 设置应用图标
        try:
            icon_path = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(icon_path):
                app.setWindowIcon(QIcon(icon_path))
        except Exception as e:
            print(f"无法设置应用图标: {e}")

        # 创建主窗口实例
        main_window = MainWindow()

        # 显示启动画面（可选）
        try:
            splash_icon = resource_path(os.path.join("res", "icons", "Roblox-Audio-Extractor.png"))
            if os.path.exists(splash_icon):
                splash = SplashScreen(QIcon(splash_icon), main_window)
                splash.setIconSize(QSize(150, 150))
                splash.raise_()

                # 显示启动画面2秒后关闭
                QTimer.singleShot(1000, splash.finish)
        except Exception as e:
            print(f"无法显示启动画面: {e}")

        # 显示主窗口
        main_window.show()

        # 运行应用程序
        return app.exec_()
    except Exception as e:
        logger.error(f"程序出错: {e}")
        traceback.print_exc()
        
        # 保存崩溃日志
        try:
            CentralLogHandler.getInstance().save_crash_log(str(e), traceback.format_exc())
        except Exception as log_e:
            print(f"无法保存崩溃日志: {log_e}")
            
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        # 在终端模式下记录错误
        logger.error(f"发生错误: {str(e)}")
        traceback.print_exc()
        
        # 保存崩溃日志
        crash_log_path = None
        try:
            crash_log_path = CentralLogHandler.getInstance().save_crash_log(str(e), traceback.format_exc())
        except Exception as log_e:
            print(f"保存崩溃日志失败: {str(log_e)}")

        # 尝试显示错误对话框
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            from PyQt5.QtWidgets import QMessageBox

            error_dialog = QMessageBox()
            error_dialog.setIcon(QMessageBox.Critical)
            error_dialog.setWindowTitle("错误")
            error_dialog.setText(f"发生错误: {str(e)}")
            
            # 添加详细信息
            detailed_text = traceback.format_exc()
            if crash_log_path:
                detailed_text += f"\n\n崩溃日志已保存至: {crash_log_path}"
            error_dialog.setDetailedText(detailed_text)
            
            error_dialog.exec_()
        except:
            pass

        sys.exit(1)
