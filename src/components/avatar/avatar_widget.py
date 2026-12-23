#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bloonkyyrr Avatar Widget - a sidebar navigation component that displays QQ avatars
"""

import os
import requests
from PyQt5.QtWidgets import QLabel, QVBoxLayout, QWidget
from PyQt5.QtGui import QImage, QPixmap, QPainter, QBrush, QColor, QFont
from PyQt5.QtCore import Qt, QSize, QTimer, QRect, pyqtSignal, QThread, QUrl
from PyQt5.QtGui import QDesktopServices

from qfluentwidgets import NavigationWidget, isDarkTheme, MessageBox

# Global language manager variables
lang = None

class AvatarDownloader(QThread):
    """Avatar download thread to avoid blocking the UI"""
    # Send a signal after the download is completed, the parameter is the downloaded image data
    downloadFinished = pyqtSignal(bytes)
    downloadError = pyqtSignal(str)

    def __init__(self, qq_number):
        super().__init__()
        self.qq_number = qq_number
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    def run(self):
        try:
            url = f"http://q1.qlogo.cn/g?b=qq&nk={self.qq_number}&s=100&t=1547904810"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                self.downloadFinished.emit(response.content)
            else:
                self.downloadError.emit(f"Failed to get avatar, status code: {response.status_code}")
        except Exception as e:
            self.downloadError.emit(f"Error downloading avatar: {str(e)}")


class AvatarWidget(NavigationWidget):
    """Customize avatar navigation component to display QQ avatar"""

    def __init__(self, qq_number="2824333590", parent=None):
        super().__init__(isSelectable=False, parent=parent)
        self.qq_number = qq_number
        self.avatar = None
        self.setFixedHeight(36)  # Set a fixed height consistent with other navigation buttons
        self.github_url = "https://github.com/bloonkyyrr"  # GitHub home page link
        
        # Timer for periodically updating avatars
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.refresh_avatar)
        self.update_timer.start(30 * 60 * 1000)  # Updated every 30 minutes
        
        # Download avatar now
        self.refresh_avatar()
    
    def refresh_avatar(self):
        """Refresh avatar"""
        self.downloader = AvatarDownloader(self.qq_number)
        self.downloader.downloadFinished.connect(self._on_avatar_downloaded)
        self.downloader.downloadError.connect(self._on_download_error)
        self.downloader.start()
    
    def _on_avatar_downloaded(self, content):
        """Processing after the avatar is downloaded"""
        image = QImage()
        if image.loadFromData(content):
            self.avatar = image.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.update()  # Update interface
        else:
            # You can set a default avatar when loading fails
            pass
    
    def _on_download_error(self, error_msg):
        """Handle download errors"""
        # You can set a default avatar
        pass
    
    def setCompacted(self, isCompacted):
        """Set whether to be in compact mode - this method will be automatically called by NavigationInterface"""
        super().setCompacted(isCompacted)  # Must call parent class method
        self.update()  # Update interface display

    def mousePressEvent(self, event):
        """Mouse press event handling"""
        super().mousePressEvent(event)
        if event.button() == Qt.LeftButton:
            self.showConfirmDialog()

    def showConfirmDialog(self):
        """Show confirmation dialog"""
        # Get the main window as the parent control to ensure that the dialog box is displayed correctly
        main_window = self.window()
        parent = main_window if main_window else self
        
        # Create confirmation dialog title and content (multi-language support)
        if lang:
            # Translate using the language manager
            title = lang.get("visit_github")
            content = lang.get("confirm_visit_github")
        else:
            # Default text
            title = "Visit GitHub"
            content = "Do you want to visit bloonkyyrr's GitHub page?"
        
        # Show confirmation dialog
        confirm_box = MessageBox(title, content, parent)
        if confirm_box.exec():
            self.openGitHubPage()

    def openGitHubPage(self):
        """Open GitHub home page"""
        QDesktopServices.openUrl(QUrl(self.github_url))
    
    def paintEvent(self, e):
        """Custom drawing function"""
        painter = QPainter(self)
        painter.setRenderHints(QPainter.SmoothPixmapTransform | QPainter.Antialiasing)

        painter.setPen(Qt.NoPen)

        if self.isPressed:
            painter.setOpacity(0.7)

        # draw background
        if self.isEnter:
            c = 255 if isDarkTheme() else 0
            painter.setBrush(QColor(c, c, c, 10))
            painter.drawRoundedRect(self.rect(), 5, 5)

        # Draw avatar
        if self.avatar:
            painter.translate(8, 6)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(self.avatar))
            painter.drawEllipse(0, 0, 24, 24)
            painter.translate(-8, -6)
        
        # Draw text - only shown in non-compact mode
        if not self.isCompacted:
            painter.setPen(Qt.white if isDarkTheme() else Qt.black)
            font = QFont('Segoe UI')
            font.setPixelSize(14)
            painter.setFont(font)
            painter.drawText(QRect(44, 0, 255, 36), Qt.AlignVCenter, 'bloonkyyrr') 