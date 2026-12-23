from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QColorDialog,
    QRadioButton, QButtonGroup, QLabel, QGridLayout,
    QPushButton
)

# Try importing PyQt-Fluent-Widgets
try:
    from qfluentwidgets import (
        CardWidget, SettingCard, PushButton, FluentIcon,
        setThemeColor, ColorConfigItem, ColorValidator, ColorSerializer
    )
    # Try importing CustomColorSettingCard from settings package
    try:
        from qfluentwidgets.components.settings import CustomColorSettingCard
        HAS_FLUENT_WIDGETS = True
    except ImportError:
        # Try importing from another location
        try:
            from qfluentwidgets import CustomColorSettingCard
            HAS_FLUENT_WIDGETS = True
        except ImportError:
            HAS_FLUENT_WIDGETS = False
            print("Warning: Unable to import CustomColorSettingCard component, base version of theme color settings card will be used")
except ImportError:
    HAS_FLUENT_WIDGETS = False
    print("Warning: Unable to import qfluentwidgets module, base version of theme color settings card will be used")

# Global language manager reference, initialized in the main program
lang = None

# Default translation, used if lang is not initialized
DEFAULT_TRANSLATIONS = {
    "theme_color_settings": "Theme color settings",
    "theme_color_default": "Default color",
    "theme_color_custom": "Custom color",
    "theme_color_choose": "Choose color",
    "theme_color_presets": "Default color"
}

# Default theme color - this color will never be modified
DEFAULT_THEME_COLOR = "#29F1FF"

def get_text(key):
    """Get the translation text, use default value if lang is not initialized"""
    if lang and hasattr(lang, 'get'):
        return lang.get(key)
    return DEFAULT_TRANSLATIONS.get(key, key)

class ColorButton(QWidget):
    """Simplified color buttons"""
    
    # Define signal
    colorClicked = pyqtSignal(QColor)
    
    def __init__(self, color, size=30, parent=None):
        super().__init__(parent)
        self.color = color
        self.fixed_size = size  # Avoid conflicts with QWidget.size()
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(color.name())
        
    def paintEvent(self, event):
        from PyQt5.QtGui import QPainter, QPen, QBrush
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw color squares
        painter.setPen(QPen(Qt.gray, 1))
        painter.setBrush(QBrush(self.color))
        painter.drawRoundedRect(1, 1, self.width()-2, self.height()-2, 4, 4)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Note: pyqtSignal.emit may report an error during static type checking, but it will run normally during actual operation.
            self.colorClicked.emit(self.color)
        super().mousePressEvent(event)

class ColorPresetPanel(QWidget):
    """Simplified color preset panel"""
    
    colorSelected = pyqtSignal(QColor)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUI()
        
    def setupUI(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Streamlined preset color list
        presets = [
            "#0078d4", "#2d7d9a", "#00b7c3", "#038387", "#00cc6a",
            "#10893e", "#107c10", "#7a7574", "#5c2e91", "#8764b8",
            "#8e562e", "#c74634", "#f7630c", "#ca5010", "#ffaa44"
        ]
        
        row, col = 0, 0
        for color_hex in presets:
            color = QColor(color_hex)
            btn = ColorButton(color)
            btn.colorClicked.connect(self.onButtonClicked)
            layout.addWidget(btn, row, col)
            
            col += 1
            if col >= 5:  # 5 colors per row
                col = 0
                row += 1
    
    def onButtonClicked(self, color):
        """Handle button click event"""
        # Note: pyqtSignal.emit may report an error during static type checking, but it will run normally during actual operation.
        self.colorSelected.emit(color)

class CustomThemeColorCard(QWidget):
    """Theme color settings card"""

    colorChanged = pyqtSignal(QColor)  # color change signal

    def __init__(self, config_manager, parent=None):
        """Initialize theme color setting card
        
        Args:
            config_manager: Configuration manager instance
            parent: parent control
        """
        super().__init__(parent)
        self.config_manager = config_manager
        
        # Fixed default theme color that never changes
        self.defaultColor = QColor(DEFAULT_THEME_COLOR)
        
        # Read user settings from configuration
        self.useCustom = self.config_manager.get("use_custom_theme_color", False)
        
        # Read saved custom colors
        saved_color = self.config_manager.get("theme_color", DEFAULT_THEME_COLOR)
        self.customColor = QColor(saved_color)
        
        # Initialization interface
        if HAS_FLUENT_WIDGETS:
            self.setupFluentUI()
        else:
            self.setupBasicUI()
        
        # Apply current theme colors
        self.applyCurrentThemeColor()
    
    def applyCurrentThemeColor(self):
        """Apply current theme colors (according to user settings)"""
        if self.useCustom:
            self.applyThemeColor(self.customColor)
        else:
            self.applyThemeColor(self.defaultColor)
    
    def setupFluentUI(self):
        """Setting up the interface using PyQt-Fluent-Widgets"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        try:
            # Create color configuration items and adjust parameters according to the API of qfluentwidgets
            colorConfigItem = ColorConfigItem(
                group="Appearance", 
                name="ThemeColor", 
                default=self.customColor
            )
            
            # Create a custom color settings card
            self.colorCard = CustomColorSettingCard(
                configItem=colorConfigItem,
                icon=FluentIcon.PALETTE,
                title=get_text("theme_color_settings") or "Theme color settings",
                content="",
                parent=self
            )
            
            # Connect signal
            self.colorCard.colorChanged.connect(self.onColorChanged)
            
            # Add to layout
            layout.addWidget(self.colorCard)
        except Exception as e:
            print(f"Error creating Fluent interface: {e}")
            # If an error occurs, return to the basic interface
            self.setupBasicUI()
        
    def setupBasicUI(self):
        """Set up the basic interface"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Add title
        title = QLabel(get_text("theme_color_settings") or "Theme color settings")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        # radio button group
        self.radio_widget = QWidget()
        self.radio_layout = QVBoxLayout(self.radio_widget)
        self.radio_layout.setContentsMargins(0, 8, 0, 8)
        self.radio_layout.setSpacing(10)
        
        self.default_radio = QRadioButton(get_text("theme_color_default") or "Default color")
        self.custom_radio = QRadioButton(get_text("theme_color_custom") or "Custom color")
        
        self.radio_layout.addWidget(self.default_radio)
        self.radio_layout.addWidget(self.custom_radio)
        
        self.button_group = QButtonGroup(self)
        self.button_group.addButton(self.default_radio, 0)
        self.button_group.addButton(self.custom_radio, 1)
        
        layout.addWidget(self.radio_widget)
        
        # Custom color section
        self.custom_color_container = QWidget()
        self.custom_color_layout = QVBoxLayout(self.custom_color_container)
        self.custom_color_layout.setContentsMargins(20, 0, 0, 0)
        self.custom_color_layout.setSpacing(16)
        
        # Current color selection area
        current_color_layout = QHBoxLayout()
        current_color_layout.setContentsMargins(0, 0, 0, 0)
        current_color_layout.setSpacing(12)
        
        # Current custom color indicator
        self.color_indicator = QWidget()
        self.color_indicator.setFixedSize(30, 30)
        self.color_indicator.setStyleSheet(
            f"background-color: {self.customColor.name()}; border-radius: 6px; border: 1px solid rgba(0, 0, 0, 0.1);"
        )
        
        # Select color button
        if HAS_FLUENT_WIDGETS:
            self.choose_color_button = PushButton(get_text("theme_color_choose") or "Choose color")
        else:
            self.choose_color_button = QPushButton(get_text("theme_color_choose") or "Choose color")
        self.choose_color_button.clicked.connect(self.openColorDialog)
        
        current_color_layout.addWidget(self.color_indicator)
        current_color_layout.addWidget(self.choose_color_button)
        current_color_layout.addStretch(1)
        
        self.custom_color_layout.addLayout(current_color_layout)
        
        # Default color section
        preset_label = QLabel(get_text("theme_color_presets") or "Default color")
        preset_label.setStyleSheet("font-weight: bold;")
        self.custom_color_layout.addWidget(preset_label)
        
        self.presetPanel = ColorPresetPanel()
        self.presetPanel.colorSelected.connect(self.onColorSelected)
        self.custom_color_layout.addWidget(self.presetPanel)
        
        layout.addWidget(self.custom_color_container)
        
        # Set initial state
        if self.useCustom:
            self.custom_radio.setChecked(True)
            self.custom_color_container.setEnabled(True)
        else:
            self.default_radio.setChecked(True)
            self.custom_color_container.setEnabled(False)
        
        # Connect signal
        self.button_group.buttonClicked.connect(self.onRadioButtonClicked)
    
    def onRadioButtonClicked(self, button):
        """Handle radio button click event"""
        if not hasattr(self, 'default_radio'):
            return
            
        # Determine if a custom color is selected
        use_custom = button == self.custom_radio
        
        # Update UI state
        self.custom_color_container.setEnabled(use_custom)
        
        # Update internal status
        self.useCustom = use_custom
        
        # Save settings
        self.config_manager.set("use_custom_theme_color", use_custom)
        
        # Apply corresponding color
        if use_custom:
            self.applyThemeColor(self.customColor)
        else:
            # Restore default colors
            self.applyThemeColor(self.defaultColor)
        
        # Manually trigger configuration synchronization to ensure that the switching status is synchronized to the PyQt-Fluent-Widgets configuration file
        try:
            self.config_manager.sync_theme_to_qfluent()
        except Exception as e:
            print(f"Error syncing theme color configuration: {e}")
    
    def openColorDialog(self):
        """Open the color selection dialog"""
        dialog = QColorDialog(self.customColor, self)
        dialog.setOption(QColorDialog.ShowAlphaChannel, False)
        dialog.setWindowTitle(get_text("theme_color_choose") or "Choose color")
        
        if dialog.exec_():
            color = dialog.selectedColor()
            self.updateCustomColor(color)
    
    def onColorSelected(self, color):
        """Handle color selection events"""
        self.updateCustomColor(color)
    
    def onColorChanged(self, color):
        """Handling color change events (PyQt-Fluent-Widgets)"""
        self.updateCustomColor(color)
        
    def updateCustomColor(self, color):
        """Update custom colors"""
        if not color.isValid():
            return
            
        # Update custom colors
        self.customColor = color
        
        # Save color settings
        self.config_manager.set("theme_color", color.name())
        
        # Make sure the custom color option is selected
        if hasattr(self, 'custom_radio'):
            if not self.useCustom:
                self.useCustom = True
                self.custom_radio.setChecked(True)
                self.custom_color_container.setEnabled(True)
                self.config_manager.set("use_custom_theme_color", True)
        
        # Update color indicator if present
        if hasattr(self, 'color_indicator'):
            self.color_indicator.setStyleSheet(
                f"background-color: {color.name()}; border-radius: 6px; border: 1px solid rgba(0, 0, 0, 0.1);"
            )
        
        # Apply theme colors
        self.applyThemeColor(color)
        
        # Manually trigger configuration synchronization to ensure that the theme color is synchronized to the PyQt-Fluent-Widgets configuration file
        try:
            self.config_manager.sync_theme_to_qfluent()
        except Exception as e:
            print(f"Error syncing theme color configuration: {e}")
    
    def applyThemeColor(self, color):
        """Apply theme colors"""
        # Use a safe way to apply theme colors
        try:
            if HAS_FLUENT_WIDGETS:
                # Directly use functions of PyQt-Fluent-Widgets
                setThemeColor(color)
                
                # We use the ConfigManager.sync_theme_to_qfluent method to synchronize color settings
                # No need to call qconfig API directly
            else:
                # Try to get global function
                import sys
                module = sys.modules.get('qfluentwidgets', None)
                if module and hasattr(module, 'setThemeColor'):
                    module.setThemeColor(color)
            
            # Note: pyqtSignal.emit may report an error during static type checking, but it will run normally during actual operation.
            self.colorChanged.emit(color)
        except Exception as e:
            print(f"Error applying theme color: {e}")
        