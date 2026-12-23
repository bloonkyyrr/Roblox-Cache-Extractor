from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QFileDialog, QWidget
from PyQt5.QtGui import QKeyEvent

from qfluentwidgets import (
    CardWidget, LineEdit, PushButton, BodyLabel, 
    StrongBodyLabel, FluentIcon, IconWidget
)

# Global language object, which will be set externally
lang = None

class GlobalInputPathCard(CardWidget):
    """Global input path settings card"""
    
    # Signals when the input path changes
    inputPathChanged = pyqtSignal(str)
    # Restore default path signal
    restoreDefaultPath = pyqtSignal()
    
    def __init__(self, config_manager, parent=None):
        """
        Initialize the global input path setting card
        
        Parameters:
        -----------
        config_manager: ConfigManager
            Configuration manager object for saving and retrieving configurations
        parent: QWidget
            parent component
        """
        super().__init__(parent)
        
        self.config_manager = config_manager
        self._setupUI()
    
    def _setupUI(self):
        """Set up UI components"""
        # main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(15)
        
        # Title row layout
        title_layout = QHBoxLayout()
        title_layout.setSpacing(10)
        
        # add icon
        title_icon = IconWidget(FluentIcon.FOLDER, self)
        title_icon.setFixedSize(16, 16)
        
        # Title
        title_label = StrongBodyLabel(lang.get("global_input_path_title", "Global input path") if lang else "Global input path")
        
        title_layout.addWidget(title_icon)
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        main_layout.addLayout(title_layout)
        
        # Add descriptive text
        description = BodyLabel(lang.get("global_input_path_description", "Set a globally unified input path that will apply to all extraction operations") if lang else "Set a globally unified input path that will apply to all extraction operations")
        description.setWordWrap(True)
        main_layout.addWidget(description)
        
        # Line for input path edit box and browse button
        path_row = QHBoxLayout()
        path_row.setContentsMargins(0, 5, 0, 0)
        path_row.setSpacing(8)
        
        # Enter path edit box
        self.inputPathEdit = CustomLineEdit()
        self.inputPathEdit.setPlaceholderText(lang.get("press_enter_restore_path", "Press Enter to restore default Roblox cache path") if lang else "Press Enter to restore default Roblox cache path")
        self.inputPathEdit.setClearButtonEnabled(True)
        self.inputPathEdit.setText(self.config_manager.get("global_input_path", ""))
        # The text box is automatically saved after editing is completed.
        self.inputPathEdit.editingFinished.connect(self._saveGlobalInputPath)
        # Connect the Enter key event to the restore default path function
        self.inputPathEdit.enterPressed.connect(self._restoreDefaultPath)
        
        # browse button
        self.browseButton = PushButton(FluentIcon.FOLDER_ADD, lang.get("browse", "Browse") if lang else "Browse")
        self.browseButton.setFixedWidth(80)
        self.browseButton.clicked.connect(self._browseDirectory)
        
        # Add controls to the layout
        path_row.addWidget(self.inputPathEdit, 1)
        path_row.addWidget(self.browseButton)
        
        main_layout.addLayout(path_row)
    
    def _browseDirectory(self):
        """Open the folder selection dialog"""
        current_path = self.inputPathEdit.text()
        directory = QFileDialog.getExistingDirectory(
            self, 
            lang.get("select_directory", "Select directory") if lang else "Select directory",
            current_path
        )
        
        if directory:
            self.inputPathEdit.setText(directory)
            self._saveGlobalInputPath()
    
    def _saveGlobalInputPath(self):
        """Save global input path to configuration"""
        input_path = self.inputPathEdit.text()
        self.config_manager.set("global_input_path", input_path)
        self.config_manager.save_config()
        
        # Signal a path change
        self.inputPathChanged.emit(input_path)
    
    def _restoreDefaultPath(self):
        """Restore default path"""
        # Signal the restore default path
        self.restoreDefaultPath.emit()


class CustomLineEdit(LineEdit):
    """Customize LineEdit and add Enter key signal"""
    
    # Define signal
    enterPressed = pyqtSignal()
    
    def keyPressEvent(self, event: QKeyEvent):
        """Override the key event and capture the Enter key"""
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # Send Enter key signal
            self.enterPressed.emit()
        else:
            # Other keys are processed normally
            super().keyPressEvent(event) 