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
        sz=self.size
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


def snap_to_grid(x: float, size: float=1) -> float:
    if x < 0:
        return round(x / size) * size
    else:
        return round(x / size) * size


# Snap helper
def snap_to_grid_3d(x: float, y: float, z: float, size: float=1) -> tuple[float,float,float]:
    return (snap_to_grid(x, size),
            snap_to_grid(y, size),
            snap_to_grid(z, size))


def get_mouse_ray(mouse_pos: rl.Vector2, camera:rl.Camera3D) -> rl.Ray:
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


def ray_intersect_ground(ray:rl.Ray, ground_y:float=0.0) -> rl.Vector3:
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


def update_camera_from_angles(camera: rl.Camera3D, yaw:float, pitch:float, radius:float, target:rl.Vector3):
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
    ray = rl.get_mouse_ray(mouse, camera)
    # Intersect with ground plane (y = depth_y)
    return ray_intersect_ground(ray, ground_y=depth_y)

def main():
    cube_size = 1.0
    cubes: list[Cube] = []
    # Camera spherical coords
    yaw = 45.0  # left/right rotation
    pitch = 30.0  # up/down rotation
    radius = 10.0
    target = rl.Vector3(0, 0, 0)

    # Enable window resizing before opening window
    rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_RESIZABLE)
    rl.init_window(800, 600, "Minecraft-like Block Placement")
    rl.set_target_fps(60)

    camera = rl.Camera3D(
        rl.Vector3(6.0, 6.0, 6.0),
        target,
        rl.Vector3(0.0, 1.0, 0.0),
        45.0,
        rl.CAMERA_PERSPECTIVE
    )

    last_mouse = rl.get_mouse_position()
    km_flags = KMFlags()

    while not rl.window_should_close():
        # Camera control
        mouse:rl.Vector2 = rl.get_mouse_position()
        km_flags.update()

        # Camera orbit (mouse wheel)
        if km_flags.flags() == 0x400:
            dx = mouse.x - last_mouse.x
            dy = mouse.y - last_mouse.y
            yaw += dx * 0.5
            pitch += dy * 0.5

        # Camera zoom (mouse wheel)
        wheel:float = rl.get_mouse_wheel_move()
        if wheel != 0:
            # Direction from target to camera
            wheel_direction = rl.vector3_normalize(rl.vector3_subtract(camera.position, target))
            # Slide position along that vector
            camera.position = rl.vector3_add(camera.position, rl.vector3_scale(wheel_direction, -wheel))
            # Prevent crossing target (keep a min distance)
            offset = rl.vector3_subtract(camera.position, target)
            dist2 = rl.vector3_length(offset)
            if dist2 < 1.0:  # clamp
                camera.position = rl.vector3_add(target, rl.vector3_scale(wheel_direction, 1.0))

        # Panning (Shift + RMB drag)
        if km_flags.flags() == 0xC00:
            dx = mouse.x - last_mouse.x
            dy = mouse.y - last_mouse.y

            # Camera basis
            forward = rl.vector3_normalize(rl.vector3_subtract(camera.target, camera.position))
            right = rl.vector3_normalize(rl.vector3_cross_product(forward, camera.up))
            up = rl.vector3_cross_product(right, forward)

            pan_speed = 0.002 * radius
            move = rl.vector3_add(
                rl.vector3_scale(right, -dx * pan_speed),
                rl.vector3_scale(up, dy * pan_speed)
            )

            camera.position = rl.vector3_add(camera.position, move)
            target = rl.vector3_add(target, move)  # shift target too

        last_mouse = mouse
        offset = rl.vector3_subtract(camera.position, target)
        radius = rl.vector3_length(offset)
        pitch = update_camera_from_angles(camera, yaw, pitch, radius, target)

        # model mouse cursor positioning

        ray = get_mouse_ray(mouse, camera)
        model_position = None
        model_normal = None
        for cube in cubes:
            box =cube.get_bounding_box()
            col = rl.get_ray_collision_box(ray, box)
            if col.hit:
                model_position = rl.Vector3(
                    cube.position.x + round(col.normal.x) * cube.size,
                    cube.position.y + round(col.normal.y) * cube.size,
                    cube.position.z + round(col.normal.z) * cube.size,
                )
                model_normal = col.normal
                break

        if model_position is None:
            model_position = ray_intersect_ground(ray, ground_y=0.0)
            model_normal = rl.Vector3(0, 1, 0)

        # Block placement
        if km_flags.flags() == 0x100 and model_position is not None:
            x, y, z = snap_to_grid_3d(
                model_position.x,
                model_position.y,
                model_position.z,
                cube_size
            )
            cubes.append(Cube(rl.Vector3(x, y, z), rl.BLUE))

        # Render
        rl.begin_drawing()
        rl.clear_background(rl.RAYWHITE)
        rl.begin_mode_3d(camera)

        rl.draw_grid(20, 1.0)
        for cube in cubes:
            cube.draw()
        if model_position is not None and model_normal is not None:
            indicator_end_pos = rl.vector3_add(model_position, model_normal)
            indicator_color = rl.RED if model_normal.x == 1 else rl.GREEN if model_normal.y == 1 else rl.BLUE if model_normal.z == 1 else rl.MAGENTA
            rl.draw_line_3d(model_position, indicator_end_pos, indicator_color)

        rl.end_mode_3d()
        rl.draw_text("Drag left mouse to rotate camera, right-click to place cubes", 10, 10, 20, rl.DARKGRAY)
        rl.draw_text(km_flags.status(), 10, 580, 20, rl.DARKGRAY)
        rl.end_drawing()

    rl.close_window()


if __name__ == "__main__":
    main()
