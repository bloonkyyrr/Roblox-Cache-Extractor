#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bloonkyyrr Avatar Setting Card - Avatar setting card
"""

from PyQt5.QtCore import QEvent, QObject
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout

from qfluentwidgets import CardWidget, StrongBodyLabel, BodyLabel, SwitchButton, FluentIcon, IconWidget

# Global language manager variables
lang = None

# Define AvatarSettingChangedEvent, consistent with avatar_widget.py
AVATAR_SETTING_CHANGED_EVENT_TYPE = QEvent.Type(1001)  # Use a fixed value to avoid conflicts

# Custom event class for delivering settings changes
class AvatarSettingChangedEvent(QEvent):
    """Avatar settings change event"""
    
    def __init__(self, disable_update):
        """initialization event
        
        Args:
            disable_update: whether to disable automatic updates
        """
        super().__init__(AVATAR_SETTING_CHANGED_EVENT_TYPE)
        self.disable_update = disable_update


class AvatarSettingCard(CardWidget):
    """Avatar settings card, providing the option to disable automatic update of avatar"""

    def __init__(self, config_manager, parent=None):
        """Initialize avatar settings card
        
        Args:
            config_manager: Configuration manager instance
            parent: parent control
        """
        super().__init__(parent)
        self.config_manager = config_manager
        
        # Read settings from configuration
        self.disable_auto_update = self.config_manager.get("disable_avatar_auto_update", False)
        
        self.setupUI()
    
    def setupUI(self):
        """Set UI interface"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(15)
        
        # Title row layout
        title_layout = QHBoxLayout()
        title_layout.setSpacing(10)
        
        # add icon
        title_icon = IconWidget(FluentIcon.GLOBE, self)
        title_icon.setFixedSize(16, 16)
        
        # Title
        title_label = StrongBodyLabel(self._get_text("avatar_settings") or "Avatar settings")
        
        title_layout.addWidget(title_icon)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        main_layout.addLayout(title_layout)
        
        # Disable automatic update option
        disable_auto_update_row = QHBoxLayout()
        
        disable_auto_update_label = BodyLabel(self._get_text("disable_avatar_auto_update") or "Disable sidebar avatar auto-update")
        self.disable_auto_update_switch = SwitchButton()
        self.disable_auto_update_switch.setChecked(self.disable_auto_update)
        self.disable_auto_update_switch.checkedChanged.connect(self.on_disable_auto_update_changed)
        
        disable_auto_update_row.addWidget(disable_auto_update_label)
        disable_auto_update_row.addStretch()
        disable_auto_update_row.addWidget(self.disable_auto_update_switch)
        
        main_layout.addLayout(disable_auto_update_row)
        
        # Help text - Tips for faster startup
        tip_text = self._get_text("avatar_auto_update_tip") or "Disabling automatic sidebar avatar updates can speed up program startup"
        tip_label = BodyLabel(tip_text)
        tip_label.setWordWrap(True)
        tip_label.setStyleSheet("color: rgba(150, 150, 150, 0.8); font-size: 12px; margin-left: 20px;")
        
        main_layout.addWidget(tip_label)
    
    def on_disable_auto_update_changed(self, is_checked):
        """Disable auto-update functions in response to setting changes"""
        self.disable_auto_update = is_checked
        self.config_manager.set("disable_avatar_auto_update", is_checked)
        
        # Notify all windows (including AvatarWidget) that settings have been changed
        self._notify_setting_changed(is_checked)
    
    def _notify_setting_changed(self, disable_update):
        """Notify that the avatar component settings have changed"""
        try:
            # Create custom events
            event = AvatarSettingChangedEvent(disable_update)
            
            # Send event to all windows
            for widget in QApplication.topLevelWidgets():
                QApplication.sendEvent(widget, event)
                
                # Send events to all child controls recursively
                self._send_event_recursively(widget, event)
        except Exception as e:
            print(f"Error changing notification settings: {str(e)}")
    
    def _send_event_recursively(self, widget, event):
        """Send events to all child controls recursively"""
        if not widget:
            return
            
        # Send events to child controls
        for child in widget.children():
            if isinstance(child, QWidget):
                QApplication.sendEvent(child, event)
                self._send_event_recursively(child, event)
    
    def _get_text(self, key):
        """Get translated text"""
        if lang is None:
            return None
        return lang.get(key)


# Fix missing QApplication import
from PyQt5.QtWidgets import QApplication 