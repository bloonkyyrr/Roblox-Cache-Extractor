#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Log control card component - provides export and clear log functions
Log Control Card Component - Provides export and clear log functions
"""

import os
from datetime import datetime
import traceback
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QFileDialog, QWidget,
    QPushButton, QLabel, QMessageBox
)
from PyQt5.QtCore import Qt

try:
    from qfluentwidgets import (
        CardWidget, PushButton, FluentIcon, MessageBox,
        InfoBar, InfoBarPosition, StrongBodyLabel
    )
    HAS_FLUENT_WIDGETS = True
except ImportError:
    print("Unable to import qfluentwidgets components, basic controls will be used instead")
    HAS_FLUENT_WIDGETS = False
    
    # Create replacement class
    class CardWidget(QWidget):
        def __init__(self, parent=None):
            super().__init__(parent)
            # Add basic styles
            self.setStyleSheet("""
                background-color: #f5f5f5;
                border-radius: 8px;
                padding: 8px;
            """)
    
    class PushButton(QPushButton):
        def __init__(self, icon=None, text="", parent=None):
            super().__init__(text, parent)
    
    class FluentIcon:
        SAVE = None
        DELETE = None
    
    class MessageBox:
        def __init__(self, title, content, parent=None):
            self.mb = QMessageBox(QMessageBox.Information, title, content, QMessageBox.Yes | QMessageBox.No, parent)
        
        def exec(self):
            return self.mb.exec() == QMessageBox.Yes
    
    class InfoBar:
        @staticmethod
        def success(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            QMessageBox.information(parent, title, content)
        
        @staticmethod
        def warning(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            QMessageBox.warning(parent, title, content)
        
        @staticmethod
        def error(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            QMessageBox.critical(parent, title, content)
        
        @staticmethod
        def info(title, content, orient=1, isClosable=True, position=None, duration=3000, parent=None):
            QMessageBox.information(parent, title, content)
    
    class InfoBarPosition:
        TOP = None
    
    class StrongBodyLabel(QLabel):
        def __init__(self, text, parent=None):
            super().__init__(text, parent)
            self.setStyleSheet("font-weight: bold; font-size: 14px;")

class LogControlCard(CardWidget):
    """Log control card, providing export and clear log functions"""
    
    def __init__(self, parent=None, lang=None, central_log_handler=None):
        """
        Initialize log control card
        
        Args:
            parent: parent control
            lang: language manager
            central_log_handler: central log handler instance
        """
        super().__init__(parent)
        self.lang = lang
        self.central_log_handler = central_log_handler
        self.setupUI()
    
    def setupUI(self):
        """Set UI layout"""
        # main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(15)
        
        # Title
        title = StrongBodyLabel(self.lang.get("log_management") if self.lang else "Log Management")
        main_layout.addWidget(title)
        
        # button area
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        # Export log button
        self.export_btn = PushButton(FluentIcon.SAVE, self.lang.get("export_logs") if self.lang else "Export Logs")
        self.export_btn.setFixedHeight(36)
        self.export_btn.clicked.connect(self.exportLogs)
        
        # Clear log button
        self.clear_btn = PushButton(FluentIcon.DELETE, self.lang.get("clear_logs") if self.lang else "Clear Logs")
        self.clear_btn.setFixedHeight(36)
        self.clear_btn.clicked.connect(self.confirmClearLogs)
        
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.clear_btn)
        button_layout.addStretch()
        
        main_layout.addLayout(button_layout)
    
    def exportLogs(self):
        """Export logs to file"""
        if not self.central_log_handler or not hasattr(self.central_log_handler, '_log_entries') or not self.central_log_handler._log_entries:
            self.showMessage("warning", self.lang.get("export_failed") if self.lang else "Export Failed", 
                            self.lang.get("error_exporting_logs", "No logs to export") if self.lang else "No logs to export")
            return
        
        # Get the main window as the parent control
        main_window = self.window()
        parent = main_window if main_window else self
        
        # Open file dialog
        file_path, _ = QFileDialog.getSaveFileName(
            parent,
            self.lang.get("save_log_file") if self.lang else "Save Log File",
            os.path.join(os.path.expanduser("~"), "roblox_audio_extractor_logs.txt"),
            "Text Files (*.txt);;All Files (*)"
        )
        
        if not file_path:
            return  # User canceled the operation
        
        try:
            # Write log to file
            with open(file_path, 'w', encoding='utf-8') as f:
                for entry in self.central_log_handler._log_entries:
                    f.write(f"{entry}\n")
                    
            # Show success message
            self.showMessage(
                "success",
                self.lang.get("export_successful") if self.lang else "Export Successful",
                self.lang.get("logs_exported_to", file_path) if self.lang else f"Logs exported to: {file_path}"
            )
        except Exception as e:
            # Show error message
            self.showMessage(
                "error",
                self.lang.get("export_failed") if self.lang else "Export Failed",
                self.lang.get("error_exporting_logs", str(e)) if self.lang else f"Error exporting logs: {str(e)}"
            )
    
    def confirmClearLogs(self):
        """Display a confirmation dialog box to confirm whether to clear the log."""
        if not self.central_log_handler:
            self.showMessage("error", "Error", "Central log handler not available")
            return
            
        # Get the main window as the parent control to ensure that the dialog box is displayed correctly
        main_window = self.window()
        parent = main_window if main_window else self
        
        # Create confirmation dialog
        title = self.lang.get("confirm_clear_logs") if self.lang else "Clear Logs"
        content = self.lang.get("confirm_clear_logs_message") if self.lang else "Are you sure you want to clear all logs? This operation cannot be undone."
        
        # Show confirmation dialog
        confirm_box = MessageBox(title, content, parent)
        if confirm_box.exec():
            self.clearLogs()
    
    def clearLogs(self):
        """Clear all logs"""
        if not self.central_log_handler:
            self.showMessage("error", self.lang.get("clear_failed") if self.lang else "Clear Failed", 
                            self.lang.get("error_clearing_logs", "Central log handler not available") if self.lang else "Central log handler not available")
            return
        
        try:
            # Check if there is clear_logs method
            if hasattr(self.central_log_handler, 'clear_logs'):
                self.central_log_handler.clear_logs()
            elif hasattr(self.central_log_handler, '_log_entries'):
                # Manually clear logs
                self.central_log_handler._log_entries.clear()
                # Clear all text editing controls
                if hasattr(self.central_log_handler, '_text_edits'):
                    for text_edit in self.central_log_handler._text_edits:
                        if text_edit:
                            text_edit.clear()
            else:
                self.showMessage("error", self.lang.get("clear_failed") if self.lang else "Clear Failed", 
                               self.lang.get("error_clearing_logs", "Cannot clear logs") if self.lang else "Cannot clear logs")
                return
            
            # Show success message
            self.showMessage("success", 
                           self.lang.get("clear_successful") if self.lang else "Clear Successful", 
                           self.lang.get("logs_cleared") if self.lang else "All logs have been cleared")
        except Exception as e:
            # Show error message
            self.showMessage("error", 
                           self.lang.get("clear_failed") if self.lang else "Clear Failed", 
                           self.lang.get("error_clearing_logs", str(e)) if self.lang else f"Error clearing logs: {str(e)}")
    
    def showMessage(self, msg_type, title, content):
        """Show message notification
        
        Args:
            msg_type: message type (success, warning, error)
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