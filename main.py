import sys
from optparse import Option

import pyray as rl
import math


def draw_grid(center: rl.Vector3, normal: rl.Vector3,
              size: rl.Vector2, divisions: rl.Vector2,
              base_color: rl.Color):
    # Normalize normal
    n = rl.vector3_normalize(normal)

    # Pick a helper vector not parallel to n
    if abs(n.x) < 0.99:
        helper = rl.Vector3(1, 0, 0)
    else:
        helper = rl.Vector3(0, 1, 0)

    # Build tangent basis (u, v) on plane
    u = rl.vector3_normalize(rl.vector3_cross_product(n, helper))
    v = rl.vector3_normalize(rl.vector3_cross_product(n, u))

    # Half sizes
    half_x = size.x * 0.5
    half_y = size.y * 0.5

    step_x = size.x / divisions.x
    step_y = size.y / divisions.y

    # Lines parallel to v (sweep along u)
    for i in range(int(divisions.x) + 1):
        offset = -half_x + i * step_x
        p1 = rl.vector3_add(center, rl.vector3_add(rl.vector3_scale(u, offset), rl.vector3_scale(v, -half_y)))
        p2 = rl.vector3_add(center, rl.vector3_add(rl.vector3_scale(u, offset), rl.vector3_scale(v, half_y)))
        rl.draw_line_3d(p1, p2, base_color)

    # Lines parallel to u (sweep along v)
    for j in range(int(divisions.y) + 1):
        offset = -half_y + j * step_y
        p1 = rl.vector3_add(center, rl.vector3_add(rl.vector3_scale(v, offset), rl.vector3_scale(u, -half_x)))
        p2 = rl.vector3_add(center, rl.vector3_add(rl.vector3_scale(v, offset), rl.vector3_scale(u, half_x)))
        rl.draw_line_3d(p1, p2, base_color)


class Cube:
    position: rl.Vector3
    color: rl.Color
    size = 1

    def __init__(self, position: rl.Vector3, color: rl.Color):
        self.position = position
        self.color = color

    def get_bounding_box(self) -> rl.BoundingBox:
        return rl.BoundingBox(
            rl.Vector3(self.position.x - self.size / 2,
                       self.position.y - self.size / 2,
                       self.position.z - self.size / 2),
            rl.Vector3(self.position.x + self.size / 2,
                       self.position.y + self.size / 2,
                       self.position.z + self.size / 2)
        )

    def clone(self) -> 'Cube':
        c = Cube(
            position=rl.Vector3(self.position.x, self.position.y, self.position.z),
            color=rl.Color(self.color.r, self.color.g, self.color.b, self.color.a),
        )
        c.size = self.size
        return c

    def draw_body(self, color=None):
        cl = color if color is not None else self.color
        sz = self.size
        rl.draw_cube(self.position, sz, sz, sz, cl)

    def draw_frame(self, color=None):
        cl = color if color is not None else self.color
        sz = self.size
        rl.draw_cube_wires(self.position, sz, sz, sz, cl)


def flag(v: bool) -> str:
    return '#' if v else '.'


class KMFlags:
    def __init__(self):
        self.mlb = False
        self.mmb = False
        self.mrb = False
        self.ls = False
        self.lc = False
        self.la = False
        self.rs = False
        self.rc = False
        self.ra = False

    def update(self):
        self.mlb = rl.is_mouse_button_down(rl.MouseButton.MOUSE_BUTTON_LEFT)
        self.mmb = rl.is_mouse_button_down(rl.MouseButton.MOUSE_BUTTON_MIDDLE)
        self.mrb = rl.is_mouse_button_down(rl.MouseButton.MOUSE_BUTTON_RIGHT)
        self.ls = rl.is_key_down(rl.KeyboardKey.KEY_LEFT_SHIFT)
        self.lc = rl.is_key_down(rl.KeyboardKey.KEY_LEFT_CONTROL)
        self.la = rl.is_key_down(rl.KeyboardKey.KEY_LEFT_ALT)
        self.rs = rl.is_key_down(rl.KeyboardKey.KEY_RIGHT_SHIFT)
        self.rc = rl.is_key_down(rl.KeyboardKey.KEY_RIGHT_CONTROL)
        self.ra = rl.is_key_down(rl.KeyboardKey.KEY_RIGHT_ALT)

    def flags(self) -> int:
        return self.mlb * (1 << 0) + self.mmb * (1 << 1) + self.mrb * (1 << 2) + self.ls * (1 << 3) + self.lc * (
                1 << 4) + self.la * (1 << 5) + self.rs * (1 << 6) + self.rc * (1 << 7) + self.ra * 1 << 8

    def status(self) -> str:
        return f"""M:{flag(self.mlb)}{flag(self.mmb)}{flag(self.mrb)},KB:{flag(self.ls)}{flag(self.lc)}{flag(self.la)}|{flag(self.ra)}{flag(self.rc)}{flag(self.rs)}F:0x{hex(self.flags())}|{self.flags()}"""


def snap_to_grid(x: float, size: float = 1) -> float:
    if x < 0:
        return round(x / size) * size
    else:
        return round(x / size) * size


# Snap helper
def snap_to_grid_3d(x: float, y: float, z: float, size: float = 1) -> tuple[float, float, float]:
    return (snap_to_grid(x, size),
            snap_to_grid(y, size),
            snap_to_grid(z, size))


def get_mouse_ray(mouse_pos: rl.Vector2, camera: rl.Camera3D) -> rl.Ray:
    # Normalized device coords
    x = (2.0 * mouse_pos.x) / rl.get_screen_width() - 1.0
    y = 1.0 - (2.0 * mouse_pos.y) / rl.get_screen_height()

    fov_y = math.radians(camera.fovy)
    aspect = rl.get_screen_width() / rl.get_screen_height()

    # Camera basis vectors
    forward = rl.vector3_normalize(rl.vector3_subtract(camera.target, camera.position))
    right = rl.vector3_normalize(rl.vector3_cross_product(forward, camera.up))
    up = rl.vector3_cross_product(right, forward)

    # Scale by fov/aspect
    near_plane_height = 2.0 * math.tan(fov_y / 2.0)
    near_plane_width = near_plane_height * aspect

    direction = rl.vector3_add(
        forward,
        rl.vector3_add(
            rl.vector3_scale(right, x * near_plane_width / 2.0),
            rl.vector3_scale(up, y * near_plane_height / 2.0)
        )
    )
    direction = rl.vector3_normalize(direction)

    return rl.Ray(camera.position, direction)


def ray_intersect_ground(ray: rl.Ray, ground_y: float = 0.0) -> rl.Vector3:
    # Plane: y = ground_y
    if ray.direction.y == 0:
        return None  # parallel
    t = (ground_y - ray.position.y) / ray.direction.y
    if t < 0:
        return None  # behind ray
    hit_point = rl.Vector3(
        ray.position.x + t * ray.direction.x,
        ground_y,
        ray.position.z + t * ray.direction.z
    )
    return hit_point


def update_camera_from_angles(camera: rl.Camera3D, yaw: float, pitch: float, radius: float, target: rl.Vector3):
    # Clamp pitch to avoid flip
    pitch = max(-89.9, min(89.9, pitch))
    # Convert spherical to cartesian
    x = target.x + radius * math.cos(math.radians(pitch)) * math.cos(math.radians(yaw))
    y = target.y + radius * math.sin(math.radians(pitch))
    z = target.z + radius * math.cos(math.radians(pitch)) * math.sin(math.radians(yaw))
    camera.position = rl.Vector3(x, y, z)
    camera.target = target
    return pitch


def screen_to_world(mouse, camera, depth_y=0.0):
    # Cast ray from mouse into world
    ray = get_mouse_ray(mouse, camera)
    # Intersect with ground plane (y = depth_y)
    return ray_intersect_ground(ray, ground_y=depth_y)


def draw_ground_plane(color=rl.RAYWHITE):
    rl.draw_plane(rl.Vector3(0, -0.5, 0), rl.Vector2(50, 50), color)


class Sphere:
    def __init__(self, center: rl.Vector3 = None, radius: float = 0.0):
        self.center = center or rl.Vector3(0, 0, 0)
        self.radius = radius

    def add_cube(self, cube: 'Cube'):
        # Distance from current center to cube center
        dist_to_cube = rl.vector3_distance(self.center, cube.position)
        # Distance from current center to furthest corner of cube
        cube_radius = cube.size * 0.866  # sqrt(3)/2 for cube diagonal
        new_radius = dist_to_cube + cube_radius

        if new_radius > self.radius:
            # Need to expand sphere
            old_radius = self.radius

            # Calculate new radius (average of old and new)
            new_diameter = new_radius + old_radius
            self.radius = new_diameter / 2

            # Calculate how much to slide the center
            direction = rl.vector3_normalize(rl.vector3_subtract(cube.position, self.center))
            direction2 = rl.vector3_normalize(rl.vector3_subtract(rl.Vector3(cube.position.x,0.0,cube.position.z), rl.Vector3(self.center.x,0.0,self.center.z)))
            slide_distance = (new_radius - old_radius) / 2

            # Move center toward the cube
            self.center = rl.vector3_add(self.center, rl.vector3_scale(direction2, slide_distance))

    def contains_cube(self, cube: 'Cube') -> bool:
        """Check if cube is completely inside the sphere"""
        dist_to_cube = rl.vector3_distance(self.center, cube.position)
        cube_radius = cube.size * 0.866
        return dist_to_cube + cube_radius <= self.radius

    def draw(self, color: rl.Color = rl.Color(255, 0, 0, 50)):
        """Draw the sphere wireframe"""
        if self.radius > 0:
            rl.draw_sphere_wires(self.center, self.radius, 32, 32, color)

    def get_orthogonal_camera(self, old_camera: rl.Camera3D) -> rl.Camera3D:
        """Create an orthogonal camera that encompasses the entire sphere"""
        if self.radius <= 0:
            return old_camera  # Return original if no sphere

        # Get camera direction (from position to target)
        direction = rl.vector3_normalize(rl.vector3_subtract(old_camera.target, old_camera.position))

        # Flip direction so light points downward (from top to bottom)
        direction = rl.vector3_scale(direction, -1.0)

        # Position camera and target around the sphere center
        new_pos = rl.vector3_add(self.center, rl.vector3_scale(direction, self.radius))
        new_target = rl.vector3_subtract(self.center, rl.vector3_scale(direction, self.radius))

        # Fovy to encompass sphere with margin
        new_fovy = self.radius * 3.0  # 50% margin on each side

        # Create new camera
        new_camera = rl.Camera3D(
            new_pos,  # position
            new_target,  # target
            old_camera.up,  # keep same up vector
            new_fovy,  # calculated fovy
            rl.CAMERA_ORTHOGRAPHIC  # orthographic projection
        )

        return new_camera




# Apply blur to shadow map
def apply_blur_to_shadow_map_single(shadow_map, blur_amount=1.0):
    # Load blur shader
    blur_shader = rl.load_shader("shaders/blur.vs", "shaders/blur.fs")
    blur_size_loc = rl.get_shader_location(blur_shader, "blurSize")
    # Create temporary render texture
    temp_texture = rl.load_render_texture(shadow_map.texture.width, shadow_map.texture.height)

    rl.begin_texture_mode(temp_texture)
    rl.begin_shader_mode(blur_shader)
    rl.set_shader_value(blur_shader, blur_size_loc, rl.ffi.new('float *', blur_amount), rl.SHADER_UNIFORM_FLOAT)
    rl.draw_texture(shadow_map.texture, 0, 0, rl.WHITE)
    rl.end_shader_mode()
    rl.end_texture_mode()

    return temp_texture

class Scene:
    camera: rl.Camera3D
    light: rl.Camera3D
    cubes: list[Cube] = []
    is_dirty = True
    bounding_sphere: Sphere
    blur_shadow_maps:bool=True

    def __init__(self):
        target = rl.Vector3(0, 0, 0)
        self.camera = rl.Camera3D(
            rl.Vector3(7.0, 7.0, 7.0),
            target,
            rl.Vector3(0.0, 1.0, 0.0),
            45.0,
            rl.CAMERA_PERSPECTIVE
        )
        self.light = rl.Camera3D(
            rl.Vector3(15.0, 15.0, 7.0),
            rl.Vector3(-15.0, -15.0, -7.0),
            rl.Vector3(0.0, 1.0, 0.0),
            60.0,
            rl.CAMERA_ORTHOGRAPHIC
        )
        self.is_dirty = False
        self.bounding_sphere=Sphere()

    def get_collision(self, ray: rl.Ray) -> rl.RayCollision:
        collision = rl.RayCollision(
            False,
            sys.float_info.max,
            rl.Vector3(),
            rl.Vector3(),
        )
        for cube in self.cubes:
            box = cube.get_bounding_box()
            col: rl.RayCollision = rl.get_ray_collision_box(ray, box)
            if col.hit:
                model_position = rl.Vector3(
                    cube.position.x + round(col.normal.x) * cube.size,
                    cube.position.y + round(col.normal.y) * cube.size,
                    cube.position.z + round(col.normal.z) * cube.size,
                )
                if col.distance < collision.distance:
                    collision = rl.RayCollision(
                        True,
                        col.distance,
                        model_position,
                        col.normal
                    )
        return collision

    def zoom(self, wheel):
        if wheel != 0:
            # Direction from target to camera
            wheel_direction = rl.vector3_normalize(rl.vector3_subtract(self.camera.position, self.camera.target))
            # Slide position along that vector
            self.camera.position = rl.vector3_add(self.camera.position, rl.vector3_scale(wheel_direction, -wheel))
            # Prevent crossing target (keep a min distance)
            offset = rl.vector3_subtract(self.camera.position, self.camera.target)
            dist2 = rl.vector3_length(offset)
            if dist2 < 1.0:  # clamp
                self.camera.position = rl.vector3_add(self.camera.target, rl.vector3_scale(wheel_direction, 1.0))

    def pan(self, last_mouse, mouse):
        prev_world = screen_to_world(last_mouse, self.camera, depth_y=0.0)
        curr_world = screen_to_world(mouse, self.camera, depth_y=0.0)

        if prev_world and curr_world:
            move = rl.vector3_subtract(prev_world, curr_world)
            self.camera.position = rl.vector3_add(self.camera.position, move)
            self.camera.target = rl.vector3_add(self.camera.target, move)

    def render(self):
        draw_ground_plane()
        for cube in self.cubes:
            cube.draw_body()
            cube.draw_frame(rl.GRAY)

    def render_alpha(self, alpha=0.5):
        # draw_ground_plane()
        for cube in self.cubes:
            r, g, b, a = (255, 255, 255, 255)
            try:
                r, g, b, a = (cube.color.r, cube.color.g, cube.color.b, cube.color.a)
            except Exception as ee:
                try:
                    r, g, b, a = cube.color
                except Exception as ee:
                    pass
            cl = rl.Color(r, g, b, int(a * alpha))
            cube.draw_body(cl)

    def render_depth_map(self, shadow_map: rl.RenderTexture, depth_shader: rl.Shader) -> rl.RenderTexture:
        # 1) DEPTH PASS (render from light view into shadow map)
        print("# 1) DEPTH PASS (render from light view into shadow map)", flush=True)
        rl.begin_texture_mode(shadow_map)
        rl.clear_background(rl.WHITE)
        rl.begin_mode_3d(self.light)  # <- render from the light's POV
        # rl.begin_shader_mode(depth_shader)

        draw_ground_plane(rl.WHITE)
        for cube in self.cubes:
            cube.draw_body()
        draw_grid(rl.Vector3(0, -0.45, 0), rl.Vector3(0, 1, 0), rl.Vector2(100, 100), rl.Vector2(100, 100),
                  rl.Color(127, 127, 127, 255))
        rl.draw_line_3d(self.light.position, self.light.target, rl.RED)

        # rl.end_shader_mode()
        rl.end_mode_3d()
        rl.end_texture_mode()

        # After rendering depth map, blur it
        if self.blur_shadow_maps:
            return apply_blur_to_shadow_map_single(shadow_map,0.5)
        return shadow_map

    def blur_shadow_map(self, shadow_map: rl.RenderTexture) -> rl.RenderTexture:
        # Get image and apply Gaussian blur
        image = rl.load_image_from_texture(shadow_map.texture)
        rl.image_blur_gaussian(image, 1)  # 3-pixel blur radius

        # Update the shadow map texture
        rl.update_texture(shadow_map.texture, rl.load_image_colors(image))
        rl.unload_image(image)

        return shadow_map

    def render_shadow_map(self, shadow_map, shadow_shader, loc_light_viewproj, loc_light_dir, loc_shadow_map):
        aperture_size = self.light.fovy / 2
        # 2) MAIN PASS (render scene with shadows)
        print("# 2) MAIN PASS (render scene with shadows)", flush=True)
        rl.begin_drawing()
        rl.clear_background(rl.RAYWHITE)
        rl.begin_mode_3d(self.camera)
        rl.begin_shader_mode(shadow_shader)

        # Build light projection * view matrix
        print("# Build light projection * view matrix", flush=True)
        # Build orthographic matrix:
        light_projection = rl.matrix_ortho(-aperture_size, aperture_size, -aperture_size, aperture_size, 1, 100)
        # light_projection = rl.matrix_ortho(-30.0, 30.0, -30.0, 30.0, 1, 50.0)
        light_view = rl.matrix_look_at(self.light.position, self.light.target, self.light.up)
        light_matrix = rl.matrix_multiply(light_view, light_projection)
        # light_matrix = rl.matrix_multiply(light_projection, light_view)

        # Upload uniforms
        print("# Upload uniforms", flush=True)
        rl.set_shader_value_matrix(shadow_shader, loc_light_viewproj, light_matrix)

        # Normalized light direction
        print("# Normalized light direction", flush=True)
        ld = [
            self.light.target.x - self.light.position.x,  # 0 - 6 = -6
            self.light.target.y - self.light.position.y,  # 0 - 6 = -6
            self.light.target.z - self.light.position.z  # 0 - 6 = -6
        ]
        length = math.sqrt(sum(c * c for c in ld))
        light_dir = rl.Vector3(ld[0] / length, ld[1] / length, ld[2] / length)
        rl.set_shader_value(shadow_shader, loc_light_dir, light_dir, rl.SHADER_UNIFORM_VEC3)

        # Shadow map sampler
        print("# Shadow map sampler", flush=True)
        rl.set_shader_value_texture(shadow_shader, loc_shadow_map, shadow_map.texture)

        # Draw scene cubes with shadows
        print("# Draw scene cubes with shadows", flush=True)

        draw_ground_plane()
        for cube in self.cubes:
            # Force immediate drawing - disable batching
            rl.rl_draw_render_batch_active()  # Force current batch to render
            cube.draw_body()
            cube.draw_frame(rl.GRAY)

        rl.end_shader_mode()
        rl.draw_line_3d(self.light.position, self.light.target, rl.RED)
        self.render_alpha(0.3)
        self.bounding_sphere.draw()
        rl.end_mode_3d()

    def append_cube(self, v: rl.Vector3,color=rl.BLUE):
        for cube in self.cubes:
            if rl.vector3_distance_sqr(cube.position, v) < 0.25:
                return
        new_cube=Cube(v, color)
        self.cubes.append(new_cube)
        self.bounding_sphere.add_cube(new_cube)
        self.light = self.bounding_sphere.get_orthogonal_camera(self.light)

    def remove_cube(self, v: rl.Vector3):
        new_cubes: list[Cube] = []
        for cube in self.cubes:
            if rl.vector3_distance_sqr(cube.position, v) < 0.25:
                continue
            new_cubes.append(cube)
        self.cubes = new_cubes


def main():
    rl.gui_set_style(0, 16, 24)
    cube_size = 1.0
    print("# Camera spherical coords", flush=True)
    yaw = 45.0  # left/right rotation
    pitch = 30.0  # up/down rotation
    radius = 10.0

    print("# Enable window resizing before opening window", flush=True)
    rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_RESIZABLE)
    rl.init_window(1200, 1024, "Minecraft-like Block Placement")
    rl.set_target_fps(60)
    font = rl.load_font("font/JetBrainsMono-2.304/fonts/ttf/JetBrainsMono-Medium.ttf")
    rl.gui_set_font(font)

    # Shadow render target
    print("# Shadow render target", flush=True)
    shadow_size = 1024
    shadow_map = rl.load_render_texture(shadow_size, shadow_size)

    # Shaders
    print("# Shaders", flush=True)
    depth_shader = rl.load_shader("shaders/depth.vs", "shaders/depth.fs")
    shadow_shader = rl.load_shader("shaders/shadow.vs", "shaders/shadow.fs")

    # Get shader locations
    print("# Get shader locations", flush=True)
    loc_light_viewproj = rl.get_shader_location(shadow_shader, "lightViewProj")
    loc_light_dir = rl.get_shader_location(shadow_shader, "lightDir")
    loc_shadow_map = rl.get_shader_location(shadow_shader, "shadowMap")

    scene = Scene()
    scene.append_cube(rl.Vector3(0, 0, 0), rl.Color(rl.WHITE[0], rl.WHITE[1], rl.WHITE[2], rl.WHITE[3]))
    scene.append_cube(rl.Vector3(1, 0, 0), rl.Color(rl.RED[0], rl.RED[1], rl.RED[2], rl.RED[3]))
    scene.append_cube(rl.Vector3(0, 1, 0), rl.Color(rl.GREEN[0], rl.GREEN[1], rl.GREEN[2], rl.GREEN[3]))
    scene.append_cube(rl.Vector3(0, 0, 1), rl.Color(rl.BLUE[0], rl.BLUE[1], rl.BLUE[2], rl.BLUE[3]))
    scene.append_cube(rl.Vector3(-1, 0, 0), rl.Color(rl.RED[0], rl.RED[1], rl.RED[2], rl.RED[3]))
    scene.append_cube(rl.Vector3(0, -1, 0), rl.Color(rl.GREEN[0], rl.GREEN[1], rl.GREEN[2], rl.GREEN[3]))
    scene.append_cube(rl.Vector3(0, 0, -1), rl.Color(rl.BLUE[0], rl.BLUE[1], rl.BLUE[2], rl.BLUE[3]))

    last_mouse = rl.get_mouse_position()
    last_wheel = rl.get_mouse_wheel_move()
    km_flags = KMFlags()
    first_time = True
    lsz = 30.0
    lsz_result = 0.01
    lsz_ptr = rl.ffi.new("float *", 30.0)

    while not rl.window_should_close():
        # Camera control
        mouse: rl.Vector2 = rl.get_mouse_position()
        wheel: float = rl.get_mouse_wheel_move()
        km_flags.update()

        # Camera orbit (mouse wheel)
        if km_flags.flags() == 0x400:
            dx = mouse.x - last_mouse.x
            dy = mouse.y - last_mouse.y
            yaw += dx * 0.5
            pitch += dy * 0.5

        # Camera zoom (mouse wheel)
        scene.zoom(rl.get_mouse_wheel_move())

        # Panning (Shift + RMB drag)
        if km_flags.flags() == 0xC00:
            scene.pan(last_mouse, mouse)

        scene.is_dirty = (rl.vector2_distance(last_mouse, mouse) > 1) or (abs(wheel - last_wheel) > 0.1)

        last_mouse = mouse
        last_wheel = wheel
        pitch = update_camera_from_angles(
            scene.camera,
            yaw,
            pitch,
            rl.vector3_length(rl.vector3_subtract(scene.camera.position, scene.camera.target)),
            scene.camera.target
        )

        # model mouse cursor positioning

        ray = get_mouse_ray(mouse, scene.camera)
        model_collision = scene.get_collision(ray)

        if not model_collision.hit:
            model_position = ray_intersect_ground(ray, ground_y=0.0)
            if model_position:
                model_normal = rl.Vector3(0, 1, 0)
                model_collision = rl.RayCollision(
                    True,
                    rl.vector3_distance(model_position, scene.camera.position),
                    model_position,
                    model_normal,
                )
            else:
                model_collision = rl.RayCollision(False, 0, rl.Vector3(), rl.Vector3())

        # Block placement
        if (km_flags.flags() & 0x100) > 0 and model_collision.hit:
            p = model_collision.point
            x, y, z = snap_to_grid_3d(p.x, p.y, p.z, cube_size)
            if km_flags.flags() == 0x100:
                scene.append_cube(rl.Vector3(x, y, z))
            elif km_flags.flags() == 0x2100:
                scene.remove_cube(rl.Vector3(x, y, z))
            scene.is_dirty = True

        # Render
        rl.begin_drawing()
        RENDER = "SHADOWMAP"  # BASIC,SHADOWMAP
        if (scene.is_dirty or first_time) and RENDER == "BASIC":
            print("# Render BASIC", flush=True)
            rl.clear_background(rl.RAYWHITE)
            rl.begin_mode_3d(scene.camera)

            scene.render()
            rl.end_mode_3d()
            scene.is_dirty = False
        elif (scene.is_dirty or first_time) and RENDER == "SHADOWMAP":
            print("# Render SHADOWMAP", flush=True)
            shadow_map = scene.render_depth_map(shadow_map, depth_shader)
            scene.render_shadow_map(shadow_map, shadow_shader, loc_light_viewproj, loc_light_dir, loc_shadow_map)
            if True:
                rl.draw_texture_ex(shadow_map.texture, rl.Vector2(10, 10), 0, .5, rl.Color(225, 225, 225, 160))

        if scene.is_dirty:

            rl.begin_mode_3d(scene.camera)

            draw_grid(rl.Vector3(0, -0.5, 0), rl.Vector3(0, 1, 0), rl.Vector2(100, 100), rl.Vector2(100, 100),
                      rl.Color(127, 127, 127, 255))
            if model_collision.hit:
                n = model_collision.normal
                p = model_collision.point
                i_end = rl.vector3_add(p, n)
                i_color = rl.RED if n.x == 1 else rl.GREEN if n.y == 1 else rl.BLUE if n.z == 1 else rl.MAGENTA
                rl.draw_line_3d(p, i_end, i_color)
            rl.end_mode_3d()

            rl.draw_text_ex(font, f"dirty:{scene.is_dirty}, cubes: {len(scene.cubes)}",
                            rl.Vector2(10, 600), 20, 1,
                            rl.DARKGRAY)
            rl.draw_text_ex(font, km_flags.status(), rl.Vector2(10, 580), 20, 1, rl.DARKGRAY)

            # In your drawing loop, after rl.begin_drawing():
            rl.gui_panel(rl.Rectangle(600, 20, 300, 80), "Light size")

            # # Slider
            # rl.gui_slider(
            #     rl.Rectangle(620, 50, 220, 20),  # x, y, width, height
            #     "0",  # left label
            #     f"100",  # right label
            #     lsz_ptr,  # current value
            #     15.0,  # min
            #     100.0  # max
            # )
            # if abs(lsz_ptr[0] - lsz) > 0.1:
            #     lsz = lsz_ptr[0]
            #     scene.is_dirty = True
        scene.is_dirty = False
        rl.end_drawing()
        first_time = False

    rl.close_window()


if __name__ == "__main__":
    main()
