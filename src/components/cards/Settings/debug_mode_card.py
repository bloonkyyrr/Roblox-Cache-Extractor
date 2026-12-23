#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Debug mode card component - provides log saving function in case of crash
Debug Mode Card Component - Provides crash log saving functionality
"""

import os
import traceback
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QWidget
)
from PyQt5.QtCore import Qt, pyqtSignal

try:
    from qfluentwidgets import (
        CardWidget, SwitchButton, FluentIcon, InfoBar,
        InfoBarPosition, StrongBodyLabel, BodyLabel, IconWidget,
        PrimaryPushButton
    )
    HAS_FLUENT_WIDGETS = True
except ImportError:
    print("Unable to import qfluentwidgets components, basic controls will be used instead")
    from PyQt5.QtWidgets import QLabel, QFrame, QCheckBox, QPushButton
    HAS_FLUENT_WIDGETS = False
    
    # Create replacement class
    class CardWidget(QFrame):
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setStyleSheet("background-color: #f5f5f5; border-radius: 8px; padding: 8px;")
    
    class SwitchButton(QCheckBox):
        checkedChanged = pyqtSignal(bool)
        
        def __init__(self, parent=None):
            super().__init__(parent)
            self.toggled.connect(self.checkedChanged)
            
        def setChecked(self, checked):
            super().setChecked(checked)
            
        def isChecked(self):
            return super().isChecked()
    
    class FluentIcon:
        COMMAND_PROMPT = None
    
    class InfoBar:
        @staticmethod
        def success(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            pass
        
        @staticmethod
        def warning(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            pass
        
        @staticmethod
        def error(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            pass
        
        @staticmethod
        def info(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            pass
    
    class InfoBarPosition:
        TOP = None
    
    class StrongBodyLabel(QLabel):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
            self.setStyleSheet("font-weight: bold; font-size: 14px;")
            
    class BodyLabel(QLabel):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
    
    class IconWidget(QWidget):
        def __init__(self, icon, parent=None):
            super().__init__(parent)
            self.setFixedSize(16, 16)
            
    class PrimaryPushButton(QPushButton):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)


class DebugModeCard(CardWidget):
    """
    Debug mode card provides log saving function in case of crash
    Debug Mode Card, provides crash log saving functionality
    """
    
    def __init__(self, parent=None, lang=None, config_manager=None):
        """
        Initialize Debug mode card
        
        Args:
            parent: parent control
            lang: language manager
            config_manager: Configuration manager instance
        """
        super().__init__(parent)
        self.lang = lang
        self.config_manager = config_manager
        self.debug_mode_enabled = self.config_manager.get("debug_mode_enabled", True) if config_manager else True
        self.setupUI()
    
    def setupUI(self):
        """Set UI layout"""
        # main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(15)
        
        # Title row layout
        title_layout = QHBoxLayout()
        title_layout.setSpacing(10)
        
        # add icon
        title_icon = IconWidget(FluentIcon.COMMAND_PROMPT, self)
        title_icon.setFixedSize(16, 16)
        
        # Title
        title_label = StrongBodyLabel(self.lang.get("debug_mode") if self.lang else "Debug mode")
        
        title_layout.addWidget(title_icon)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        main_layout.addLayout(title_layout)
        
        # Debug mode options
        debug_mode_row = QHBoxLayout()
        
        debug_mode_label = BodyLabel(self.lang.get("debug_mode_description") if self.lang else "Generate error log when program crashes")
        self.debug_mode_switch = SwitchButton()
        self.debug_mode_switch.setChecked(self.debug_mode_enabled)
        self.debug_mode_switch.checkedChanged.connect(self.on_debug_mode_changed)
        
        debug_mode_row.addWidget(debug_mode_label)
        debug_mode_row.addStretch()
        debug_mode_row.addWidget(self.debug_mode_switch)
        
        main_layout.addLayout(debug_mode_row)
        
        # Added Open Error Log Folder button below the switch
        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 5, 0, 0)  # Add a little top margin
        
        open_logs_button = PrimaryPushButton(self.lang.get("open_error_logs_folder") if self.lang else "Open the error log folder")
        open_logs_button.clicked.connect(self.open_error_logs_folder)
        
        button_row.addStretch()
        button_row.addWidget(open_logs_button)
        
        main_layout.addLayout(button_row)
    
    def on_debug_mode_changed(self, is_checked):
        """Debug mode setting change response function"""
        self.debug_mode_enabled = is_checked
        if self.config_manager:
            self.config_manager.set("debug_mode_enabled", is_checked)
            
        # Show prompt message
        self.showMessage(
            "success" if is_checked else "info",
            self.lang.get("debug_mode_enabled" if is_checked else "debug_mode_disabled") if self.lang else "Debug mode is enabled" if is_checked else "Debug mode is disabled",
            self.lang.get("debug_mode_enabled_tip" if is_checked else "debug_mode_disabled_tip") if self.lang else 
            "The program will generate a detailed error log when it crashes" if is_checked else "No error log is generated when program crashes"
        )
    
    def open_error_logs_folder(self):
        """Open the error log folder"""
        try:
            # Get log folder path
            custom_output_dir = self.config_manager.get("custom_output_dir", "") if self.config_manager else ""
            if custom_output_dir and os.path.isdir(custom_output_dir):
                # Use custom path
                crash_log_dir = os.path.join(custom_output_dir, "crash_logs")
            else:
                # Use default path
                crash_log_dir = os.path.join(os.path.expanduser("~"), ".roblox_audio_extractor", "crash_logs")
            
            # Make sure the directory exists
            os.makedirs(crash_log_dir, exist_ok=True)
            
            # Open the folder in Windows File Explorer.
            os.startfile(crash_log_dir)
                
            # Show success message
            self.showMessage(
                "success",
                self.lang.get("open_folder_success") if self.lang else "Open folder successfully",
                self.lang.get("error_logs_folder_opened") if self.lang else "Error log folder opened"
            )
        except Exception as e:
            # Show error message
            self.showMessage(
                "error",
                self.lang.get("open_folder_failed") if self.lang else "Failed to open folder",
                self.lang.get("error_opening_folder", str(e)) if self.lang else f"Error opening folder: {str(e)}"
            )
    
    def showMessage(self, msg_type, title, content):
        """Show message notification
        
        Args:
            msg_type: message type (success, warning, error, info)
            title: title
            content: content
        """
        # Create the orient parameter to avoid using Qt.Horizontal directly
        orient = 1  # The value of Qt.Horizontal is 1
        
        # Get the main window as the parent control and make sure the message is displayed at the top
        main_window = self.window()
        parent = main_window if main_window else self
        
        if msg_type == "success":
            InfoBar.success(title, content, orient=orient, isClosable=True, position=InfoBarPosition.TOP, duration=3000, parent=parent)
        elif msg_type == "warning":
            InfoBar.warning(title, content, orient=orient, isClosable=True, position=InfoBarPosition.TOP, duration=3000, parent=parent)
        elif msg_type == "error":
            InfoBar.error(title, content, orient=orient, isClosable=True, position=InfoBarPosition.TOP, duration=3000, parent=parent)
        else:
            InfoBar.info(title, content, orient=orient, isClosable=True, position=InfoBarPosition.TOP, duration=3000, parent=parent) 