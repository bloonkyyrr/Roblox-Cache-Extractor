from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QFileDialog, QSizePolicy)
from PyQt5.QtGui import QColor
from qfluentwidgets import (CardWidget, StrongBodyLabel, CaptionLabel, 
                          BodyLabel, PrimaryPushButton, InfoBar, InfoBarPosition,
                          FluentIcon, IconWidget, StateToolTip, PushButton)
import os
import subprocess
import sys
import shutil

# global language variables
lang = None  # will be set by the main window before use

class FFmpegStatusCard(CardWidget):
    """FFmpeg status detection card"""

    # Signal: FFmpeg path updated
    ffmpegPathChanged = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.ffmpeg_path = ""
        self.setup_ui()
        
        # Use a timer to delay the check to make sure the UI is fully loaded, but use a silent check
        QTimer.singleShot(100, self.check_ffmpeg_silent)
    
    def setup_ui(self):
        """Set up UI components"""
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.setObjectName("ffmpegStatusCard")
        
        # main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(15)
        
        # Title row - with icon
        title_row = QHBoxLayout()
        title_icon = IconWidget(FluentIcon.MEDIA)
        title_icon.setFixedSize(20, 20)
        title = StrongBodyLabel(self.get_text("ffmpeg_status_title") or "FFmpeg status")
        title.setObjectName("ffmpegCardTitle")
        
        title_row.addWidget(title_icon)
        title_row.addSpacing(8)
        title_row.addWidget(title)
        title_row.addStretch()
        layout.addLayout(title_row)
        
        # Status line - improved visuals
        status_container = QWidget()
        status_container.setObjectName("statusContainer")
        status_container.setStyleSheet("""
            #statusContainer {
                background-color: rgba(200, 200, 200, 0.15);
                border-radius: 4px;
                border: 1px solid rgba(0, 0, 0, 0.08);
                padding: 2px;
            }
        """)
        
        status_row = QHBoxLayout(status_container)
        status_row.setContentsMargins(10, 8, 10, 8)
        status_row.setSpacing(10)
        
        status_label = BodyLabel(self.get_text("ffmpeg_status") or "FFmpeg status:")
        self.status_icon = IconWidget()
        self.status_icon.setFixedSize(16, 16)
        self.status_value = BodyLabel("")
        self.status_value.setObjectName("statusValue")
        
        status_row.addWidget(status_label)
        status_row.addWidget(self.status_icon)
        status_row.addWidget(self.status_value)
        status_row.addStretch()
        layout.addWidget(status_container)
        
        # Prompt message
        self.info_label = CaptionLabel()
        self.info_label.setWordWrap(True)
        self.info_label.setObjectName("infoLabel")
        layout.addWidget(self.info_label)
        
        # Button row - add two buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        # Test button
        self.detect_btn = PushButton(
            FluentIcon.SYNC,
            self.get_text("detect_ffmpeg") or "Detect FFmpeg"
        )
        # Connect to detection method with message box
        self.detect_btn.clicked.connect(self.check_ffmpeg)
        
        # browse button
        self.browse_btn = PrimaryPushButton(
            FluentIcon.FOLDER_ADD,
            self.get_text("browse_ffmpeg") or "Browse FFmpeg"
        )
        self.browse_btn.clicked.connect(self.browse_ffmpeg)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.detect_btn)
        btn_layout.addWidget(self.browse_btn)
        layout.addLayout(btn_layout)
    
    def check_ffmpeg_silent(self):
        """Silently checks if FFmpeg is available and updates the UI (without showing the message box)"""
        # Execute the check directly without displaying status prompts and message boxes
        self._perform_check(None, show_infobar=False)
    
    def check_ffmpeg(self):
        """Check if FFmpeg is available and update UI (show message box)"""
        # Create a status reminder
        state_tooltip = StateToolTip(
            self.get_text("detecting") or "Detecting",
            self.get_text("detecting_ffmpeg") or "Detecting FFmpeg...",
            self.window()
        )
        state_tooltip.show()
        
        # Use QTimer to ensure UI updates
        QTimer.singleShot(300, lambda: self._perform_check(state_tooltip, show_infobar=True))
    
    def _perform_check(self, state_tooltip=None, show_infobar=True):
        """Perform actual FFmpeg checks
        
        Args:
            state_tooltip: state tooltip object, if it is None, the state will not be displayed.
            show_infobar: whether to display the top message bar
        """
        is_available = self.is_ffmpeg_available()
        path_found = self._find_ffmpeg_path() if is_available else ""
        
        if is_available:
            # Update UI to be available
            self.status_icon.setIcon(FluentIcon.ACCEPT)
            self.status_value.setText(self.get_text("available") or "Available")
            self.status_value.setStyleSheet("color: #2ECC71;")  # green
            
            # Update message text
            if path_found:
                self.info_label.setText(
                    (self.get_text("ffmpeg_available_info_path") or 
                    f"FFmpeg is available at {path_found}. Duration classification can work normally.")
                )
            else:
                self.info_label.setText(
                    self.get_text("ffmpeg_available_info") or 
                    "FFmpeg is available and the sorting by duration function works fine."
                )
            
            # Update status prompt
            if state_tooltip:
                state_tooltip.setContent(self.get_text("ffmpeg_detected") or "FFmpeg detection completed")
                state_tooltip.setState(True)
                QTimer.singleShot(2000, state_tooltip.close)
            
            # Show top message bar (only if needed)
            if show_infobar:
                self._show_top_info_bar(
                    "success", 
                    self.get_text("ffmpeg_available") or "FFmpeg is available", 
                    self.get_text("ffmpeg_available_message") or "FFmpeg is installed and the classification by duration function works normally."
                )
        else:
            # Update UI to unavailable state
            self.status_icon.setIcon(FluentIcon.CANCEL)
            self.status_value.setText(self.get_text("not_available") or "Not available")
            self.status_value.setStyleSheet("color: #E74C3C;")  # red
            
            self.info_label.setText(
                self.get_text("ffmpeg_not_available_info") or 
                "FFmpeg is not installed or not in the system PATH. Sorting by duration will not work properly."
            )
            
            # Update status prompt
            if state_tooltip:
                state_tooltip.setContent(self.get_text("ffmpeg_not_detected") or "FFmpeg not detected")
                state_tooltip.setState(False)
                QTimer.singleShot(2000, state_tooltip.close)
            
            # Show top warning message bar (only if needed)
            if show_infobar:
                self._show_top_info_bar(
                    "warning", 
                    self.get_text("ffmpeg_not_available") or "FFmpeg is not available", 
                    self.get_text("ffmpeg_not_available_message") or 
                    "FFmpeg is not detected and the sorting by duration feature may not work properly. Please click 'Browse FFmpeg' to set it manually."
                )
    
    def _find_ffmpeg_path(self) -> str:
        """Find FFmpeg path"""
        # If there is a custom path, return first
        if self.ffmpeg_path and os.path.exists(self.ffmpeg_path):
            return self.ffmpeg_path
            
        # Find in system PATH
        ffmpeg_cmd = "ffmpeg.exe"
        
        try:
            # Find FFmpeg with the Windows where command.
            result = subprocess.run(
                ["where", ffmpeg_cmd],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
                
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().split('\n')[0]
                
            # If the above fails, try using shutil
            path = shutil.which(ffmpeg_cmd)
            if path:
                return path
                
        except Exception:
            pass
            
        return ""
    
    def is_ffmpeg_available(self) -> bool:
        """Check if FFmpeg is available"""
        try:
            subprocess_flags = subprocess.CREATE_NO_WINDOW

            # First check if there is ffmpeg in PATH
            result = subprocess.run(
                ["ffmpeg", "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess_flags
            )
            if result.returncode == 0:
                return True
            
            # If there is a custom path, check the path
            if self.ffmpeg_path and os.path.exists(self.ffmpeg_path):
                result = subprocess.run(
                    [self.ffmpeg_path, "-version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess_flags
                )
                return result.returncode == 0
                
            return False
        except Exception:
            return False
    
    def browse_ffmpeg(self):
        """Browse to select the FFmpeg executable file"""
        file_filter = "Executable files (*.exe)"
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            self.get_text("select_ffmpeg") or "Select FFmpeg executable file", 
            "", 
            file_filter
        )
        
        if file_path:
            # Show status prompt
            state_tooltip = StateToolTip(
                self.get_text("verifying") or "Verifying",
                self.get_text("verifying_ffmpeg") or "Verifying FFmpeg...",
                self.window()
            )
            state_tooltip.show()
            
            # Verify that the selected file is actually FFmpeg
            try:
                subprocess_flags = subprocess.CREATE_NO_WINDOW
                
                result = subprocess.run(
                    [file_path, "-version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess_flags
                )
                
                if result.returncode == 0 and b"ffmpeg" in result.stdout.lower():
                    self.ffmpeg_path = file_path
                    self.ffmpegPathChanged.emit(file_path)
                    
                    # Update status prompt
                    state_tooltip.setContent(self.get_text("ffmpeg_set_success") or "FFmpeg path set successfully")
                    state_tooltip.setState(True)
                    QTimer.singleShot(2000, state_tooltip.close)
                    
                    # Show success message bar at top
                    self._show_top_info_bar(
                        "success",
                        self.get_text("success") or "success",
                        self.get_text("ffmpeg_set_success") or "FFmpeg path set successfully"
                    )
                    
                    # Update UI state (use silence detection to avoid showing message box twice)
                    self.check_ffmpeg_silent()
                else:
                    # Update status prompt
                    state_tooltip.setContent(self.get_text("invalid_ffmpeg") or "The selected file is not a valid FFmpeg executable")
                    state_tooltip.setState(False)
                    QTimer.singleShot(2000, state_tooltip.close)
                    
                    # Show top error message bar
                    self._show_top_info_bar(
                        "error",
                        self.get_text("error") or "Error",
                        self.get_text("invalid_ffmpeg") or "The selected file is not a valid FFmpeg executable"
                    )
            except Exception as e:
                # Update status prompt
                state_tooltip.setContent(self.get_text("ffmpeg_error") or "FFmpeg verification failed")
                state_tooltip.setState(False)
                QTimer.singleShot(2000, state_tooltip.close)
                
                # Show top error message bar
                self._show_top_info_bar(
                    "error",
                    self.get_text("error") or "Error",
                    self.get_text("ffmpeg_error") or f"FFmpeg verification failed: {str(e)}"
                )
    
    def _show_top_info_bar(self, type_name: str, title: str, content: str):
        """Show top message bar"""
        if type_name == "success":
            InfoBar.success(
                title=title,
                content=content,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=4000,
                parent=self.window()
            )
        elif type_name == "warning":
            InfoBar.warning(
                title=title,
                content=content,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=4000,
                parent=self.window()
            )
        elif type_name == "error":
            InfoBar.error(
                title=title,
                content=content,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=4000,
                parent=self.window()
            )
        else:
            InfoBar.info(
                title=title,
                content=content,
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=4000,
                parent=self.window()
            )
    
    def setFFmpegPath(self, path: str):
        """Set FFmpeg path"""
        if path and os.path.exists(path):
            self.ffmpeg_path = path
            self.check_ffmpeg_silent()  # Use silent detection to avoid automatic pop-up message boxes
    
    def get_text(self, key: str) -> str | None:
        """Get translated text"""
        if lang is None:
            return None
        return lang.get(key) 