from PyQt5.QtWidgets import QOpenGLWidget
from PyQt5.QtCore import Qt, QPoint, QTimer
from PyQt5.QtGui import QCursor
from OpenGL.GL import *
from OpenGL.GLU import *
from math import sin, cos, radians, sqrt, atan2, degrees
import time
import numpy as np

class GLWidget(QOpenGLWidget):
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        
        # Camera settings (Unity-style)
        self.camera_position = [0.0, 2.0, 8.0]
        self.camera_rotation = [-15.0, 0.0]
        self.camera_speed = 2.0
        self.rotation_speed = 0.3
        self.camera_near = 0.1
        self.camera_far = 1000.0
        self.camera_fov = 60.0
        
        # Control states
        self.is_rotating = False
        self.is_panning = False
        self.is_orbiting = False
        self.last_mouse_pos = QPoint()
        self.mouse_sensitivity = 0.1
        
        # Display settings
        self.show_grid = True
        self.show_axes = True
        self.show_gizmos = True
        self.show_colliders = False
        self.show_normals = False
        self.lighting_enabled = True
        self.wireframe_mode = False
        self.shading_mode = 0  # 0 = Lit, 1 = Unlit, 2 = Wireframe
        
        # Rendering settings
        self.msaa_samples = 4
        self.vsync_enabled = True
        
        # Time tracking
        self.last_time = time.time()
        self.delta_time = 0.0
        self.fps = 60
        self.frame_count = 0
        self.fps_time = 0.0
        
        # Selection and interaction
        self.hovered_object = None
        self.dragging = False
        self.drag_start_pos = QPoint()
        
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        
        # Enable multisampling
        format = self.format()
        format.setSamples(self.msaa_samples)
        self.setFormat(format)
        
        # Update timer (60 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)  # ~60 FPS

    def initializeGL(self):
        # Initialize OpenGL context
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_MULTISAMPLE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Set polygon offset for better wireframe rendering
        glEnable(GL_POLYGON_OFFSET_LINE)
        glPolygonOffset(-1.0, -1.0)
        
        # Lighting setup
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glShadeModel(GL_SMOOTH)
        
        # Directional light (like Unity)
        glLightfv(GL_LIGHT0, GL_POSITION, [0.5, 1.0, 0.5, 0.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1.0])
        glLightfv(GL_LIGHT0, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])
        
        # Set clear color (Unity-like dark gray)
        glClearColor(0.22, 0.22, 0.22, 1.0)
        
        print(f"OpenGL initialized")
        print(f"Multisampling: {self.msaa_samples} samples")

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        
        aspect = w / h if h > 0 else 1
        gluPerspective(self.camera_fov, aspect, self.camera_near, self.camera_far)
        
        glMatrixMode(GL_MODELVIEW)

    def paintGL(self):
        # Calculate frame timing
        current_time = time.time()
        self.delta_time = current_time - self.last_time
        self.last_time = current_time
        self.frame_count += 1
        self.fps_time += self.delta_time
        
        # Update FPS counter every second
        if self.fps_time >= 1.0:
            self.fps = self.frame_count
            self.frame_count = 0
            self.fps_time = 0.0
        
        # Clear buffers
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        
        # Update scene (physics, animations, particles)
        self.scene.update(self.delta_time)
        
        # Set ambient light from scene
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, self.scene.ambient_light)
        
        # Update camera
        self.update_camera()
        
        # Set rendering mode
        if self.wireframe_mode or self.shading_mode == 2:
            glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        else:
            glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
            
        if self.lighting_enabled and self.shading_mode == 0:
            glEnable(GL_LIGHTING)
        else:
            glDisable(GL_LIGHTING)
        
        # Draw scene elements
        if self.show_grid:
            self.draw_grid()
        if self.show_axes:
            self.draw_axes()
        
        # Draw scene objects
        for obj in self.scene.objects:
            self.draw_object(obj)
        
        # Draw colliders if enabled
        if self.show_colliders:
            self.draw_colliders()
        
        # Draw gizmos if enabled
        if self.show_gizmos:
            self.draw_gizmos()
        
        # Draw particle systems
        for ps in self.scene.particle_systems:
            ps.draw()

    def update_camera(self):
        # Unity-style camera transformation
        glRotatef(self.camera_rotation[0], 1, 0, 0)  # Pitch
        glRotatef(self.camera_rotation[1], 0, 1, 0)  # Yaw
        glTranslatef(-self.camera_position[0], -self.camera_position[1], -self.camera_position[2])

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.is_rotating = True
            self.setCursor(Qt.ClosedHandCursor)
        elif event.button() == Qt.MiddleButton:
            self.is_panning = True
            self.setCursor(Qt.SizeAllCursor)
        elif event.button() == Qt.LeftButton and event.modifiers() & Qt.AltModifier:
            self.is_orbiting = True
            self.setCursor(Qt.SizeAllCursor)
        elif event.button() == Qt.LeftButton:
            # Object selection
            self.handle_object_selection(event.pos())
        
        self.last_mouse_pos = event.pos()

    def mouseReleaseEvent(self, event):
        self.is_rotating = False
        self.is_panning = False
        self.is_orbiting = False
        self.setCursor(Qt.ArrowCursor)

    def mouseMoveEvent(self, event):
        dx = event.x() - self.last_mouse_pos.x()
        dy = event.y() - self.last_mouse_pos.y()
        
        if self.is_rotating:
            # Free look rotation
            self.camera_rotation[1] += dx * self.rotation_speed
            self.camera_rotation[0] += dy * self.rotation_speed
            self.camera_rotation[0] = max(-89, min(89, self.camera_rotation[0]))
            
        elif self.is_panning:
            # Camera panning
            right = self.get_right_vector()
            up = self.get_up_vector()
            
            pan_speed = 0.01 * self.get_camera_distance()
            self.camera_position[0] -= right[0] * dx * pan_speed
            self.camera_position[1] -= right[1] * dx * pan_speed
            self.camera_position[2] -= right[2] * dx * pan_speed
            
            self.camera_position[0] += up[0] * dy * pan_speed
            self.camera_position[1] += up[1] * dy * pan_speed
            self.camera_position[2] += up[2] * dy * pan_speed
            
        elif self.is_orbiting:
            # Orbit around selected object
            if self.scene.selected_object:
                target = self.scene.selected_object.position
                distance = self.get_camera_distance()
                
                self.camera_rotation[1] += dx * self.rotation_speed
                self.camera_rotation[0] += dy * self.rotation_speed
                self.camera_rotation[0] = max(-89, min(89, self.camera_rotation[0]))
                
                forward = self.get_forward_vector()
                self.camera_position = [
                    target[0] - forward[0] * distance,
                    target[1] - forward[1] * distance,
                    target[2] - forward[2] * distance
                ]
        
        self.last_mouse_pos = event.pos()
        self.update()

    def wheelEvent(self, event):
        # Camera zoom
        zoom_speed = 0.002 * self.get_camera_distance()
        forward = self.get_forward_vector()
        
        self.camera_position[0] += forward[0] * event.angleDelta().y() * zoom_speed
        self.camera_position[1] += forward[1] * event.angleDelta().y() * zoom_speed
        self.camera_position[2] += forward[2] * event.angleDelta().y() * zoom_speed
        
        self.update()

    def keyPressEvent(self, event):
        # Camera movement with WASD keys
        move_speed = self.camera_speed * self.delta_time
        forward = self.get_forward_vector()
        right = self.get_right_vector()
        
        if event.key() == Qt.Key_W:
            self.camera_position[0] += forward[0] * move_speed
            self.camera_position[1] += forward[1] * move_speed
            self.camera_position[2] += forward[2] * move_speed
        elif event.key() == Qt.Key_S:
            self.camera_position[0] -= forward[0] * move_speed
            self.camera_position[1] -= forward[1] * move_speed
            self.camera_position[2] -= forward[2] * move_speed
        elif event.key() == Qt.Key_A:
            self.camera_position[0] -= right[0] * move_speed
            self.camera_position[1] -= right[1] * move_speed
            self.camera_position[2] -= right[2] * move_speed
        elif event.key() == Qt.Key_D:
            self.camera_position[0] += right[0] * move_speed
            self.camera_position[1] += right[1] * move_speed
            self.camera_position[2] += right[2] * move_speed
        elif event.key() == Qt.Key_Q:  # Move down
            self.camera_position[1] -= move_speed
        elif event.key() == Qt.Key_E:  # Move up
            self.camera_position[1] += move_speed
        elif event.key() == Qt.Key_G:  # Toggle grid
            self.show_grid = not self.show_grid
        elif event.key() == Qt.Key_X:  # Toggle axes
            self.show_axes = not self.show_axes
        elif event.key() == Qt.Key_Z:  # Toggle gizmos
            self.show_gizmos = not self.show_gizmos
        elif event.key() == Qt.Key_C:  # Toggle colliders
            self.show_colliders = not self.show_colliders
        elif event.key() == Qt.Key_L:  # Toggle lighting
            self.lighting_enabled = not self.lighting_enabled
        
        self.update()

    def get_forward_vector(self):
        pitch = radians(self.camera_rotation[0])
        yaw = radians(self.camera_rotation[1])
        
        x = sin(yaw) * cos(pitch)
        y = -sin(pitch)
        z = -cos(yaw) * cos(pitch)
        
        length = sqrt(x*x + y*y + z*z)
        if length > 0:
            return [x/length, y/length, z/length]
        return [0, 0, -1]

    def get_right_vector(self):
        forward = self.get_forward_vector()
        up = [0, 1, 0]
        
        rx = forward[1] * up[2] - forward[2] * up[1]
        ry = forward[2] * up[0] - forward[0] * up[2]
        rz = forward[0] * up[1] - forward[1] * up[0]
        
        length = sqrt(rx*rx + ry*ry + rz*rz)
        if length > 0:
            return [rx/length, ry/length, rz/length]
        return [1, 0, 0]

    def get_up_vector(self):
        forward = self.get_forward_vector()
        right = self.get_right_vector()
        
        ux = right[1] * forward[2] - right[2] * forward[1]
        uy = right[2] * forward[0] - right[0] * forward[2]
        uz = right[0] * forward[1] - right[1] * forward[0]
        
        length = sqrt(ux*ux + uy*uy + uz*uz)
        if length > 0:
            return [ux/length, uy/length, uz/length]
        return [0, 1, 0]

    def get_camera_distance(self):
        # Calculate distance from camera to origin
        return sqrt(self.camera_position[0]**2 + 
                   self.camera_position[1]**2 + 
                   self.camera_position[2]**2)

    def handle_object_selection(self, mouse_pos):
        # Simple object picking based on screen proximity
        closest_obj = None
        closest_dist = float('inf')
        
        for obj in self.scene.objects:
            # Simple distance-based selection (would need proper raycasting)
            # For now, just select based on name or other criteria
            dist = self.get_screen_distance(mouse_pos, obj)
            if dist < 100 and dist < closest_dist:  # 10px radius
                closest_obj = obj
                closest_dist = dist
        
        if closest_obj:
            self.scene.selected_object = closest_obj
            if hasattr(self.parent(), 'on_object_selected'):
                self.parent().on_object_selected(closest_obj)

    def get_screen_distance(self, mouse_pos, obj):
        # Simplified screen distance calculation
        # In real implementation, use proper projection
        return abs(mouse_pos.x() - 100) + abs(mouse_pos.y() - 100)  # Placeholder

    def draw_grid(self):
        glDisable(GL_LIGHTING)
        glLineWidth(1.0)
        
        # Major grid lines (every 5 units)
        glColor4f(0.4, 0.4, 0.4, 0.6)
        glBegin(GL_LINES)
        size = 50
        for i in range(-size, size + 1, 5):
            if i == 0:
                continue
            glVertex3f(i, 0, -size)
            glVertex3f(i, 0, size)
            glVertex3f(-size, 0, i)
            glVertex3f(size, 0, i)
        glEnd()
        
        # Minor grid lines
        glColor4f(0.3, 0.3, 0.3, 0.3)
        glBegin(GL_LINES)
        for i in range(-size, size + 1):
            if i % 5 != 0:
                glVertex3f(i, 0, -size)
                glVertex3f(i, 0, size)
                glVertex3f(-size, 0, i)
                glVertex3f(size, 0, i)
        glEnd()
        
        # Center lines (thicker)
        glLineWidth(2.0)
        glColor4f(0.8, 0.8, 0.8, 0.8)
        glBegin(GL_LINES)
        glVertex3f(-size, 0, 0)
        glVertex3f(size, 0, 0)
        glVertex3f(0, 0, -size)
        glVertex3f(0, 0, size)
        glEnd()
        
        glEnable(GL_LIGHTING)

    def draw_axes(self):
        glDisable(GL_LIGHTING)
        glLineWidth(3.0)
        
        glBegin(GL_LINES)
        # X axis (red)
        glColor3f(1, 0.2, 0.2)
        glVertex3f(0, 0, 0)
        glVertex3f(3, 0, 0)
        
        # Y axis (green)
        glColor3f(0.2, 1, 0.2)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 3, 0)
        
        # Z axis (blue)
        glColor3f(0.2, 0.4, 1)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, 3)
        glEnd()
        
        # Draw axis markers
        glPointSize(6.0)
        glBegin(GL_POINTS)
        glColor3f(1, 0, 0)  # X
        glVertex3f(3.2, 0, 0)
        glColor3f(0, 1, 0)  # Y
        glVertex3f(0, 3.2, 0)
        glColor3f(0.2, 0.4, 1)  # Z
        glVertex3f(0, 0, 3.2)
        glEnd()
        
        glLineWidth(1.0)
        glEnable(GL_LIGHTING)

    def draw_colliders(self):
        glDisable(GL_LIGHTING)
        glLineWidth(1.5)
        
        for obj in self.scene.objects:
            if hasattr(obj, 'collider') and obj.collider and obj.visible:
                glPushMatrix()
                glTranslatef(*obj.position)
                
                if obj == self.scene.selected_object:
                    glColor4f(0, 1, 0, 0.8)  # Green for selected
                else:
                    glColor4f(1, 0.5, 0, 0.6)  # Orange for others
                
                if obj.collider.type == "BOX":
                    size = obj.collider.size
                    # Draw wireframe box
                    glBegin(GL_LINE_LOOP)
                    glVertex3f(-size[0]/2, -size[1]/2, -size[2]/2)
                    glVertex3f(size[0]/2, -size[1]/2, -size[2]/2)
                    glVertex3f(size[0]/2, size[1]/2, -size[2]/2)
                    glVertex3f(-size[0]/2, size[1]/2, -size[2]/2)
                    glEnd()
                    
                    glBegin(GL_LINE_LOOP)
                    glVertex3f(-size[0]/2, -size[1]/2, size[2]/2)
                    glVertex3f(size[0]/2, -size[1]/2, size[2]/2)
                    glVertex3f(size[0]/2, size[1]/2, size[2]/2)
                    glVertex3f(-size[0]/2, size[1]/2, size[2]/2)
                    glEnd()
                    
                    glBegin(GL_LINES)
                    glVertex3f(-size[0]/2, -size[1]/2, -size[2]/2)
                    glVertex3f(-size[0]/2, -size[1]/2, size[2]/2)
                    
                    glVertex3f(size[0]/2, -size[1]/2, -size[2]/2)
                    glVertex3f(size[0]/2, -size[1]/2, size[2]/2)
                    
                    glVertex3f(size[0]/2, size[1]/2, -size[2]/2)
                    glVertex3f(size[0]/2, size[1]/2, size[2]/2)
                    
                    glVertex3f(-size[0]/2, size[1]/2, -size[2]/2)
                    glVertex3f(-size[0]/2, size[1]/2, size[2]/2)
                    glEnd()
                
                glPopMatrix()
        
        glEnable(GL_LIGHTING)

    def draw_gizmos(self):
        if not self.scene.selected_object:
            return
            
        obj = self.scene.selected_object
        glDisable(GL_LIGHTING)
        
        glPushMatrix()
        glTranslatef(*obj.position)
        
        # Transformation axes
        glLineWidth(3.0)
        glBegin(GL_LINES)
        glColor3f(1, 0, 0)  # X
        glVertex3f(0, 0, 0)
        glVertex3f(2, 0, 0)
        
        glColor3f(0, 1, 0)  # Y
        glVertex3f(0, 0, 0)
        glVertex3f(0, 2, 0)
        
        glColor3f(0, 0.5, 1)  # Z
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, 2)
        glEnd()
        
        # Bounding box
        glColor4f(1, 1, 1, 0.5)
        glLineWidth(1.5)
        glBegin(GL_LINE_LOOP)
        glVertex3f(-0.5, -0.5, -0.5)
        glVertex3f(0.5, -0.5, -0.5)
        glVertex3f(0.5, 0.5, -0.5)
        glVertex3f(-0.5, 0.5, -0.5)
        glEnd()
        
        glBegin(GL_LINE_LOOP)
        glVertex3f(-0.5, -0.5, 0.5)
        glVertex3f(0.5, -0.5, 0.5)
        glVertex3f(0.5, 0.5, 0.5)
        glVertex3f(-0.5, 0.5, 0.5)
        glEnd()
        
        glBegin(GL_LINES)
        glVertex3f(-0.5, -0.5, -0.5)
        glVertex3f(-0.5, -0.5, 0.5)
        
        glVertex3f(0.5, -0.5, -0.5)
        glVertex3f(0.5, -0.5, 0.5)
        
        glVertex3f(0.5, 0.5, -0.5)
        glVertex3f(0.5, 0.5, 0.5)
        
        glVertex3f(-0.5, 0.5, -0.5)
        glVertex3f(-0.5, 0.5, 0.5)
        glEnd()
        
        glPopMatrix()
        glEnable(GL_LIGHTING)

    def draw_object(self, obj):
        if not obj.visible:
            return
            
        glPushMatrix()
        glTranslatef(*obj.position)
        glRotatef(obj.rotation[0], 1, 0, 0)
        glRotatef(obj.rotation[1], 0, 1, 0)
        glRotatef(obj.rotation[2], 0, 0, 1)
        glScalef(*obj.scale)

        # Highlight selected object
        is_selected = obj == self.scene.selected_object
        if is_selected:
            glColor3f(1, 0.8, 0.2)  # Yellow highlight
        else:
            glColor3f(*obj.color)
        
        obj.draw()
        glPopMatrix()

    def reset_camera(self):
        self.camera_position = [0.0, 2.0, 8.0]
        self.camera_rotation = [-15.0, 0.0]
        self.update()

    def set_shading_mode(self, mode):
        self.shading_mode = mode
        if mode == 2:
            self.wireframe_mode = True
            self.lighting_enabled = False
        else:
            self.wireframe_mode = False
            self.lighting_enabled = (mode == 0)
        self.update()

    def focus_on_object(self, obj):
        if obj:
            # Smooth camera focus on object
            target_pos = obj.position
            distance = 5.0  # Default distance
            
            # Calculate camera position
            self.camera_position = [
                target_pos[0],
                target_pos[1] + 2.0,
                target_pos[2] + distance
            ]
            
            # Look at object
            dx = target_pos[0] - self.camera_position[0]
            dy = target_pos[1] - self.camera_position[1]
            dz = target_pos[2] - self.camera_position[2]
            
            self.camera_rotation[1] = degrees(atan2(dx, dz))
            self.camera_rotation[0] = degrees(atan2(dy, sqrt(dx*dx + dz*dz)))
            
            self.update()

    def toggle_grid(self):
        self.show_grid = not self.show_grid
        self.update()

    def toggle_axes(self):
        self.show_axes = not self.show_axes
        self.update()

    def toggle_gizmos(self):
        self.show_gizmos = not self.show_gizmos
        self.update()

    def toggle_colliders(self):
        self.show_colliders = not self.show_colliders
        self.update()

    def toggle_lighting(self):
        self.lighting_enabled = not self.lighting_enabled
        self.update()

    def set_wireframe(self, enabled):
        self.wireframe_mode = enabled
        self.update()

    def get_camera_info(self):
        return {
            'position': self.camera_position.copy(),
            'rotation': self.camera_rotation.copy(),
            'fov': self.camera_fov
        }

    def set_camera_info(self, position, rotation, fov=None):
        self.camera_position = position.copy()
        self.camera_rotation = rotation.copy()
        if fov:
            self.camera_fov = fov
        self.update()