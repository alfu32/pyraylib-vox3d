from optparse import Option

import pyray as rl
import math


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

    def draw(self):
        sz = self.size
        rl.draw_cube(self.position, sz, sz, sz, self.color)
        rl.draw_cube_wires(self.position, sz, sz, sz, rl.GRAY)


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


class Scene:
    camera: rl.Camera3D
    light: rl.Camera3D
    cubes: list[Cube] = []
    is_dirty=True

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
            rl.Vector3(6.0, 6.0, 6.0),
            target,
            rl.Vector3(0.0, 1.0, 0.0),
            45.0,
            rl.CAMERA_PERSPECTIVE
        )
        self.is_dirty=False

    def get_collision(self, ray: rl.Ray) -> rl.RayCollision:
        for cube in self.cubes:
            box = cube.get_bounding_box()
            col: rl.RayCollision = rl.get_ray_collision_box(ray, box)
            if col.hit:
                model_position = rl.Vector3(
                    cube.position.x + round(col.normal.x) * cube.size,
                    cube.position.y + round(col.normal.y) * cube.size,
                    cube.position.z + round(col.normal.z) * cube.size,
                )
                return rl.RayCollision(
                    True,
                    col.distance,
                    model_position,
                    col.normal
                )
        return rl.RayCollision(
            False,
            0,
            rl.Vector3(),
            rl.Vector3(),
        )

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
        for cube in self.cubes:
            cube.draw()
        rl.draw_plane(rl.Vector3(0,-0.5,0),rl.Vector2(20,20),rl.RAYWHITE)

    def render_depth_map(self,shadow_map: rl.RenderTexture,depth_shader: rl.Shader) -> rl.RenderTexture:
        # 1) DEPTH PASS (render from light view into shadow map)
        print("# 1) DEPTH PASS (render from light view into shadow map)", flush=True)
        rl.begin_texture_mode(shadow_map)
        rl.clear_background(rl.WHITE)
        rl.begin_mode_3d(self.camera)  # <- render from the light's POV
        rl.begin_shader_mode(depth_shader)

        for cube in self.cubes:
            rl.draw_cube(cube.position, cube.size, cube.size, cube.size, rl.WHITE)
        rl.draw_plane(rl.Vector3(0,-0.5,0),rl.Vector2(20,20),rl.WHITE)

        rl.end_shader_mode()
        rl.end_mode_3d()
        rl.end_texture_mode()
        return shadow_map


# Projection * View matrix for light
def get_light_matrix(cam):
    mat_proj = rl.matrix_perspective(cam.fovy, 1.0, 1.0, 50.0)
    mat_view = rl.matrix_look_at(cam.position, cam.target, cam.up)
    return rl.matrix_multiply(mat_view, mat_proj)

def main():
    cube_size = 1.0
    cubes: list[Cube] = []
    print("# Camera spherical coords",flush=True)
    yaw = 45.0  # left/right rotation
    pitch = 30.0  # up/down rotation
    radius = 10.0

    print("# Enable window resizing before opening window",flush=True)
    rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_RESIZABLE)
    rl.init_window(800, 600, "Minecraft-like Block Placement")
    rl.set_target_fps(60)
    font = rl.load_font("font/JetBrainsMono-2.304/fonts/ttf/JetBrainsMono-Medium.ttf")
    rl.gui_set_font(font)

    # Shadow render target
    print("# Shadow render target",flush=True)
    shadow_size = 1024
    shadow_map = rl.load_render_texture(shadow_size, shadow_size)

    # Shaders
    print("# Shaders",flush=True)
    depth_shader = rl.load_shader("shaders/depth.vs", "shaders/depth.fs")
    shadow_shader = rl.load_shader("shaders/shadow.vs", "shaders/shadow.fs")

    # Get shader locations
    print("# Get shader locations",flush=True)
    loc_light_viewproj = rl.get_shader_location(shadow_shader, "lightViewProj")
    loc_light_dir = rl.get_shader_location(shadow_shader, "lightDir")
    loc_shadow_map = rl.get_shader_location(shadow_shader, "shadowMap")

    scene = Scene()
    scene.cubes.append(Cube(rl.Vector3(0, 0, 0), rl.WHITE))
    scene.cubes.append(Cube(rl.Vector3(1, 0, 0), rl.RED))
    scene.cubes.append(Cube(rl.Vector3(0, 1, 0), rl.GREEN))
    scene.cubes.append(Cube(rl.Vector3(0, 0, 1), rl.BLUE))
    scene.cubes.append(Cube(rl.Vector3(-1, 0, 0), rl.RED))
    scene.cubes.append(Cube(rl.Vector3(0, -1, 0), rl.GREEN))
    scene.cubes.append(Cube(rl.Vector3(0, 0, -1), rl.BLUE))

    last_mouse = rl.get_mouse_position()
    last_wheel = rl.get_mouse_wheel_move()
    km_flags = KMFlags()
    first_time=True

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

        scene.is_dirty = (rl.vector2_distance(last_mouse,mouse)>1) or (abs(wheel-last_wheel)>0.1)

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
        if km_flags.flags() == 0x100 and model_collision.hit:
            p = model_collision.point
            x, y, z = snap_to_grid_3d(p.x, p.y, p.z, cube_size)
            scene.cubes.append(Cube(rl.Vector3(x, y, z), rl.BLUE))

        # Render
        rl.begin_drawing()
        RENDER="SHADOWMAP" # BASIC,SHADOWMAP
        if (scene.is_dirty or first_time) and RENDER == "BASIC":
            print("# Render BASIC",flush=True)
            rl.clear_background(rl.RAYWHITE)
            rl.begin_mode_3d(scene.camera)
            rl.draw_grid(20, 1.0)

            scene.render()

            if model_collision.hit:
                n = model_collision.normal
                p = model_collision.point
                i_end = rl.vector3_add(p, n)
                i_color = rl.RED if n.x == 1 else rl.GREEN if n.y == 1 else rl.BLUE if n.z == 1 else rl.MAGENTA
                rl.draw_line_3d(p, i_end, i_color)
            rl.end_mode_3d()
            scene.is_dirty = False
        elif (scene.is_dirty or first_time) and RENDER == "SHADOWMAP":
            print("# Render SHADOWMAP",flush=True)
            shadow_map=scene.render_depth_map(shadow_map,depth_shader)

            # 2) MAIN PASS (render scene with shadows)
            print("# 2) MAIN PASS (render scene with shadows)",flush=True)
            rl.begin_drawing()
            rl.clear_background(rl.RAYWHITE)
            rl.begin_mode_3d(scene.camera)
            rl.begin_shader_mode(shadow_shader)

            # Build light projection * view matrix
            print("# Build light projection * view matrix",flush=True)
            mat_proj = rl.matrix_perspective(scene.light.fovy, 1.0, 1.0, 50.0)
            mat_view = rl.matrix_look_at(scene.light.position, scene.light.target, scene.light.up)
            light_matrix = rl.matrix_multiply(mat_proj, mat_view)

            # Upload uniforms
            print("# Upload uniforms",flush=True)
            rl.set_shader_value_matrix(shadow_shader, loc_light_viewproj, light_matrix)

            # Normalized light direction
            print("# Normalized light direction",flush=True)
            ld = [
                scene.light.target.x - scene.light.position.x,  # 0 - 6 = -6
                scene.light.target.y - scene.light.position.y,  # 0 - 6 = -6
                scene.light.target.z - scene.light.position.z  # 0 - 6 = -6
            ]
            length = math.sqrt(sum(c * c for c in ld))
            light_dir = rl.Vector3(ld[0] / length, ld[1] / length, ld[2] / length)
            rl.set_shader_value(shadow_shader, loc_light_dir, light_dir, rl.SHADER_UNIFORM_VEC3)

            # Shadow map sampler
            print("# Shadow map sampler",flush=True)
            rl.set_shader_value_texture(shadow_shader, loc_shadow_map, shadow_map.texture)

            # Draw scene cubes with shadows
            print("# Draw scene cubes with shadows",flush=True)
            for cube in scene.cubes:
                rl.draw_cube(cube.position, cube.size, cube.size, cube.size, cube.color)
            rl.draw_plane(rl.Vector3(0,-0.5,0),rl.Vector2(20,20),rl.RAYWHITE)

            rl.end_shader_mode()
            rl.end_mode_3d()
            scene.is_dirty = False

        rl.draw_text_ex(font, f"dirty:{scene.is_dirty}", rl.Vector2(10, 10), 20, 1,
                        rl.DARKGRAY)
        rl.draw_text_ex(font, km_flags.status(), rl.Vector2(10, 580), 20, 1, rl.DARKGRAY)
        rl.end_drawing()
        first_time = False

    rl.close_window()


if __name__ == "__main__":
    main()
