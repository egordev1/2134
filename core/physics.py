class Collider:
    def __init__(self, collider_type="BOX", size=(1.0, 1.0, 1.0), center=(0.0, 0.0, 0.0)):
        self.type = collider_type
        self.size = list(size)
        self.center = list(center)
        self.is_trigger = False

class Rigidbody:
    def __init__(self, mass=1.0, use_gravity=True):
        self.mass = mass
        self.drag = 0.1
        self.angular_drag = 0.05
        self.use_gravity = use_gravity
        self.is_kinematic = False
        self.velocity = [0.0, 0.0, 0.0]
        self.angular_velocity = [0.0, 0.0, 0.0]

class PhysicsEngine:
    def __init__(self):
        self.gravity = [0.0, -9.81, 0.0]
        self.collisions = []
    
    def update(self, dt, objects):
        """Update physics simulation"""
        self.collisions.clear()
        
        # Apply physics to objects with rigidbodies
        for obj in objects:
            if hasattr(obj, 'rigidbody') and obj.rigidbody and not obj.rigidbody.is_kinematic:
                self._apply_physics(obj, dt)
        
        # Check for collisions
        self._check_collisions(objects)
    
    def _apply_physics(self, obj, dt):
        """Apply physics forces to an object"""
        rb = obj.rigidbody
        
        # Apply gravity
        if rb.use_gravity:
            for i in range(3):
                rb.velocity[i] += self.gravity[i] * dt * rb.mass
        
        # Apply drag
        for i in range(3):
            rb.velocity[i] *= (1.0 - rb.drag * dt)
            rb.angular_velocity[i] *= (1.0 - rb.angular_drag * dt)
        
        # Update position and rotation
        for i in range(3):
            obj.position[i] += rb.velocity[i] * dt
            obj.rotation[i] += rb.angular_velocity[i] * dt
    
    def _check_collisions(self, objects):
        """Check for collisions between objects"""
        for i in range(len(objects)):
            obj1 = objects[i]
            if not hasattr(obj1, 'collider') or not obj1.collider:
                continue
                
            for j in range(i + 1, len(objects)):
                obj2 = objects[j]
                if not hasattr(obj2, 'collider') or not obj2.collider:
                    continue
                
                if self._check_collision(obj1, obj2):
                    self.collisions.append((obj1, obj2))
    
    def _check_collision(self, obj1, obj2):
        """Check if two objects are colliding"""
        if obj1.collider.type == "BOX" and obj2.collider.type == "BOX":
            return self._check_aabb_collision(obj1, obj2)
        
        # Add other collision types here (SPHERE, CAPSULE, etc.)
        return False
    
    def _check_aabb_collision(self, obj1, obj2):
        """Axis-Aligned Bounding Box collision detection"""
        # Calculate world space bounds for obj1
        min1 = [
            obj1.position[0] - obj1.collider.size[0] / 2 + obj1.collider.center[0],
            obj1.position[1] - obj1.collider.size[1] / 2 + obj1.collider.center[1],
            obj1.position[2] - obj1.collider.size[2] / 2 + obj1.collider.center[2]
        ]
        max1 = [
            obj1.position[0] + obj1.collider.size[0] / 2 + obj1.collider.center[0],
            obj1.position[1] + obj1.collider.size[1] / 2 + obj1.collider.center[1],
            obj1.position[2] + obj1.collider.size[2] / 2 + obj1.collider.center[2]
        ]
        
        # Calculate world space bounds for obj2
        min2 = [
            obj2.position[0] - obj2.collider.size[0] / 2 + obj2.collider.center[0],
            obj2.position[1] - obj2.collider.size[1] / 2 + obj2.collider.center[1],
            obj2.position[2] - obj2.collider.size[2] / 2 + obj2.collider.center[2]
        ]
        max2 = [
            obj2.position[0] + obj2.collider.size[0] / 2 + obj2.collider.center[0],
            obj2.position[1] + obj2.collider.size[1] / 2 + obj2.collider.center[1],
            obj2.position[2] + obj2.collider.size[2] / 2 + obj2.collider.center[2]
        ]
        
        # Check for overlap on all axes
        return (min1[0] <= max2[0] and max1[0] >= min2[0] and
                min1[1] <= max2[1] and max1[1] >= min2[1] and
                min1[2] <= max2[2] and max1[2] >= min2[2])
    
    def add_force(self, obj, force, force_mode="FORCE"):
        """Add force to an object"""
        if hasattr(obj, 'rigidbody') and obj.rigidbody:
            if force_mode == "FORCE":
                # F = ma, so a = F/m
                acceleration = [f / obj.rigidbody.mass for f in force]
                for i in range(3):
                    obj.rigidbody.velocity[i] += acceleration[i]
            elif force_mode == "IMPULSE":
                # Direct velocity change
                for i in range(3):
                    obj.rigidbody.velocity[i] += force[i]
    
    def add_torque(self, obj, torque, force_mode="FORCE"):
        """Add torque to an object"""
        if hasattr(obj, 'rigidbody') and obj.rigidbody:
            if force_mode == "FORCE":
                angular_acceleration = [t / obj.rigidbody.mass for t in torque]
                for i in range(3):
                    obj.rigidbody.angular_velocity[i] += angular_acceleration[i]
            elif force_mode == "IMPULSE":
                for i in range(3):
                    obj.rigidbody.angular_velocity[i] += torque[i]
    
    def raycast(self, origin, direction, max_distance=1000.0, objects=None):
        """Cast a ray and return the first object hit"""
        if objects is None:
            return None, max_distance
        
        closest_hit = None
        closest_distance = max_distance
        
        for obj in objects:
            if hasattr(obj, 'collider') and obj.collider:
                hit, distance = self._ray_aabb_intersection(origin, direction, obj)
                if hit and distance < closest_distance:
                    closest_hit = obj
                    closest_distance = distance
        
        return closest_hit, closest_distance
    
    def _ray_aabb_intersection(self, origin, direction, obj):
        """Check if ray intersects with AABB collider"""
        if not hasattr(obj, 'collider') or obj.collider.type != "BOX":
            return False, float('inf')
        
        # Get AABB bounds in world space
        min_bound = [
            obj.position[0] - obj.collider.size[0] / 2 + obj.collider.center[0],
            obj.position[1] - obj.collider.size[1] / 2 + obj.collider.center[1],
            obj.position[2] - obj.collider.size[2] / 2 + obj.collider.center[2]
        ]
        max_bound = [
            obj.position[0] + obj.collider.size[0] / 2 + obj.collider.center[0],
            obj.position[1] + obj.collider.size[1] / 2 + obj.collider.center[1],
            obj.position[2] + obj.collider.size[2] / 2 + obj.collider.center[2]
        ]
        
        tmin = 0.0
        tmax = float('inf')
        
        for i in range(3):
            if abs(direction[i]) < 1e-6:
                # Ray is parallel to this axis
                if origin[i] < min_bound[i] or origin[i] > max_bound[i]:
                    return False, float('inf')
            else:
                ood = 1.0 / direction[i]
                t1 = (min_bound[i] - origin[i]) * ood
                t2 = (max_bound[i] - origin[i]) * ood
                
                if t1 > t2:
                    t1, t2 = t2, t1
                
                if t1 > tmin:
                    tmin = t1
                if t2 < tmax:
                    tmax = t2
                
                if tmin > tmax:
                    return False, float('inf')
        
        return True, tmin