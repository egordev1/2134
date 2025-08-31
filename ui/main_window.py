from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QLabel, QLineEdit, QColorDialog, QGridLayout,
    QSlider, QComboBox, QMenuBar, QToolBar, QAction, QStatusBar, QDockWidget,
    QMessageBox, QFileDialog  # Добавляем QFileDialog
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeySequence, QIcon

from core.scene import Scene
from core.objects import GameObject
from .gl_widget import GLWidget
from .console import Console
from .hierarchy import HierarchyPanel
from .inspector import InspectorPanel

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("3D Engine - Unity Style")
        self.setGeometry(100, 100, 1600, 900)
        
        self.scene = Scene()
        self.setup_ui()
        self.setup_shortcuts()
        
        self.console.append_info("3D Editor started successfully")
        self.console.append_success("Scene loaded with default objects")

    def setup_ui(self):
        self.create_menu()
        self.create_toolbar()
        self.create_statusbar()
        self.create_dock_widgets()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        self.viewport = GLWidget(self.scene)
        main_layout.addWidget(self.viewport)
        
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_statusbar)
        self.status_timer.start(100)

    def setup_shortcuts(self):
        shortcuts = {
            Qt.Key_Delete: self.delete_object,
            Qt.Key_F: self.focus_on_selected,
            Qt.Key_G: self.toggle_grid,
            Qt.Key_X: self.toggle_axes,
            Qt.Key_Z: self.toggle_gizmos,
            Qt.Key_L: self.toggle_lighting,
        }
        
        for key, callback in shortcuts.items():
            action = QAction(self)
            action.setShortcut(QKeySequence(key))
            action.triggered.connect(callback)
            self.addAction(action)

    def create_dock_widgets(self):
        # Hierarchy dock
        hierarchy_dock = QDockWidget("Hierarchy", self)
        self.hierarchy_panel = HierarchyPanel(self.scene)
        self.hierarchy_panel.object_selected.connect(self.on_object_selected)
        hierarchy_dock.setWidget(self.hierarchy_panel)
        self.addDockWidget(Qt.LeftDockWidgetArea, hierarchy_dock)
        
        # Inspector dock
        inspector_dock = QDockWidget("Inspector", self)
        self.inspector_panel = InspectorPanel(self.scene, self.hierarchy_panel)
        inspector_dock.setWidget(self.inspector_panel)
        self.addDockWidget(Qt.RightDockWidgetArea, inspector_dock)
        
        # Console dock
        console_dock = QDockWidget("Console", self)
        self.console = Console()
        console_dock.setWidget(self.console)
        self.addDockWidget(Qt.BottomDockWidgetArea, console_dock)

    def create_menu(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("&New Scene", self.new_scene, QKeySequence.New)
        file_menu.addAction("&Save Scene", self.save_scene, QKeySequence.Save)
        file_menu.addAction("&Load Scene", self.load_scene, QKeySequence.Open)
        file_menu.addSeparator()
        file_menu.addAction("E&xit", self.close, QKeySequence.Quit)
        
        # Edit menu
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("&Undo", self.undo, QKeySequence.Undo)
        edit_menu.addAction("&Redo", self.redo, QKeySequence.Redo)
        edit_menu.addSeparator()
        edit_menu.addAction("&Duplicate", self.duplicate_object, "Ctrl+D")
        edit_menu.addAction("&Delete", self.delete_object, "Del")
        
        # GameObject menu
        gameobject_menu = menubar.addMenu("&GameObject")
        gameobject_menu.addAction("Create &Empty", self.create_empty, "Ctrl+Shift+N")
        primitive_menu = gameobject_menu.addMenu("&3D Object")
        primitive_menu.addAction("&Cube", lambda: self.add_object_with_type(0), "Ctrl+1")
        primitive_menu.addAction("&Sphere", lambda: self.add_object_with_type(1), "Ctrl+2")
        primitive_menu.addAction("&Cylinder", lambda: self.add_object_with_type(2), "Ctrl+3")
        
        # View menu
        view_menu = menubar.addMenu("&View")
        view_menu.addAction("Reset &Camera", self.reset_camera, "Ctrl+Shift+F")
        view_menu.addSeparator()
        view_menu.addAction("Toggle &Grid", self.toggle_grid, "G")
        view_menu.addAction("Toggle A&xes", self.toggle_axes, "X")
        view_menu.addAction("Toggle &Gizmos", self.toggle_gizmos, "Z")
        view_menu.addSeparator()
        
        shading_menu = view_menu.addMenu("&Shading Mode")
        shading_menu.addAction("&Lit", lambda: self.set_shading_mode(0), "1")
        shading_menu.addAction("&Unlit", lambda: self.set_shading_mode(1), "2")
        shading_menu.addAction("&Wireframe", lambda: self.set_shading_mode(2), "3")
        
        lighting_menu = view_menu.addMenu("&Lighting")
        lighting_menu.addAction("Toggle &Lighting", self.toggle_lighting, "L")
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        help_menu.addAction("&About", self.show_about)

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        
        actions = [
            ("New", "document-new", self.new_scene),
            ("Save", "document-save", self.save_scene),
            ("Load", "document-open", self.load_scene),
            None,  # Separator
            ("Undo", "edit-undo", self.undo),
            ("Redo", "edit-redo", self.redo),
            None,
            ("Cube", "", lambda: self.add_object_with_type(0)),
            ("Sphere", "", lambda: self.add_object_with_type(1)),
            ("Cylinder", "", lambda: self.add_object_with_type(2)),
            None,
            ("Focus", "view-refresh", self.focus_on_selected),
            ("Delete", "edit-delete", self.delete_object)
        ]
        
        for action in actions:
            if action is None:
                toolbar.addSeparator()
            else:
                name, icon, callback = action
                btn = QAction(name, self)
                if icon:
                    btn.setIcon(QIcon.fromTheme(icon))
                btn.triggered.connect(callback)
                toolbar.addAction(btn)

    def create_statusbar(self):
        self.statusbar = self.statusBar()
        self.statusbar.showMessage("Ready")
        
        self.fps_label = QLabel("FPS: 60")
        self.object_label = QLabel("Objects: 0")
        self.camera_label = QLabel("Camera: (0, 2, 8)")
        
        self.statusbar.addPermanentWidget(self.fps_label)
        self.statusbar.addPermanentWidget(self.object_label)
        self.statusbar.addPermanentWidget(self.camera_label)

    def update_statusbar(self):
        self.fps_label.setText(f"FPS: {self.viewport.fps}")
        self.object_label.setText(f"Objects: {len(self.scene.objects)}")
        
        cam_pos = self.viewport.camera_position
        self.camera_label.setText(f"Camera: ({cam_pos[0]:.1f}, {cam_pos[1]:.1f}, {cam_pos[2]:.1f})")

    def on_object_selected(self, obj):
        self.scene.selected_object = obj
        self.inspector_panel.set_object(obj)
        
        if obj:
            self.statusbar.showMessage(f"Selected: {obj.name}")
            self.console.append_info(f"Selected object: {obj.name}")
        else:
            self.statusbar.showMessage("No object selected")

    def new_scene(self):
        reply = QMessageBox.question(self, "New Scene", 
                                   "Create new scene? Current changes will be lost.",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.scene = Scene()
            self.hierarchy_panel.refresh()
            self.inspector_panel.set_object(None)
            self.viewport.update()
            self.console.append_info("Created new scene")

    def save_scene(self):
        self.console.append_warning("Save functionality not implemented")

    def load_scene(self):
        self.console.append_warning("Load functionality not implemented")

    def undo(self):
        self.console.append_warning("Undo functionality not implemented")

    def redo(self):
        self.console.append_warning("Redo functionality not implemented")

    def create_empty(self):
        from core.objects import GameObject
        new_obj = GameObject("EmptyObject")
        self.scene.add_object(new_obj)
        self.hierarchy_panel.refresh()
        self.console.append_info("Created empty GameObject")

    def duplicate_object(self):
        if self.scene.selected_object:
            import copy
            new_obj = copy.deepcopy(self.scene.selected_object)
            new_obj.name = f"{self.scene.selected_object.name}_Copy"
            new_obj.position[0] += 1.0
            self.scene.add_object(new_obj)
            self.hierarchy_panel.refresh()
            self.console.append_info(f"Duplicated {self.scene.selected_object.name}")

    def add_object_with_type(self, primitive_type):
        from core.objects import GameObject
        types = ["Cube", "Sphere", "Cylinder"]
        new_obj = GameObject(
            f"{types[primitive_type]}{len(self.scene.objects) + 1}",
            primitive_type=primitive_type
        )
        self.scene.add_object(new_obj)
        self.hierarchy_panel.refresh()
        self.console.append_success(f"Added {types[primitive_type].lower()}: {new_obj.name}")

    def delete_object(self):
        if self.scene.selected_object:
            obj_name = self.scene.selected_object.name
            self.scene.remove_object(self.scene.selected_object)
            self.hierarchy_panel.refresh()
            self.inspector_panel.set_object(None)
            self.viewport.update()
            self.console.append_warning(f"Deleted object: {obj_name}")

    def focus_on_selected(self):
        if self.scene.selected_object:
            self.viewport.focus_on_object(self.scene.selected_object)
            self.console.append_info(f"Focused on {self.scene.selected_object.name}")

    def set_shading_mode(self, mode):
        self.viewport.set_shading_mode(mode)
        modes = ["Lit", "Unlit", "Wireframe"]
        self.console.append_info(f"Shading mode: {modes[mode]}")

    def toggle_grid(self):
        self.viewport.show_grid = not self.viewport.show_grid
        self.viewport.update()
        self.console.append_info(f"Grid {'enabled' if self.viewport.show_grid else 'disabled'}")

    def toggle_axes(self):
        self.viewport.show_axes = not self.viewport.show_axes
        self.viewport.update()
        self.console.append_info(f"Axes {'enabled' if self.viewport.show_axes else 'disabled'}")

    def toggle_gizmos(self):
        self.viewport.show_gizmos = not self.viewport.show_gizmos
        self.viewport.update()
        self.console.append_info(f"Gizmos {'enabled' if self.viewport.show_gizmos else 'disabled'}")

    def toggle_lighting(self):
        self.viewport.lighting_enabled = not self.viewport.lighting_enabled
        self.viewport.update()
        state = "enabled" if self.viewport.lighting_enabled else "disabled"
        self.console.append_info(f"Lighting {state}")

    def reset_camera(self):
        self.viewport.reset_camera()
        self.console.append_info("Camera reset")

    def show_about(self):
        QMessageBox.about(self, "About 3D Editor",
                         "Unity-style 3D Editor\n\n"
                         "Features:\n"
                         "- 3D object manipulation\n"
                         "- Real-time rendering\n"
                         "- Material system\n"
                         "- Camera controls\n\n"
                         "Created with PyQt5 and PyOpenGL")