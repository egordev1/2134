import random
from OpenGL.GL import *

class Particle:
    def __init__(self):
        self.position = [0, 0, 0]
        self.velocity = [0, 0, 0]
        self.color = [1, 1, 1, 1]
        self.size = 1.0
        self.lifetime = 1.0
        self.age = 0.0

class ParticleSystem:
    def __init__(self, max_particles=1000):
        self.max_particles = max_particles
        self.particles = []
        self.emission_rate = 10.0
        self.emission_time = 0.0
        self.position = [0, 0, 0]
        self.start_color = [1, 0.5, 0.2, 1]
        self.end_color = [1, 1, 1, 0]
        self.start_size = 0.1
        self.end_size = 0.01
        self.start_lifetime = 2.0
        self.velocity_range = [-1, 1]
        self.playing = True
        
    def update(self, dt):
        # Update existing particles
        for particle in self.particles[:]:
            particle.age += dt
            if particle.age >= particle.lifetime:
                self.particles.remove(particle)
                continue
                
            # Update position
            for i in range(3):
                particle.position[i] += particle.velocity[i] * dt
                
            # Update color and size (lerp)
            t = particle.age / particle.lifetime
            particle.color = [
                self.start_color[i] + t * (self.end_color[i] - self.start_color[i])
                for i in range(4)
            ]
            particle.size = self.start_size + t * (self.end_size - self.start_size)
        
        # Emit new particles
        if self.playing:
            self.emission_time += dt
            particles_to_emit = int(self.emission_rate * self.emission_time)
            
            for _ in range(particles_to_emit):
                if len(self.particles) < self.max_particles:
                    self.emit_particle()
                    
            self.emission_time -= particles_to_emit / self.emission_rate
    
    def emit_particle(self):
        particle = Particle()
        particle.position = self.position[:]
        particle.velocity = [
            random.uniform(*self.velocity_range),
            random.uniform(*self.velocity_range),
            random.uniform(*self.velocity_range)
        ]
        particle.color = self.start_color[:]
        particle.size = self.start_size
        particle.lifetime = random.uniform(0.8, 1.2) * self.start_lifetime
        particle.age = 0.0
        
        self.particles.append(particle)
    
    def draw(self):
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        
        glBegin(GL_QUADS)
        for particle in self.particles:
            glColor4f(*particle.color)
            size = particle.size / 2
            
            # Billboarding quad
            glVertex3f(particle.position[0] - size, particle.position[1] - size, particle.position[2])
            glVertex3f(particle.position[0] + size, particle.position[1] - size, particle.position[2])
            glVertex3f(particle.position[0] + size, particle.position[1] + size, particle.position[2])
            glVertex3f(particle.position[0] - size, particle.position[1] + size, particle.position[2])
        glEnd()
        
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
    
    def play(self):
        self.playing = True
    
    def stop(self):
        self.playing = False
    
    def set_position(self, position):
        self.position = position[:]