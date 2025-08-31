from OpenGL.GL import *
import math
from .material import MaterialLibrary

class GameObject:
    PRIMITIVE_CUBE = 0
    PRIMITIVE_SPHERE = 1
    PRIMITIVE_CYLINDER = 2
    
    def __init__(self, name="GameObject", position=(0.0, 0.0, 0.0), 
                 color=(1.0, 0.5, 0.3), primitive_type=0, material_name="Default"):
        self.name = name
        self.position = list(position)
        self.rotation = [0.0, 0.0, 0.0]
        self.scale = [1.0, 1.0, 1.0]
        self.color = list(color)
        self.primitive_type = primitive_type
        self.material_name = material_name  # Правильное имя атрибута
        
        # Physics components
        self.collider = None
        self.rigidbody = None
        
        # Render properties
        self.visible = True
        self.static = False
        
        # Material library
        self.material_lib = MaterialLibrary()
        
    def draw(self):
        if not self.visible:
            return
            
        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(self.rotation[0], 1, 0, 0)
        glRotatef(self.rotation[1], 0, 1, 0)
        glRotatef(self.rotation[2], 0, 0, 1)
        glScalef(*self.scale)

        # Apply material
        material = self.material_lib.get_material(self.material_name)
        material.apply()
        
        glColor3f(*self.color)

        if self.primitive_type == self.PRIMITIVE_CUBE:
            self.draw_cube()
        elif self.primitive_type == self.PRIMITIVE_SPHERE:
            self.draw_sphere(0.5, 16, 16)
        elif self.primitive_type == self.PRIMITIVE_CYLINDER:
            self.draw_cylinder(0.3, 1.0, 16)

        glPopMatrix()

    def add_collider(self, collider_type="BOX", size=(1.0, 1.0, 1.0)):
        from .physics import Collider
        self.collider = Collider(collider_type, size)
        return self.collider
        
    def add_rigidbody(self, mass=1.0, use_gravity=True):
        from .physics import Rigidbody
        self.rigidbody = Rigidbody(mass, use_gravity)
        return self.rigidbody

    def draw_cube(self):
        vertices = [
            # Front face
            [(-0.5, -0.5, 0.5), (0, 0, 1)],
            [(0.5, -0.5, 0.5), (0, 0, 1)],
            [(0.5, 0.5, 0.5), (0, 0, 1)],
            [(-0.5, 0.5, 0.5), (0, 0, 1)],
            
            # Back face
            [(-0.5, -0.5, -0.5), (0, 0, -1)],
            [(-0.5, 0.5, -0.5), (0, 0, -1)],
            [(0.5, 0.5, -0.5), (0, 0, -1)],
            [(0.5, -0.5, -0.5), (0, 0, -1)],
            
            # Left face
            [(-0.5, -0.5, -0.5), (-1, 0, 0)],
            [(-0.5, -0.5, 0.5), (-1, 0, 0)],
            [(-0.5, 0.5, 0.5), (-1, 0, 0)],
            [(-0.5, 0.5, -0.5), (-1, 0, 0)],
            
            # Right face
            [(0.5, -0.5, -0.5), (1, 0, 0)],
            [(0.5, 0.5, -0.5), (1, 0, 0)],
            [(0.5, 0.5, 0.5), (1, 0, 0)],
            [(0.5, -0.5, 0.5), (1, 0, 0)],
            
            # Top face
            [(-0.5, 0.5, -0.5), (0, 1, 0)],
            [(-0.5, 0.5, 0.5), (0, 1, 0)],
            [(0.5, 0.5, 0.5), (0, 1, 0)],
            [(0.5, 0.5, -0.5), (0, 1, 0)],
            
            # Bottom face
            [(-0.5, -0.5, -0.5), (0, -1, 0)],
            [(0.5, -0.5, -0.5), (0, -1, 0)],
            [(0.5, -0.5, 0.5), (0, -1, 0)],
            [(-0.5, -0.5, 0.5), (0, -1, 0)]
        ]
        
        glBegin(GL_QUADS)
        for vertex, normal in vertices:
            glNormal3f(*normal)
            glVertex3f(*vertex)
        glEnd()

    def draw_sphere(self, radius, slices, stacks):
        for i in range(stacks):
            lat0 = math.pi * (-0.5 + (i) / stacks)
            z0 = radius * math.sin(lat0)
            zr0 = radius * math.cos(lat0)

            lat1 = math.pi * (-0.5 + (i+1) / stacks)
            z1 = radius * math.sin(lat1)
            zr1 = radius * math.cos(lat1)

            glBegin(GL_QUAD_STRIP)
            for j in range(slices + 1):
                lng = 2 * math.pi * (j) / slices
                x = math.cos(lng)
                y = math.sin(lng)

                glNormal3f(x * zr0, y * zr0, z0)
                glVertex3f(x * zr0, y * zr0, z0)
                glNormal3f(x * zr1, y * zr1, z1)
                glVertex3f(x * zr1, y * zr1, z1)
            glEnd()

    def draw_cylinder(self, radius, height, segments):
        # Side
        glBegin(GL_QUAD_STRIP)
        for i in range(segments + 1):
            angle = 2.0 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            
            glNormal3f(math.cos(angle), 0, math.sin(angle))
            glVertex3f(x, -height/2, z)
            glVertex3f(x, height/2, z)
        glEnd()

        # Top cap
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glVertex3f(0, height/2, 0)
        for i in range(segments + 1):
            angle = 2.0 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            glVertex3f(x, height/2, z)
        glEnd()

        # Bottom cap
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, -1, 0)
        glVertex3f(0, -height/2, 0)
        for i in range(segments + 1):
            angle = 2.0 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            glVertex3f(x, -height/2, z)
        glEnd()