from OpenGL.GL import *
from OpenGL.GLUT import *
from PIL import Image
import numpy as np

class Texture:
    def __init__(self, path=None):
        self.texture_id = glGenTextures(1)
        self.width = 0
        self.height = 0
        self.path = path
        
        if path:
            self.load_texture(path)
    
    def load_texture(self, path):
        try:
            image = Image.open(path)
            image = image.transpose(Image.FLIP_TOP_BOTTOM)
            img_data = np.array(list(image.getdata()), np.uint8)
            
            self.width = image.width
            self.height = image.height
            
            glBindTexture(GL_TEXTURE_2D, self.texture_id)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, self.width, self.height, 0,
                        GL_RGB, GL_UNSIGNED_BYTE, img_data)
            
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            
            glGenerateMipmap(GL_TEXTURE_2D)
            
        except Exception as e:
            print(f"Error loading texture {path}: {e}")
    
    def bind(self):
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
    
    def unbind(self):
        glBindTexture(GL_TEXTURE_2D, 0)