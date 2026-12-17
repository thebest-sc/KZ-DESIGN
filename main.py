
import sys
import math
import json

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QFrame, QSplitter,
    QFileDialog, QMessageBox, QDoubleSpinBox, QFormLayout,
    QComboBox, QGroupBox, QInputDialog, QTreeWidget,
    QTreeWidgetItem, QDialog, QDialogButtonBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from OpenGL.GL import *
from OpenGL.GLU import gluProject, gluUnProject


# ============================================================
# KZ DESIGN - CAD WORKSPACE
# ============================================================

class Viewport(QOpenGLWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.objects = []
        self.selected = -1

        self.camera_x = 25
        self.camera_y = -35
        self.camera_distance = 10
        self.last_mouse = None

        self.on_select = None
        self.on_sketch_created = None

        self.dragging_object = False
        self.drag_depth = None
        self.drag_start_world = None
        self.drag_object_start = None

        self.panning = False
        self.pan_start = None
        self.camera_target = [0.0, 0.0, 0.0]

        self.modelview_matrix = None
        self.projection_matrix = None
        self.viewport_data = None

        self.sketch_plane = "XY"
        self.sketch_tool = None
        self.sketch_items = []
        self.current_points = []
        self.preview_point = None
        self.sketch_size = 8

        self.setMinimumSize(450, 350)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def initializeGL(self):
        glClearColor(0.91, 0.925, 0.94, 1)
        glEnable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)

    def resizeGL(self, w, h):
        glViewport(0, 0, w, max(1, h))

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        w = max(1, self.width())
        h = max(1, self.height())

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        near = 0.1
        top = near * math.tan(math.radians(45 / 2))
        right = top * (w / h)

        glFrustum(-right, right, -top, top, near, 1000)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glTranslatef(0, 0, -self.camera_distance)

        glRotatef(self.camera_x, 1, 0, 0)
        glRotatef(self.camera_y, 0, 1, 0)

        glTranslatef(
            -self.camera_target[0],
            -self.camera_target[1],
            -self.camera_target[2]
        )

        self.modelview_matrix = glGetDoublev(GL_MODELVIEW_MATRIX)
        self.projection_matrix = glGetDoublev(GL_PROJECTION_MATRIX)
        self.viewport_data = glGetIntegerv(GL_VIEWPORT)

        self.draw_grid()
        self.draw_axes()

        for i, obj in enumerate(self.objects):
            self.draw_object(obj, i == self.selected)

        if self.sketch_items or self.current_points:
            self.draw_sketches()

    # --------------------------------------------------------
    # GRID AND AXES
    # --------------------------------------------------------

    def draw_grid(self):
        glLineWidth(1)
        glBegin(GL_LINES)

        for i in range(-30, 31):
            if i == 0:
                glColor3f(0.65, 0.67, 0.70)
            else:
                glColor3f(0.80, 0.82, 0.84)

            glVertex3f(i, 0, -30)
            glVertex3f(i, 0, 30)

            glVertex3f(-30, 0, i)
            glVertex3f(30, 0, i)

        glEnd()

    def draw_axes(self):
        glLineWidth(2)
        glBegin(GL_LINES)

        glColor3f(0.85, 0.20, 0.20)
        glVertex3f(-5, 0, 0)
        glVertex3f(5, 0, 0)

        glColor3f(0.15, 0.65, 0.25)
        glVertex3f(0, -5, 0)
        glVertex3f(0, 5, 0)

        glColor3f(0.15, 0.35, 0.85)
        glVertex3f(0, 0, -5)
        glVertex3f(0, 0, 5)

        glEnd()

    # --------------------------------------------------------
    # OBJECT DISPLAY
    # --------------------------------------------------------

    def draw_object(self, obj, selected):
        glPushMatrix()

        glTranslatef(*obj.get("position", [0, 0, 0]))

        rot = obj.get("rotation", [0, 0, 0])

        glRotatef(rot[0], 1, 0, 0)
        glRotatef(rot[1], 0, 1, 0)
        glRotatef(rot[2], 0, 0, 1)

        glScalef(*obj.get("scale", [1, 1, 1]))

        if selected:
            glColor3f(1.0, 0.55, 0.08)
        else:
            glColor3f(*obj.get("color", [0.28, 0.48, 0.72]))

        if obj.get("mesh"):
            self.draw_custom_mesh(obj["mesh"])
        else:
            self.draw_mesh(obj.get("type", "Cube"))

        glPopMatrix()

    def draw_mesh(self, shape):
        if shape == "Cube":
            self.draw_cube()
        elif shape == "Sphere":
            self.draw_sphere()
        elif shape == "Cylinder":
            self.draw_cylinder()
        elif shape == "Plane":
            self.draw_plane()

    def draw_cube(self):
        vertices = [
            (-1, -1, -1), (1, -1, -1),
            (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1),
            (1, 1, 1), (-1, 1, 1)
        ]

        faces = [
            (0, 1, 2, 3), (4, 7, 6, 5),
            (0, 4, 5, 1), (2, 6, 7, 3),
            (0, 3, 7, 4), (1, 5, 6, 2)
        ]

        glBegin(GL_TRIANGLES)

        for face in faces:
            a, b, c, d = face

            for index in (a, b, c, a, c, d):
                glVertex3fv(vertices[index])

        glEnd()

    def draw_sphere(self):
        slices = 24
        stacks = 16

        glBegin(GL_TRIANGLES)

        for i in range(stacks):
            lat1 = -math.pi / 2 + math.pi * i / stacks
            lat2 = -math.pi / 2 + math.pi * (i + 1) / stacks

            for j in range(slices):
                lon1 = 2 * math.pi * j / slices
                lon2 = 2 * math.pi * (j + 1) / slices

                def point(lat, lon):
                    return (
                        math.cos(lat) * math.cos(lon),
                        math.sin(lat),
                        math.cos(lat) * math.sin(lon)
                    )

                a = point(lat1, lon1)
                b = point(lat1, lon2)
                c = point(lat2, lon2)
                d = point(lat2, lon1)

                for p in (a, b, c, a, c, d):
                    glVertex3fv(p)

        glEnd()

    def draw_cylinder(self):
        segments = 32

        glBegin(GL_TRIANGLES)

        for i in range(segments):
            a = 2 * math.pi * i / segments
            b = 2 * math.pi * (i + 1) / segments

            p1 = (math.cos(a), -1, math.sin(a))
            p2 = (math.cos(b), -1, math.sin(b))
            p3 = (math.cos(b), 1, math.sin(b))
            p4 = (math.cos(a), 1, math.sin(a))

            for p in (
                p1, p2, p3, p1, p3, p4,
                (0, -1, 0), p2, p1,
                (0, 1, 0), p4, p3
            ):
                glVertex3fv(p)

        glEnd()

    def draw_plane(self):
        glBegin(GL_TRIANGLES)

        for p in [
            (-1, 0, -1), (1, 0, -1), (1, 0, 1),
            (-1, 0, -1), (1, 0, 1), (-1, 0, 1)
        ]:
            glVertex3fv(p)

        glEnd()

    def draw_custom_mesh(self, mesh):
        glBegin(GL_TRIANGLES)

        for face in mesh["faces"]:
            for index in face:
                glVertex3fv(mesh["vertices"][index])

        glEnd()

    # --------------------------------------------------------
    # OBJECT PICKING
    # --------------------------------------------------------

    def get_object_screen_position(self, obj):
        if (
            self.modelview_matrix is None
            or self.projection_matrix is None
            or self.viewport_data is None
        ):
            return None

        x, y, z = obj.get("position", [0, 0, 0])

        try:
            sx, sy, sz = gluProject(
                x, y, z,
                self.modelview_matrix,
                self.projection_matrix,
                self.viewport_data
            )

            return sx, self.height() - sy, sz

        except Exception:
            return None

    def find_object_at(self, pos):
        nearest = -1
        nearest_distance = 35.0

        for index, obj in enumerate(self.objects):
            screen = self.get_object_screen_position(obj)

            if screen is None:
                continue

            sx, sy, depth = screen

            if depth < 0 or depth > 1:
                continue

            distance = math.hypot(
                pos.x() - sx,
                pos.y() - sy
            )

            if distance < nearest_distance:
                nearest_distance = distance
                nearest = index

        return nearest

    def screen_to_world(self, x, y, depth):
        return gluUnProject(
            x,
            self.height() - y,
            depth,
            self.modelview_matrix,
            self.projection_matrix,
            self.viewport_data
        )

    # --------------------------------------------------------
    # SKETCH
    # --------------------------------------------------------

    def screen_to_sketch(self, pos):
        scale = self.sketch_size / max(
            1, min(self.width(), self.height())
        )

        u = (pos.x() - self.width() / 2) * scale
        v = (self.height() / 2 - pos.y()) * scale

        return u, v

    def set_sketch(self, plane, tool):
        self.sketch_plane = plane
        self.sketch_tool = tool
        self.current_points = []
        self.preview_point = None

        self.camera_target = [0.0, 0.0, 0.0]
        self.camera_distance = 10

        self.update()

    def cancel_sketch(self):
        self.sketch_tool = None
        self.current_points = []
        self.preview_point = None
        self.update()

    def finish_sketch(self):
        if self.current_points:
            tool = self.sketch_tool
            points = self.current_points[:]

            item = None

            if tool == "Line" and len(points) >= 2:
                item = {
                    "kind": "Line",
                    "plane": self.sketch_plane,
                    "points": points
                }

            elif tool == "Spline" and len(points) >= 3:
                item = {
                    "kind": "Spline",
                    "plane": self.sketch_plane,
                    "points": points
                }

            elif tool == "Rectangle" and len(points) >= 2:
                item = {
                    "kind": "Rectangle",
                    "plane": self.sketch_plane,
                    "points": points[:2]
                }

            elif tool == "Circle" and len(points) >= 2:
                item = {
                    "kind": "Circle",
                    "plane": self.sketch_plane,
                    "points": points[:2]
                }

            if item:
                self.sketch_items.append(item)

                if self.on_sketch_created:
                    self.on_sketch_created(
                        len(self.sketch_items) - 1
                    )

        self.current_points = []
        self.sketch_tool = None
        self.preview_point = None
        self.update()

    # --------------------------------------------------------
    # MOUSE CONTROLS
    # --------------------------------------------------------

    def mousePressEvent(self, event):

        if self.sketch_tool and event.button() == Qt.MouseButton.LeftButton:
            point = self.screen_to_sketch(event.position())
            self.current_points.append(point)

            if (
                self.sketch_tool != "Spline"
                and len(self.current_points) == 2
            ):
                self.finish_sketch()

            self.update()
            return

        if event.button() == Qt.MouseButton.MiddleButton:
            self.panning = True
            self.pan_start = event.position().toPoint()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self.makeCurrent()

            index = self.find_object_at(event.position())

            if index >= 0:
                self.selected = index

                if self.on_select:
                    self.on_select(index)

                obj = self.objects[index]
                screen = self.get_object_screen_position(obj)

                if screen is not None:
                    self.drag_depth = screen[2]

                    self.drag_start_world = self.screen_to_world(
                        event.position().x(),
                        event.position().y(),
                        self.drag_depth
                    )

                    self.drag_object_start = obj.get(
                        "position", [0.0, 0.0, 0.0]
                    )[:]

                    self.dragging_object = True

            else:
                self.selected = -1

                if self.on_select:
                    self.on_select(-1)

            self.doneCurrent()
            self.update()

        elif event.button() == Qt.MouseButton.RightButton:
            self.last_mouse = event.position().toPoint()

    def mouseMoveEvent(self, event):

        if self.sketch_tool:
            self.preview_point = self.screen_to_sketch(
                event.position()
            )
            self.update()
            return

        if self.panning and self.pan_start is not None:
            current = event.position().toPoint()

            dx = current.x() - self.pan_start.x()
            dy = current.y() - self.pan_start.y()

            scale = self.camera_distance * 0.002

            self.camera_target[0] -= dx * scale
            self.camera_target[1] += dy * scale

            self.pan_start = current
            self.update()
            return

        if self.dragging_object and self.selected >= 0:
            self.makeCurrent()

            current_world = self.screen_to_world(
                event.position().x(),
                event.position().y(),
                self.drag_depth
            )

            dx = current_world[0] - self.drag_start_world[0]
            dy = current_world[1] - self.drag_start_world[1]
            dz = current_world[2] - self.drag_start_world[2]

            obj = self.objects[self.selected]

            obj["position"] = [
                self.drag_object_start[0] + dx,
                self.drag_object_start[1] + dy,
                self.drag_object_start[2] + dz
            ]

            self.doneCurrent()

            if self.on_select:
                self.on_select(self.selected)

            self.update()
            return

        if self.last_mouse is not None:
            current = event.position().toPoint()

            dx = current.x() - self.last_mouse.x()
            dy = current.y() - self.last_mouse.y()

            if event.buttons() & Qt.MouseButton.RightButton:
                self.camera_y += dx * 0.6
                self.camera_x += dy * 0.6

                self.camera_x = max(
                    -89, min(89, self.camera_x)
                )

                self.update()

            self.last_mouse = current

    def mouseReleaseEvent(self, event):
        self.dragging_object = False
        self.drag_depth = None
        self.drag_start_world = None
        self.drag_object_start = None

        if event.button() == Qt.MouseButton.MiddleButton:
            self.panning = False
            self.pan_start = None

        if event.button() == Qt.MouseButton.RightButton:
            self.last_mouse = None

    def wheelEvent(self, event):
        self.camera_distance -= event.angleDelta().y() * 0.01

        self.camera_distance = max(
            2, min(100, self.camera_distance)
        )

        self.update()

    # --------------------------------------------------------
    # SKETCH DISPLAY
    # --------------------------------------------------------

    def draw_sketches(self):
        for item in self.sketch_items:
            self.draw_sketch_item(item, False)

        if self.current_points:
            item = {
                "kind": self.sketch_tool,
                "plane": self.sketch_plane,
                "points": self.current_points[:]
            }

            if self.preview_point:
                item["points"].append(self.preview_point)

            self.draw_sketch_item(item, True)

    def draw_sketch_item(self, item, preview):
        points = item["points"]

        if not points:
            return

        glPushMatrix()

        if item["plane"] == "XZ":
            glRotatef(90, 1, 0, 0)
        elif item["plane"] == "YZ":
            glRotatef(90, 0, 1, 0)

        glDisable(GL_DEPTH_TEST)
        glLineWidth(2)

        if preview:
            glColor3f(0.95, 0.48, 0.05)
        else:
            glColor3f(0.05, 0.48, 0.78)

        if item["kind"] == "Line" and len(points) >= 2:
            glBegin(GL_LINES)
            glVertex3f(points[0][0], points[0][1], 0.02)
            glVertex3f(points[1][0], points[1][1], 0.02)
            glEnd()

        elif item["kind"] == "Spline" and len(points) >= 2:
            glBegin(GL_LINE_STRIP)

            for x, y in points:
                glVertex3f(x, y, 0.02)

            glEnd()

        elif item["kind"] == "Rectangle" and len(points) >= 2:
            x1, y1 = points[0]
            x2, y2 = points[1]

            glBegin(GL_LINE_LOOP)

            for x, y in [
                (x1, y1), (x2, y1),
                (x2, y2), (x1, y2)
            ]:
                glVertex3f(x, y, 0.02)

            glEnd()

        elif item["kind"] == "Circle" and len(points) >= 2:
            x1, y1 = points[0]
            x2, y2 = points[1]

            radius = math.hypot(x2 - x1, y2 - y1)

            glBegin(GL_LINE_LOOP)

            for i in range(64):
                angle = 2 * math.pi * i / 64

                glVertex3f(
                    x1 + math.cos(angle) * radius,
                    y1 + math.sin(angle) * radius,
                    0.02
                )

            glEnd()

        glEnable(GL_DEPTH_TEST)
        glPopMatrix()


# ============================================================
# EXTRUDE DIALOG
# ============================================================

class ExtrudeDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Extrude")
        self.setMinimumWidth(300)

        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.distance = QDoubleSpinBox()
        self.distance.setRange(-1000, 1000)
        self.distance.setDecimals(3)
        self.distance.setSingleStep(0.5)
        self.distance.setValue(2.0)

        self.direction = QComboBox()
        self.direction.addItems([
            "One Side",
            "Symmetric"
        ])

        form.addRow("Distance", self.distance)
        form.addRow("Direction", self.direction)

        layout.addLayout(form)

        info = QLabel(
            "Positive values extrude in the normal direction.\n"
            "Negative values extrude in the opposite direction."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color:#626a72;")
        layout.addWidget(info)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)


# ============================================================
# MAIN WINDOW
# ============================================================

class KZDesign(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("KZ Design")
        self.resize(1550, 950)

        self.object_counts = {}
        self.transform_widgets = {}

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #f3f4f6;
                color: #252a30;
                font-family: "Segoe UI";
                font-size: 12px;
            }

            QFrame#topbar {
                background: #ffffff;
                border-bottom: 1px solid #d5d9de;
            }

            QFrame#ribbon {
                background: #ffffff;
                border-bottom: 1px solid #cbd0d6;
            }

            QFrame#panel {
                background: #ffffff;
                border: 1px solid #d3d7dc;
            }

            QLabel#brand {
                color: #2469a6;
                font-size: 21px;
                font-weight: 800;
            }

            QLabel#section {
                font-weight: 700;
                color: #40464d;
                padding: 5px;
            }

            QPushButton, QComboBox {
                background: #f7f8fa;
                border: 1px solid #cbd0d6;
                border-radius: 4px;
                padding: 6px 10px;
            }

            QPushButton:hover {
                background: #e7f1fb;
                border-color: #6a9dca;
            }

            QPushButton:pressed {
                background: #d6e8f8;
            }

            QPushButton#primary {
                background: #2878b9;
                color: white;
                border-color: #21699f;
                font-weight: 600;
            }

            QPushButton#primary:hover {
                background: #368bcf;
            }

            QPushButton#tab {
                border: none;
                border-radius: 0;
                padding: 10px 17px;
                font-weight: 600;
                background: transparent;
            }

            QPushButton#tab:checked {
                color: #176da9;
                border-bottom: 3px solid #2784c7;
                background: #f2f8fd;
            }

            QTreeWidget, QListWidget {
                background: white;
                border: 1px solid #d5d9de;
                border-radius: 3px;
                outline: none;
            }

            QTreeWidget::item, QListWidget::item {
                padding: 5px;
            }

            QTreeWidget::item:selected, QListWidget::item:selected {
                background: #dcecf9;
                color: #174f7a;
            }

            QDoubleSpinBox, QComboBox {
                background: white;
                border: 1px solid #cbd0d6;
                padding: 4px;
            }

            QGroupBox {
                border: 1px solid #d5d9de;
                border-radius: 4px;
                margin-top: 10px;
                padding: 8px;
                font-weight: 600;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }

            QStatusBar {
                background: #ffffff;
                color: #50565d;
                border-top: 1px solid #d5d9de;
            }
        """)

        self.build_ui()

        self.viewport.on_select = self.select_object
        self.viewport.on_sketch_created = self.add_sketch_to_browser

        self.add_object("Cube")

    # --------------------------------------------------------
    # UI
    # --------------------------------------------------------

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")

        top = QHBoxLayout(topbar)
        top.setContentsMargins(14, 7, 14, 7)

        brand = QLabel("KZ DESIGN")
        brand.setObjectName("brand")

        top.addWidget(brand)
        top.addSpacing(20)
        top.addWidget(QLabel("Design Workspace"))
        top.addStretch()
        top.addWidget(QLabel("Untitled"))

        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_project)
        top.addWidget(save_button)

        root.addWidget(topbar)

        tabbar = QFrame()
        tabbar.setObjectName("ribbon")

        tabs = QHBoxLayout(tabbar)
        tabs.setContentsMargins(8, 0, 8, 0)
        tabs.setSpacing(2)

        self.tabs = {}

        for name in ["SOLID", "SURFACE", "MESH", "SKETCH", "TOOLS"]:
            button = QPushButton(name)
            button.setObjectName("tab")
            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False, n=name: self.show_tab(n)
            )

            tabs.addWidget(button)
            self.tabs[name] = button

        tabs.addStretch()
        root.addWidget(tabbar)

        self.ribbon = QFrame()
        self.ribbon.setObjectName("ribbon")

        self.ribbon_layout = QHBoxLayout(self.ribbon)
        self.ribbon_layout.setContentsMargins(12, 7, 12, 7)
        self.ribbon_layout.setSpacing(7)

        root.addWidget(self.ribbon)

        self.show_tab("SOLID")

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)

        # LEFT BROWSER

        left = QFrame()
        left.setObjectName("panel")
        left.setMinimumWidth(190)
        left.setMaximumWidth(290)

        ll = QVBoxLayout(left)
        ll.setContentsMargins(9, 9, 9, 9)

        browser_title = QLabel("BROWSER")
        browser_title.setObjectName("section")
        ll.addWidget(browser_title)

        self.browser = QTreeWidget()
        self.browser.setHeaderHidden(True)
        self.browser.setIndentation(16)
        self.browser.itemClicked.connect(self.browser_clicked)

        self.origin_item = QTreeWidgetItem(["Origin"])
        self.bodies_item = QTreeWidgetItem(["Bodies"])
        self.sketches_item = QTreeWidgetItem(["Sketches"])

        self.browser.addTopLevelItem(self.origin_item)
        self.browser.addTopLevelItem(self.bodies_item)
        self.browser.addTopLevelItem(self.sketches_item)

        self.origin_item.addChildren([
            QTreeWidgetItem(["XY Plane"]),
            QTreeWidgetItem(["XZ Plane"]),
            QTreeWidgetItem(["YZ Plane"])
        ])

        self.browser.expandAll()
        ll.addWidget(self.browser, 1)

        browser_buttons = QHBoxLayout()

        add_cube = QPushButton("+ Cube")
        add_cube.clicked.connect(lambda: self.add_object("Cube"))

        delete = QPushButton("Delete")
        delete.clicked.connect(self.delete_selected)

        browser_buttons.addWidget(add_cube)
        browser_buttons.addWidget(delete)

        ll.addLayout(browser_buttons)
        splitter.addWidget(left)

        # CENTER VIEWPORT

        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        viewbar = QFrame()
        viewbar.setStyleSheet(
            "background:#ffffff; border-bottom:1px solid #d5d9de;"
        )

        vb = QHBoxLayout(viewbar)
        vb.setContentsMargins(8, 5, 8, 5)

        vb.addWidget(QLabel("DESIGN"))
        vb.addStretch()

        for label, view in [
            ("Home", "Home"),
            ("Top", "Top"),
            ("Front", "Front"),
            ("Right", "Right")
        ]:
            button = QPushButton(label)
            button.clicked.connect(
                lambda checked=False, v=view: self.set_view(v)
            )
            vb.addWidget(button)

        center_layout.addWidget(viewbar)

        self.viewport = Viewport()
        center_layout.addWidget(self.viewport, 1)

        splitter.addWidget(center)

        # RIGHT PROPERTIES

        right = QFrame()
        right.setObjectName("panel")
        right.setMinimumWidth(225)
        right.setMaximumWidth(320)

        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 10, 10, 10)

        properties_title = QLabel("PROPERTIES")
        properties_title.setObjectName("section")
        rl.addWidget(properties_title)

        self.selected_label = QLabel("No selection")
        rl.addWidget(self.selected_label)

        self.transform_group = QGroupBox("Transform")
        form = QFormLayout(self.transform_group)

        groups = [
            ("Position", ("X", "Y", "Z")),
            ("Rotation", ("X", "Y", "Z")),
            ("Scale", ("X", "Y", "Z"))
        ]

        for group_name, axes in groups:
            for axis in axes:
                spin = QDoubleSpinBox()
                spin.setRange(-10000, 10000)
                spin.setDecimals(3)
                spin.setSingleStep(0.1)

                self.transform_widgets[(group_name, axis)] = spin
                spin.valueChanged.connect(self.apply_transform)

                form.addRow(f"{group_name} {axis}", spin)

        rl.addWidget(self.transform_group)
        rl.addStretch()

        splitter.addWidget(right)
        splitter.setSizes([230, 1050, 270])

        root.addWidget(splitter, 1)

        # TIMELINE

        timeline_frame = QFrame()
        timeline_frame.setStyleSheet(
            "background:#ffffff; border-top:1px solid #cbd0d6;"
        )

        tl = QVBoxLayout(timeline_frame)
        tl.setContentsMargins(10, 5, 10, 7)

        timeline_title = QLabel("TIMELINE")
        timeline_title.setObjectName("section")
        tl.addWidget(timeline_title)

        self.timeline = QListWidget()
        self.timeline.setMaximumHeight(75)
        tl.addWidget(self.timeline)

        root.addWidget(timeline_frame)

        self.statusBar().showMessage(
            "Ready | Right mouse: rotate | Middle mouse: pan | Wheel: zoom"
        )

    # --------------------------------------------------------
    # RIBBON
    # --------------------------------------------------------

    def clear_ribbon(self):
        while self.ribbon_layout.count():
            item = self.ribbon_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def ribbon_button(self, text, callback, primary=False):
        button = QPushButton(text)

        if primary:
            button.setObjectName("primary")

        button.setMinimumWidth(78)
        button.setMinimumHeight(48)
        button.clicked.connect(callback)

        self.ribbon_layout.addWidget(button)
        return button

    def ribbon_label(self, text):
        label = QLabel(text)
        label.setStyleSheet(
            "color:#626a72; font-size:10px; font-weight:600;"
        )
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ribbon_layout.addWidget(label)

    def show_tab(self, name):
        for tab_name, button in self.tabs.items():
            button.setChecked(tab_name == name)

        self.clear_ribbon()

        if name == "SOLID":
            self.ribbon_button("Box", lambda: self.add_object("Cube"))
            self.ribbon_button("Sphere", lambda: self.add_object("Sphere"))
            self.ribbon_button("Cylinder", lambda: self.add_object("Cylinder"))
            self.ribbon_button("Plane", lambda: self.add_object("Plane"))

            self.ribbon_label("CREATE")

            self.ribbon_button("Extrude", self.extrude_sketch, True)
            self.ribbon_button("Delete", self.delete_selected)

            self.ribbon_label("MODIFY")

        elif name == "SKETCH":
            self.ribbon_button(
                "Create Sketch",
                self.choose_sketch_plane,
                True
            )

            self.ribbon_button(
                "Line",
                lambda: self.start_sketch(self.current_plane(), "Line")
            )

            self.ribbon_button(
                "Spline",
                lambda: self.start_sketch(self.current_plane(), "Spline")
            )

            self.ribbon_button(
                "Rectangle",
                lambda: self.start_sketch(self.current_plane(), "Rectangle")
            )

            self.ribbon_button(
                "Circle",
                lambda: self.start_sketch(self.current_plane(), "Circle")
            )

            self.ribbon_button(
                "Finish Sketch",
                self.finish_sketch,
                True
            )

            self.ribbon_button(
                "Cancel",
                self.cancel_sketch
            )

        elif name == "SURFACE":
            self.ribbon_button("Create Sketch", self.choose_sketch_plane)

            self.ribbon_button(
                "Line",
                lambda: self.start_sketch(self.current_plane(), "Line")
            )

            self.ribbon_button(
                "Spline",
                lambda: self.start_sketch(self.current_plane(), "Spline")
            )

        elif name == "MESH":
            self.ribbon_button("Box", lambda: self.add_object("Cube"))
            self.ribbon_button("Sphere", lambda: self.add_object("Sphere"))
            self.ribbon_button("Cylinder", lambda: self.add_object("Cylinder"))

        elif name == "TOOLS":
            self.ribbon_button("Home View", self.reset_camera)
            self.ribbon_button("New Project", self.new_project)
            self.ribbon_button("Open", self.load_project)
            self.ribbon_button("Save", self.save_project)

        self.ribbon_layout.addStretch()

    def current_plane(self):
        return getattr(self, "active_plane", "XY")

    def choose_sketch_plane(self):
        plane, ok = QInputDialog.getItem(
            self,
            "Create Sketch",
            "Select a plane:",
            ["XY", "XZ", "YZ"],
            0,
            False
        )

        if ok:
            self.active_plane = plane
            self.start_sketch(plane, "Line")

    # --------------------------------------------------------
    # OBJECTS
    # --------------------------------------------------------

    def add_object(self, shape, mesh=None):
        self.object_counts[shape] = (
            self.object_counts.get(shape, 0) + 1
        )

        name = f"{shape} {self.object_counts[shape]}"

        obj = {
            "name": name,
            "type": shape,
            "position": [0.0, 0.0, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "color": [0.28, 0.48, 0.72]
        }

        if mesh:
            obj["mesh"] = mesh

        self.viewport.objects.append(obj)

        item = QTreeWidgetItem([name])
        self.bodies_item.addChild(item)

        self.browser.expandItem(self.bodies_item)
        self.browser.setCurrentItem(item)

        self.select_object(len(self.viewport.objects) - 1)

        self.add_timeline_item(f"Create {name}")
        self.viewport.update()

    def add_sketch_to_browser(self, index):
        sketch = self.viewport.sketch_items[index]

        name = (
            f"{sketch['kind']} {index + 1} "
            f"({sketch['plane']})"
        )

        item = QTreeWidgetItem([name])
        item.setData(0, Qt.ItemDataRole.UserRole, index)

        self.sketches_item.addChild(item)
        self.browser.expandItem(self.sketches_item)

        self.add_timeline_item(f"Create {name}")

        self.statusBar().showMessage(
            f"{name} created"
        )

    def browser_clicked(self, item, column):
        for index, obj in enumerate(self.viewport.objects):
            if item.text(0) == obj["name"]:
                self.select_object(index)
                return

        sketch_index = item.data(
            0, Qt.ItemDataRole.UserRole
        )

        if sketch_index is not None:
            self.viewport.selected = -1
            self.selected_label.setText(
                f"Sketch {sketch_index + 1}"
            )
            self.update_transform_fields(None)
            self.viewport.update()

    def select_object(self, index):
        if index < 0 or index >= len(self.viewport.objects):
            self.viewport.selected = -1
            self.selected_label.setText("No selection")
            self.update_transform_fields(None)
            self.viewport.update()
            return

        self.viewport.selected = index
        obj = self.viewport.objects[index]

        self.selected_label.setText(
            obj["name"] + "  |  " + obj["type"]
        )

        self.update_transform_fields(obj)
        self.viewport.update()

    def update_transform_fields(self, obj):
        for (group, axis), spin in self.transform_widgets.items():
            spin.blockSignals(True)

            if obj is None:
                spin.setValue(
                    0 if group != "Scale" else 1
                )
                spin.setEnabled(False)

            else:
                key = {
                    "Position": "position",
                    "Rotation": "rotation",
                    "Scale": "scale"
                }[group]

                axis_index = {
                    "X": 0, "Y": 1, "Z": 2
                }[axis]

                spin.setEnabled(True)
                spin.setValue(obj[key][axis_index])

            spin.blockSignals(False)

    def apply_transform(self):
        index = self.viewport.selected

        if index < 0 or index >= len(self.viewport.objects):
            return

        obj = self.viewport.objects[index]

        keys = {
            "Position": "position",
            "Rotation": "rotation",
            "Scale": "scale"
        }

        axes = {"X": 0, "Y": 1, "Z": 2}

        for (group, axis), spin in self.transform_widgets.items():
            obj[keys[group]][axes[axis]] = spin.value()

        self.viewport.update()

    def delete_selected(self):
        index = self.viewport.selected

        if index >= 0:
            self.delete_object()
            return

        item = self.browser.currentItem()

        if item is None:
            return

        sketch_index = item.data(
            0, Qt.ItemDataRole.UserRole
        )

        if sketch_index is None:
            return

        if not 0 <= sketch_index < len(self.viewport.sketch_items):
            return

        sketch_name = item.text(0)

        del self.viewport.sketch_items[sketch_index]
        self.sketches_item.removeChild(item)

        self.refresh_sketch_browser()
        self.add_timeline_item(f"Delete {sketch_name}")
        self.viewport.update()

    def delete_object(self):
        index = self.viewport.selected

        if index < 0:
            return

        obj = self.viewport.objects.pop(index)

        for i in range(self.bodies_item.childCount()):
            child = self.bodies_item.child(i)

            if child.text(0) == obj["name"]:
                self.bodies_item.removeChild(child)
                break

        self.select_object(-1)
        self.add_timeline_item(f"Delete {obj['name']}")
        self.viewport.update()

    def refresh_sketch_browser(self):
        self.sketches_item.takeChildren()

        for index, sketch in enumerate(self.viewport.sketch_items):
            name = (
                f"{sketch['kind']} {index + 1} "
                f"({sketch['plane']})"
            )

            item = QTreeWidgetItem([name])
            item.setData(0, Qt.ItemDataRole.UserRole, index)

            self.sketches_item.addChild(item)

        self.browser.expandItem(self.sketches_item)

    # --------------------------------------------------------
    # SKETCH COMMANDS
    # --------------------------------------------------------

    def start_sketch(self, plane, tool):
        self.active_plane = plane
        self.viewport.set_sketch(plane, tool)

        self.statusBar().showMessage(
            f"{plane} Sketch | {tool}: click points in the workspace"
        )

    def finish_sketch(self):
        was_sketching = self.viewport.sketch_tool is not None

        self.viewport.finish_sketch()

        if was_sketching:
            self.statusBar().showMessage("Sketch finished")

    def cancel_sketch(self):
        self.viewport.cancel_sketch()
        self.statusBar().showMessage("Sketch cancelled")

    # --------------------------------------------------------
    # EXTRUDE
    # --------------------------------------------------------

    def extrude_sketch(self):
        if not self.viewport.sketch_items:
            QMessageBox.information(
                self,
                "Extrude",
                "First create a rectangle or circle sketch."
            )
            return

        item = self.viewport.sketch_items[-1]

        if item["kind"] not in ("Rectangle", "Circle"):
            QMessageBox.information(
                self,
                "Extrude",
                "Extrude currently supports Rectangle and Circle."
            )
            return

        dialog = ExtrudeDialog(self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        distance = dialog.distance.value()

        if abs(distance) < 0.001:
            QMessageBox.warning(
                self,
                "Extrude",
                "Distance cannot be zero."
            )
            return

        if dialog.direction.currentText() == "Symmetric":
            mesh = self.make_extrusion(
                item,
                distance,
                -distance / 2
            )
        else:
            mesh = self.make_extrusion(
                item,
                distance,
                0
            )

        if mesh:
            self.add_object("Extrusion", mesh)
            self.add_timeline_item(
                f"Extrude {distance:g}"
            )

    def make_extrusion(self, item, distance, start_depth=0):
        points = item["points"]

        if len(points) < 2:
            return None

        if item["kind"] == "Rectangle":
            (x1, y1), (x2, y2) = points[:2]

            if abs(x2 - x1) < 0.001 or abs(y2 - y1) < 0.001:
                return None

            outline = [
                (x1, y1),
                (x2, y1),
                (x2, y2),
                (x1, y2)
            ]

        else:
            (cx, cy), (px, py) = points[:2]
            radius = math.hypot(px - cx, py - cy)

            if radius < 0.01:
                return None

            outline = []

            for i in range(48):
                angle = 2 * math.pi * i / 48

                outline.append((
                    cx + math.cos(angle) * radius,
                    cy + math.sin(angle) * radius
                ))

        plane = item["plane"]

        base = [
            self.map_plane_point(
                plane, u, v, start_depth
            )
            for u, v in outline
        ]

        top = [
            self.map_plane_point(
                plane, u, v, start_depth + distance
            )
            for u, v in outline
        ]

        n = len(outline)
        vertices = base + top
        faces = []

        for i in range(n):
            j = (i + 1) % n

            faces.append((i, j, n + j))
            faces.append((i, n + j, n + i))

        for i in range(1, n - 1):
            faces.append((0, i + 1, i))
            faces.append((n, n + i, n + i + 1))

        return {
            "vertices": vertices,
            "faces": faces
        }

    def map_plane_point(self, plane, u, v, depth):
        if plane == "XY":
            return [u, v, depth]

        if plane == "XZ":
            return [u, depth, v]

        return [depth, u, v]

    # --------------------------------------------------------
    # TIMELINE
    # --------------------------------------------------------

    def add_timeline_item(self, text):
        self.timeline.addItem(text)
        self.timeline.setCurrentRow(
            self.timeline.count() - 1
        )

    # --------------------------------------------------------
    # CAMERA
    # --------------------------------------------------------

    def reset_camera(self):
        self.viewport.camera_x = 25
        self.viewport.camera_y = -35
        self.viewport.camera_distance = 10
        self.viewport.camera_target = [0.0, 0.0, 0.0]
        self.viewport.update()

    def set_view(self, view):
        if view == "Home":
            self.reset_camera()

        elif view == "Top":
            self.viewport.camera_x = 0
            self.viewport.camera_y = 0

        elif view == "Front":
            self.viewport.camera_x = 90
            self.viewport.camera_y = 0

        elif view == "Right":
            self.viewport.camera_x = 0
            self.viewport.camera_y = 90

        self.viewport.update()

    # --------------------------------------------------------
    # PROJECT FILES
    # --------------------------------------------------------

    def new_project(self):
        if self.viewport.objects or self.viewport.sketch_items:
            answer = QMessageBox.question(
                self,
                "New Project",
                "Clear the current project?"
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        self.viewport.objects.clear()
        self.viewport.sketch_items.clear()
        self.object_counts.clear()

        self.bodies_item.takeChildren()
        self.sketches_item.takeChildren()
        self.timeline.clear()

        self.viewport.selected = -1
        self.viewport.cancel_sketch()

        self.select_object(-1)
        self.reset_camera()

        self.statusBar().showMessage("New project")

    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save KZ Design Project",
            "",
            "KZ Design Project (*.kzd)"
        )

        if not path:
            return

        if not path.lower().endswith(".kzd"):
            path += ".kzd"

        data = {
            "objects": self.viewport.objects,
            "sketches": self.viewport.sketch_items,
            "version": 2
        }

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)

            self.statusBar().showMessage("Project saved")

        except Exception as error:
            QMessageBox.critical(
                self,
                "Save Error",
                str(error)
            )

    def load_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open KZ Design Project",
            "",
            "KZ Design Project (*.kzd)"
        )

        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            objects = data.get("objects", [])
            sketches = data.get("sketches", [])

            if not isinstance(objects, list) or not isinstance(sketches, list):
                raise ValueError("Invalid project file.")

            for obj in objects:
                if not isinstance(obj, dict):
                    raise ValueError("Invalid object data.")

                if "name" not in obj or "type" not in obj:
                    raise ValueError("Object is missing required data.")

            self.viewport.objects = objects
            self.viewport.sketch_items = sketches

            self.bodies_item.takeChildren()
            self.sketches_item.takeChildren()
            self.object_counts.clear()

            for obj in self.viewport.objects:
                self.bodies_item.addChild(
                    QTreeWidgetItem([obj["name"]])
                )

                shape = obj["type"]

                self.object_counts[shape] = (
                    self.object_counts.get(shape, 0) + 1
                )

            self.refresh_sketch_browser()

            self.browser.expandAll()
            self.timeline.clear()

            self.viewport.selected = -1
            self.select_object(-1)
            self.viewport.cancel_sketch()
            self.viewport.update()

            self.statusBar().showMessage("Project loaded")

        except Exception as error:
            QMessageBox.critical(
                self,
                "Open Error",
                str(error)
            )


# ============================================================
# START
# ============================================================

if __name__ == "__main__":
    fmt = QSurfaceFormat()
    fmt.setVersion(2, 1)
    fmt.setProfile(
        QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile
    )

    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)

    window = KZDesign()
    window.show()

    sys.exit(app.exec())
