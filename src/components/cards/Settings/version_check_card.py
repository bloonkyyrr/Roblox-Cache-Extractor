from PyQt5.QtCore import pyqtSignal, Qt, QThread, QUrl, QSize, QPoint, QPropertyAnimation, QEasingCurve, QEvent
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDialog, QApplication,
    QMessageBox, QSizePolicy, QCheckBox, QPushButton, QDesktopWidget,
    QDialogButtonBox, QFrame, QTextEdit, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QDesktopServices, QColor, QFont, QPainter, QPainterPath, QBrush
import requests
import json
import os
import logging
import time

# Import Qt constants
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAbstractScrollArea

# Import PyQt-Fluent-Widgets
from qfluentwidgets import (
    CardWidget, SettingCard, SwitchButton, PushButton, 
    InfoBar, InfoBarPosition, FluentIcon, SwitchSettingCard,
    StrongBodyLabel, BodyLabel, TextEdit, TitleLabel, Dialog,
    MessageBox, SubtitleLabel, PrimaryPushButton, IconWidget,
    ScrollArea, SimpleCardWidget, TransparentToolButton,
    isDarkTheme, setFont
)

# ImportMaskDialogBase
try:
    from qfluentwidgets.components.dialog_box.mask_dialog_base import MaskDialogBase
except ImportError:
    try:
        from qfluentwidgets import MaskDialogBase
    except ImportError:
        print("Warning: Unable to import MaskDialogBase, version detection may not work properly")
        # Create a simple replacement class
        class MaskDialogBase(QDialog):
            def __init__(self, parent=None):
                super().__init__(parent)
                self.widget = QWidget(self)
                layout = QVBoxLayout(self)
                layout.addWidget(self.widget)
            
            def setMaskColor(self, color):
                pass
                
            def setShadowEffect(self, blurRadius=0, offset=(0, 0), color=None):
                pass

# Global language manager reference, initialized in the main program
lang = None

# Default translation, used if lang is not initialized
DEFAULT_TRANSLATIONS = {
    "version_check_settings": "Version detection settings",
    "auto_check_update": "Automatically detect updates on startup",
    "check_update_now": "Check for updates now",
    "checking_update": "Checking for updates...",
    "latest_version": "Latest version: {}",
    "current_version": "Current version: {}",
    "update_available": "A new version is available!",
    "already_latest": "Already the latest version",
    "check_failed": "Failed to check for updates: {}",
    "release_notes": "Update content",
    "go_to_update": "Go to update",
    "close": "Close"
}

logger = logging.getLogger(__name__)

def get_text(key, *args):
    """Get the translation text, use default value if lang is not initialized"""
    if lang and hasattr(lang, 'get'):
        text = lang.get(key)
        if text is not None and args:
            try:
                return text.format(*args)
            except:
                return text
        return text
    if args:
        try:
            text = DEFAULT_TRANSLATIONS.get(key, key)
            if text is not None:
                return text.format(*args)
            return key
        except Exception:
            return DEFAULT_TRANSLATIONS.get(key, key)
    return DEFAULT_TRANSLATIONS.get(key, key)

class UpdateDialog(MaskDialogBase):

    
    def __init__(self, title, version, release_notes, release_url, parent=None):
        """Initialize update dialog
        
        Args:
            title: dialog box title
            version: latest version number
            release_notes: update content
            release_url: update link
            parent: parent window
        """
        super(UpdateDialog, self).__init__(parent)
        
        # Save necessary data
        self.release_url = release_url
        self.release_notes = release_notes
        self.version = version
        self.title = title
        
        # Set window properties
        self.setWindowTitle(title)
        self.setMaskColor(QColor(0, 0, 0, 120))  # translucent black mask
        
        # Create dialog content
        self.setupUI()
        
        # Add nice shadow effects
        self.setShadowEffect(blurRadius=40, offset=(0, 6), color=QColor(0, 0, 0, 60))
    
    def setupUI(self):
        """Settings dialog UI"""
        # Get the content area of the dialog box
        self.widget.setFixedWidth(520)
        self.widget.setMinimumHeight(480)
        
        # Set border fillets and styles
        if isDarkTheme():
            self.widget.setStyleSheet("""
                background-color: #2b2b2b;
                border-radius: 10px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            """)
            text_color = "#ffffff"
            secondary_color = "rgba(255, 255, 255, 0.65)"
            card_bg = "#363636"
            separator_color = "rgba(255, 255, 255, 0.1)"
        else:
            self.widget.setStyleSheet("""
                background-color: white;
                border-radius: 10px;
                border: 1px solid rgba(0, 0, 0, 0.1);
            """)
            text_color = "#202020"
            secondary_color = "rgba(0, 0, 0, 0.65)"
            card_bg = "#f5f5f5"
            separator_color = "rgba(0, 0, 0, 0.08)"
        
        # Create main layout
        self.mainLayout = QVBoxLayout(self.widget)
        self.mainLayout.setContentsMargins(24, 20, 24, 24)
        self.mainLayout.setSpacing(16)
        
        # === Title bar area ===
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(12)
        
        # Add title icon
        icon = IconWidget(FluentIcon.UPDATE, self.widget)
        icon.setFixedSize(28, 28)
        
        # title text
        titleLabel = TitleLabel(self.title, self.widget)
        titleLabel.setStyleSheet(f"color: {text_color}; font-weight: bold;")
        
        # close button
        closeBtn = TransparentToolButton(FluentIcon.CLOSE, self.widget)
        closeBtn.setFixedSize(32, 32)
        closeBtn.setIconSize(QSize(16, 16))
        closeBtn.clicked.connect(self.reject)
        
        header.addWidget(icon)
        header.addWidget(titleLabel, 1)
        header.addWidget(closeBtn)
        
        self.mainLayout.addLayout(header)
        
        # === Version information area ===
        versionInfo = QHBoxLayout()
        versionInfo.setContentsMargins(0, 4, 0, 4)
        
        # Get theme color
        themeColor = self._getThemeColor()
        
        # Latest version label
        versionLabel = StrongBodyLabel(get_text("latest_version", self.version))
        versionLabel.setStyleSheet(f"color: {themeColor.name()};")
        
        versionInfo.addWidget(versionLabel)
        versionInfo.addStretch()
        
        self.mainLayout.addLayout(versionInfo)
        
        # === Update content title area ===
        notesHeader = QHBoxLayout()
        notesHeader.setContentsMargins(0, 12, 0, 8)  # Add a top margin to replace the visual effect of a divider
        notesHeader.setSpacing(8)
        
        # add icon
        noteIcon = IconWidget(FluentIcon.DOCUMENT, self.widget)
        noteIcon.setFixedSize(16, 16)
        
        # Update content title
        notesTitle = SubtitleLabel(get_text("release_notes"))
        
        notesHeader.addWidget(noteIcon)
        notesHeader.addWidget(notesTitle)
        notesHeader.addStretch()
        
        self.mainLayout.addLayout(notesHeader)
        
        # === Update content card ===
        contentCard = SimpleCardWidget(self.widget)
        contentCard.setBorderRadius(8)
        contentCard.setStyleSheet(f"""
            background-color: {card_bg};
            border-radius: 8px;
            border: none;
        """)
        
        contentLayout = QVBoxLayout(contentCard)
        contentLayout.setContentsMargins(16, 16, 16, 16)
        
        # Format and display updates
        self.notesEdit = TextEdit(contentCard)
        self.notesEdit.setReadOnly(True)
        self.notesEdit.setText(self._formatReleaseNotes(self.release_notes))
        self.notesEdit.setStyleSheet(f"""
            border: none;
            background-color: transparent;
            color: {text_color};
            selection-background-color: {themeColor.name()};
        """)
        self.notesEdit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.notesEdit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.notesEdit.setMinimumHeight(200)
        
        # Set document margins to 0
        try:
            document = self.notesEdit.document()
            if document:
                document.setDocumentMargin(0)
        except:
            pass
        
        contentLayout.addWidget(self.notesEdit)
        
        self.mainLayout.addWidget(contentCard, 1)  # Add a stretch factor to make the content area scalable
        
        # === Button area ===
        buttonLayout = QHBoxLayout()
        buttonLayout.setContentsMargins(0, 8, 0, 0)
        buttonLayout.setSpacing(12)
        
        # Cancel button
        self.cancelButton = PushButton(get_text("close"))
        self.cancelButton.clicked.connect(self.reject)
        
        # update button
        self.updateButton = PrimaryPushButton(get_text("go_to_update"))
        self.updateButton.setIcon(FluentIcon.LINK)
        self.updateButton.clicked.connect(self.openUpdateUrl)
        
        # Resize button
        self.cancelButton.setMinimumWidth(100)
        self.updateButton.setMinimumWidth(140)
        
        buttonLayout.addStretch(1)
        buttonLayout.addWidget(self.cancelButton)
        buttonLayout.addWidget(self.updateButton)
        
        self.mainLayout.addLayout(buttonLayout)
    
    def _getThemeColor(self):
        """Get theme color"""
        try:
            # Try using the theme color of qfluentwidgets
            try:
                from qfluentwidgets import themeColor
                return themeColor()
            except (ImportError, AttributeError):
                pass
                
            # Default blue
            return QColor(0, 120, 212)
        except:
            return QColor(0, 120, 212)
    
    def _formatReleaseNotes(self, notes):
        """Format release notes content to make it more beautiful"""
        if not notes:
            return ""
            
        # Replace Markdown titles with uppercase bold text
        formatted = notes
        
        # Make sure there is enough space before and after each bullet
        formatted = formatted.replace("\n- ", "\n\n- ")
        
        # Make sure there is enough space between paragraphs
        formatted = formatted.replace("\n\n\n", "\n\n")
        
        # Handling Markdown headers
        lines = formatted.split("\n")
        result = []
        
        for line in lines:
            if line.startswith("## "):
                result.append("\n" + line.replace("## ", "").upper() + "\n")
            elif line.startswith("# "):
                result.append("\n" + line.replace("# ", "").upper() + "\n")
            else:
                result.append(line)
                
        return "\n".join(result)
    
    def openUpdateUrl(self):
        """Open update link"""
        QDesktopServices.openUrl(QUrl(self.release_url))
        self.accept()

class VersionCheckerThread(QThread):
    """Version check thread"""
    version_checked = pyqtSignal(dict)
    check_failed = pyqtSignal(str)
    
    def __init__(self, current_version):
        super().__init__()
        self.current_version = current_version
        self.repo_url = "https://api.github.com/repos/bloonkyyrr/Roblox-Cache-Extractor/releases/latest"
        self.max_retries = 3  # Maximum number of retries
        
        # Request headers to avoid GitHub API rate limits
        self.headers = {
            'User-Agent': f'Roblox-Cache-Extractor/{current_version}',
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def run(self):
        """Run version check"""
        # Add a small delay to give the UI time to display the "Checking" status
        time.sleep(0.5)
        
        retries = 0
        while retries < self.max_retries:
            try:
                # Get the latest version information through GitHub API
                response = requests.get(self.repo_url, headers=self.headers, timeout=10)
                
                # Check if rate limit is encountered
                if response.status_code == 403 and 'X-RateLimit-Remaining' in response.headers:
                    remaining = int(response.headers.get('X-RateLimit-Remaining', 0))
                    if remaining == 0:
                        reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
                        current_time = int(time.time())
                        wait_time = max(0, reset_time - current_time)
                        
                        if wait_time > 0 and retries < self.max_retries - 1:
                            logger.warning(f"GitHub API rate limit reached. Retrying in {wait_time} seconds...")
                            time.sleep(min(wait_time, 30))  # Wait up to 30 seconds
                            retries += 1
                            continue
                        else:
                            error_msg = "GitHub API rate limit, please try again later"
                            logger.error(error_msg)
                            self.check_failed.emit(error_msg)
                            return
                
                # Handle other HTTP errors
                response.raise_for_status()
                
                data = response.json()
                latest_version = data['tag_name'].lstrip('v')  # Remove the 'v' prefix before the version number
                
                # Return version information
                result = {
                    'latest_version': latest_version,
                    'current_version': self.current_version,
                    'has_update': self._compare_versions(self.current_version, latest_version),
                    'release_url': data['html_url'],
                    'release_notes': data['body']
                }
                self.version_checked.emit(result)
                return
                
            except requests.exceptions.RequestException as e:
                retries += 1
                if retries >= self.max_retries:
                    error_msg = f"Network request failed: {str(e)}"
                    logger.error(error_msg)
                    self.check_failed.emit(error_msg)
                    return
                else:
                    # Wait before retrying (using exponential backoff strategy)
                    wait_time = 2 ** retries
                    logger.warning(f"Request failed. Retrying in {wait_time} seconds ({retries}/{self.max_retries})...")
                    time.sleep(wait_time)
            
            except Exception as e:
                error_msg = f"Version check failed: {str(e)}"
                logger.error(error_msg)
                self.check_failed.emit(error_msg)
                return
    
    def _compare_versions(self, current, latest):
        """Compare version numbers and return True if there is an update"""
        try:
            # Split version number
            current_parts = list(map(int, current.split('.')))
            latest_parts = list(map(int, latest.split('.')))
            
            # Make sure the version number lists are the same length
            while len(current_parts) < len(latest_parts):
                current_parts.append(0)
            while len(latest_parts) < len(current_parts):
                latest_parts.append(0)
            
            # bit by bit comparison
            for i in range(len(current_parts)):
                if latest_parts[i] > current_parts[i]:
                    return True
                elif latest_parts[i] < current_parts[i]:
                    return False
            
            # The version number is exactly the same
            return False
            
        except Exception as e:
            logger.error(f"Version comparison error: {str(e)}")
            return False

def createSeparator(parent=None):
    """Create dividers"""
    separator = QFrame(parent)
    separator.setFrameShape(QFrame.HLine)
    separator.setFrameShadow(QFrame.Sunken)
    separator.setStyleSheet("background-color: rgba(200, 200, 200, 0.3); margin: 0px 0px; height: 1px;")
    return separator

class VersionCheckCard(QWidget):
    """Version detection settings card"""
    
    def __init__(self, config_manager, current_version, parent=None):
        """Initial version detection card
        
        Args:
            config_manager: Configuration manager instance
            current_version: current application version
            parent: parent control
        """
        super().__init__(parent)
        self.config_manager = config_manager
        self.current_version = current_version
        
        # Read settings from configuration
        self.auto_check = self.config_manager.get("auto_check_update", True)
        
        # Initialization interface
        self.setupFluentUI()
        
        # If automatic checking is set up, checks for updates on startup
        if self.auto_check:
            self.checkUpdate()
    
    def setupFluentUI(self):
        """Setting up the interface using PyQt-Fluent-Widgets"""
        # Delete all existing child controls before creating a new layout
        for child in self.children():
            if isinstance(child, QWidget):
                child.deleteLater()
        
        # Create new layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        # Determine theme color
        if hasattr(isDarkTheme, '__call__') and isDarkTheme():
            # dark theme
            text_color = "#ffffff"
            secondary_text_color = "rgba(255, 255, 255, 0.6)"
            separator_color = "rgba(255, 255, 255, 0.1)"
        else:
            # light theme
            text_color = "#333333"
            secondary_text_color = "rgba(0, 0, 0, 0.6)"
            separator_color = "rgba(0, 0, 0, 0.1)"
        
        # Create master card
        main_card = CardWidget(self)
        main_card.setBorderRadius(8)
        
        # Set the card style to ensure there are no unnecessary borders
        main_card.setStyleSheet("""
            border: none;
        """)
        
        main_card_layout = QVBoxLayout(main_card)
        main_card_layout.setContentsMargins(20, 15, 20, 20)
        main_card_layout.setSpacing(12)
        
        # title area
        title_layout = QHBoxLayout()
        title_layout.setSpacing(10)
        
        # Add title icon
        title_icon = IconWidget(FluentIcon.SETTING, main_card)
        title_icon.setFixedSize(20, 20)
        
        # title text
        title_label = StrongBodyLabel(get_text("version_check_settings"), main_card)
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        
        title_layout.addWidget(title_icon)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        main_card_layout.addLayout(title_layout)
        
        # Automatically detect updates option
        auto_check_container = QWidget(main_card)
        auto_check_layout = QHBoxLayout(auto_check_container)
        auto_check_layout.setContentsMargins(0, 0, 0, 0)
        auto_check_layout.setSpacing(10)
        
        # add icon
        auto_icon = IconWidget(FluentIcon.UPDATE, auto_check_container)
        auto_icon.setFixedSize(16, 16)
        
        # Add text
        auto_check_label = BodyLabel(get_text("auto_check_update"), auto_check_container)
        
        # add switch
        self.auto_check_switch = SwitchButton(auto_check_container)
        self.auto_check_switch.setChecked(self.auto_check)
        self.auto_check_switch.checkedChanged.connect(self.onAutoCheckChanged)
        
        auto_check_layout.addWidget(auto_icon)
        auto_check_layout.addWidget(auto_check_label)
        auto_check_layout.addStretch()
        auto_check_layout.addWidget(self.auto_check_switch)
        
        main_card_layout.addWidget(auto_check_container)
        
        # Version information area
        version_info_container = QWidget(main_card)
        version_info_layout = QHBoxLayout(version_info_container)
        version_info_layout.setContentsMargins(0, 8, 0, 8)
        version_info_layout.setSpacing(10)
        
        # Add version information icon
        version_icon = IconWidget(FluentIcon.TAG, version_info_container)
        version_icon.setFixedSize(16, 16)
        
        # Version information label
        self.version_label = BodyLabel(get_text("current_version", self.current_version), version_info_container)
        self.version_label.setStyleSheet(f"color: {secondary_text_color};")
        
        version_info_layout.addWidget(version_icon)
        version_info_layout.addWidget(self.version_label)
        version_info_layout.addStretch()
        
        main_card_layout.addWidget(version_info_container)
        
        # Check update button area
        button_container = QWidget(main_card)
        button_layout = QHBoxLayout(button_container)
        button_layout.setContentsMargins(0, 8, 0, 0)
        button_layout.setSpacing(10)
        
        # Check for updates now button
        self.check_now_button = PrimaryPushButton(get_text("check_update_now"), button_container)
        self.check_now_button.setIcon(FluentIcon.SYNC)
        self.check_now_button.clicked.connect(self.checkUpdate)
        self.check_now_button.setMinimumWidth(140)  # Set the minimum width to make the button more beautiful
        
        button_layout.addStretch()
        button_layout.addWidget(self.check_now_button)
        
        main_card_layout.addWidget(button_container)
        
        # Add main card to layout
        layout.addWidget(main_card)

    def onAutoCheckChanged(self, checked):
        """Automatically check the response function for setting changes"""
        self.auto_check = checked
        self.config_manager.set("auto_check_update", checked)
    
    def checkUpdate(self):
        """Check for updates"""
        # Disable check button to avoid repeated clicks
        self.check_now_button.setEnabled(False)
        self.check_now_button.setText(get_text("checking_update"))
        
        # Create and start the inspection thread
        self.checker_thread = VersionCheckerThread(self.current_version)
        self.checker_thread.version_checked.connect(self.onVersionChecked)
        self.checker_thread.check_failed.connect(self.onCheckFailed)
        self.checker_thread.finished.connect(self.onCheckFinished)
        self.checker_thread.start()
    
    def onVersionChecked(self, result):
        """Response function for version check completion"""
        # Update version information label
        self.version_label.setText(
            f"{get_text('current_version', self.current_version)} | "
            f"{get_text('latest_version', result['latest_version'])}"
        )
        
        # Get main window instance
        main_window = self.window()
        
        # If there is an update, show a prompt
        if result['has_update']:
            # Use a custom dialog box to display update information and download links
            dialog = UpdateDialog(
                get_text("update_available"),
                result['latest_version'],
                result['release_notes'],
                result['release_url'],
                main_window
            )
            dialog.exec_()
        else:
            # Use InfoBar to display messages that are already in the latest version
            InfoBar.success(
                title=get_text("already_latest"),
                content=f"{get_text('current_version', self.current_version)}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=main_window  # Use main window as parent control
            )
    
    def onCheckFailed(self, error_msg):
        """Response function for version check failure"""
        # Get main window instance
        main_window = self.window()
        
        # Prepare error messages and solution tips
        display_msg = error_msg
        
        # Provide more specific solutions for different error types
        if "rate limit" in error_msg or "API rate limit" in error_msg:
            display_msg = (
                f"{error_msg}\n\n"
                f"Solutions:\n"
                f"1. Try again later\n"
                f"2. Set the environment variable SKIP_UPDATE_CHECK=1 to skip update checks\n"
                f"3. Disable automatic update checks in the configuration"
            )
        elif "timeout" in error_msg.lower():
            display_msg = (
                f"{error_msg}\n\n"
                f"Connection timed out. Check your network connection or proxy settings"
            )
        
        # Display on top using InfoBar
        InfoBar.error(
            title=get_text("check_failed", ""),
            content=display_msg,
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=8000,  # Increase display time to give users enough time to read the solution
            parent=main_window  # Use main window as parent control
        )
    
    def onCheckFinished(self):
        """Response function completed by version checking thread"""
        # Resume check button
        self.check_now_button.setEnabled(True)
        self.check_now_button.setText(get_text("check_update_now")) 
