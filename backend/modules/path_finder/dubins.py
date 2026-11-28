
import math
import numpy as np
from enum import Enum


class TurnType(Enum):
    LSL = 1
    LSR = 2
    RSL = 3
    RSR = 4
    RLR = 5
    LRL = 6


class Waypoint:

    def __init__(self, x, y, psi):
        self.x = float(x)
        self.y = float(y)
        self.psi = float(psi)

    def __str__(self):
        return (
            f"x: {self.x}, y: {self.y}, psi: {self.psi}"
        )

    def __getitem__(self, index):
        return (self.x, self.y, self.psi)[index]

    def __iter__(self):
        return iter((self.x, self.y, self.psi))


class Param:

    def __init__(self, p_init, seg_final, turn_radius):
        self.p_init = p_init
        self.seg_final = seg_final
        self.turn_radius = turn_radius
        self.type = None


class Trajectory:

    def __init__(self, x, y):
        self.x = x
        self.y = y


# --------------------------------------------------
# Angle helpers
# --------------------------------------------------

def wrapTo360(angle):
    angle = angle % 360

    if angle == 0:
        return 360

    return angle


def wrapTo180(angle):
    if angle < -180 or angle > 180:
        angle = wrapTo360(angle + 180) - 180

    return angle


def headingToStandard(hdg):
    """
    Convert NED heading (degrees clockwise from North)
    into mathematical heading (degrees counterclockwise
    from East).
    """

    return wrapTo360(90 - wrapTo180(hdg))


# --------------------------------------------------
# Dubins path calculation
# --------------------------------------------------

def calcDubinsPath(wpt1, wpt2, vel, phi_lim):

    if vel <= 0:
        raise ValueError("Aircraft velocity must be positive.")

    if phi_lim <= 0 or phi_lim >= 90:
        raise ValueError("Bank angle must be between 0 and 90 degrees.")

    param = Param(wpt1, [0, 0, 0], 0)

    psi1 = math.radians(headingToStandard(wpt1.psi))
    psi2 = math.radians(headingToStandard(wpt2.psi))

    param.turn_radius = (
        vel * vel
    ) / (
        9.8 * math.tan(math.radians(phi_lim))
    )

    if not math.isfinite(param.turn_radius) or param.turn_radius <= 0:
        raise ValueError("Invalid Dubins turn radius.")

    dx = wpt2.x - wpt1.x
    dy = wpt2.y - wpt1.y

    D = math.hypot(dx, dy)

    if D < 1e-9:
        D = 1e-9

    d = D / param.turn_radius

    theta = math.atan2(dy, dx) % (2 * math.pi)

    alpha = (psi1 - theta) % (2 * math.pi)
    beta = (psi2 - theta) % (2 * math.pi)

    path_functions = [
        dubinsLSL,
        dubinsLSR,
        dubinsRSL,
        dubinsRSR,
        dubinsRLR,
        dubinsLRL,
    ]

    best_word = None
    best_cost = float("inf")
    best_segments = None

    for index, function in enumerate(path_functions):

        t, p, q = function(alpha, beta, d)

        # Ignore invalid candidate paths.
        if t < 0 or p < 0 or q < 0:
            continue

        if not all(math.isfinite(v) for v in (t, p, q)):
            continue

        cost = t + p + q

        if cost < best_cost:
            best_cost = cost
            best_word = index + 1
            best_segments = [t, p, q]

    if best_word is None:
        print("[DUBINS] No valid path found.")
        return None

    param.seg_final = best_segments
    param.type = TurnType(best_word)

    print(
        f"[DUBINS] Selected path: {param.type.name}, "
        f"segments={param.seg_final}, "
        f"radius={param.turn_radius:.2f} m"
    )

    return param


# --------------------------------------------------
# Six Dubins path calculations
# --------------------------------------------------

def dubinsLSL(alpha, beta, d):

    tmp0 = d + math.sin(alpha) - math.sin(beta)

    tmp1 = math.atan2(
        math.cos(beta) - math.cos(alpha),
        tmp0,
    )

    p_squared = (
        2 + d * d
        - 2 * math.cos(alpha - beta)
        + 2 * d * (math.sin(alpha) - math.sin(beta))
    )

    if p_squared < 0:
        return -1, -1, -1

    t = (tmp1 - alpha) % (2 * math.pi)
    p = math.sqrt(p_squared)
    q = (beta - tmp1) % (2 * math.pi)

    return t, p, q


def dubinsRSR(alpha, beta, d):

    tmp0 = d - math.sin(alpha) + math.sin(beta)

    tmp1 = math.atan2(
        math.cos(alpha) - math.cos(beta),
        tmp0,
    )

    p_squared = (
        2 + d * d
        - 2 * math.cos(alpha - beta)
        + 2 * d * (math.sin(beta) - math.sin(alpha))
    )

    if p_squared < 0:
        return -1, -1, -1

    t = (alpha - tmp1) % (2 * math.pi)
    p = math.sqrt(p_squared)
    q = (-beta + tmp1) % (2 * math.pi)

    return t, p, q


def dubinsRSL(alpha, beta, d):

    tmp0 = d - math.sin(alpha) - math.sin(beta)

    p_squared = (
        -2 + d * d
        + 2 * math.cos(alpha - beta)
        - 2 * d * (math.sin(alpha) + math.sin(beta))
    )

    if p_squared < 0:
        return -1, -1, -1

    p = math.sqrt(p_squared)

    tmp2 = (
        math.atan2(
            math.cos(alpha) + math.cos(beta),
            tmp0,
        )
        - math.atan2(2, p)
    )

    t = (alpha - tmp2) % (2 * math.pi)
    q = (beta - tmp2) % (2 * math.pi)

    return t, p, q


def dubinsLSR(alpha, beta, d):

    tmp0 = d + math.sin(alpha) + math.sin(beta)

    p_squared = (
        -2 + d * d
        + 2 * math.cos(alpha - beta)
        + 2 * d * (math.sin(alpha) + math.sin(beta))
    )

    if p_squared < 0:
        return -1, -1, -1

    p = math.sqrt(p_squared)

    tmp2 = (
        math.atan2(
            -math.cos(alpha) - math.cos(beta),
            tmp0,
        )
        - math.atan2(-2, p)
    )

    t = (tmp2 - alpha) % (2 * math.pi)
    q = (tmp2 - beta) % (2 * math.pi)

    return t, p, q


def dubinsRLR(alpha, beta, d):

    tmp_rlr = (
        6 - d * d
        + 2 * math.cos(alpha - beta)
        + 2 * d * (math.sin(alpha) - math.sin(beta))
    ) / 8

    if abs(tmp_rlr) > 1:
        return -1, -1, -1

    p = (2 * math.pi - math.acos(tmp_rlr)) % (2 * math.pi)

    t = (
        alpha
        - math.atan2(
            math.cos(alpha) - math.cos(beta),
            d - math.sin(alpha) + math.sin(beta),
        )
        + p / 2
    ) % (2 * math.pi)

    q = (
        alpha - beta - t + p
    ) % (2 * math.pi)

    return t, p, q


def dubinsLRL(alpha, beta, d):

    tmp_lrl = (
        6 - d * d
        + 2 * math.cos(alpha - beta)
        + 2 * d * (-math.sin(alpha) + math.sin(beta))
    ) / 8

    if abs(tmp_lrl) > 1:
        return -1, -1, -1

    p = (2 * math.pi - math.acos(tmp_lrl)) % (2 * math.pi)

    t = (
        -alpha
        - math.atan2(
            math.cos(alpha) - math.cos(beta),
            d + math.sin(alpha) - math.sin(beta),
        )
        + p / 2
    ) % (2 * math.pi)

    q = (
        beta - alpha - t + p
    ) % (2 * math.pi)

    return t, p, q


# --------------------------------------------------
# Trajectory generation
# --------------------------------------------------

def dubins_traj(param, step):
    """
    Generate the complete Dubins trajectory.

    step is the distance between consecutive samples,
    expressed in metres.

    Returns an Nx3 NumPy array:
        [x, y, heading]
    """

    if param is None:
        raise ValueError("Cannot generate trajectory: param is None.")

    if step <= 0:
        raise ValueError("Trajectory step must be positive.")

    if param.type is None:
        raise ValueError("Dubins path type has not been calculated.")

    t, p, q = param.seg_final

    if not all(math.isfinite(v) and v >= 0 for v in (t, p, q)):
        raise ValueError(f"Invalid Dubins segments: {param.seg_final}")

    total_length = (t + p + q) * param.turn_radius

    if not math.isfinite(total_length) or total_length <= 0:
        raise ValueError(f"Invalid total path length: {total_length}")

    # IMPORTANT:
    # Generate distances in metres, not a sample count.
    distances = np.arange(
        0.0,
        total_length,
        float(step),
        dtype=float,
    )

    # Always include the exact final path distance.
    if len(distances) == 0:
        distances = np.array([0.0], dtype=float)

    if not math.isclose(
        distances[-1],
        total_length,
        rel_tol=1e-10,
        abs_tol=1e-8,
    ):
        distances = np.append(distances, total_length)

    path = np.empty((len(distances), 3), dtype=float)

    for i, distance in enumerate(distances):

        point = dubins_path(param, float(distance))

        if not np.all(np.isfinite(point)):
            raise ValueError(
                f"Invalid generated Dubins point #{i}: {point}"
            )

        path[i] = point

    # Verify that the trajectory begins at the initial waypoint.
    start_error = math.hypot(
        path[0, 0] - param.p_init.x,
        path[0, 1] - param.p_init.y,
    )

    if start_error > 0.01:
        raise ValueError(
            f"Dubins trajectory start error: {start_error:.3f} m"
        )

    return path


# --------------------------------------------------
# Generate one point along the Dubins path
# --------------------------------------------------

def dubins_path(param, distance):

    tprime = distance / param.turn_radius

    p_init = np.array([
        0.0,
        0.0,
        math.radians(headingToStandard(param.p_init.psi)),
    ])

    L_SEG = 1
    S_SEG = 2
    R_SEG = 3

    DIRDATA = np.array([
        [L_SEG, S_SEG, L_SEG],
        [L_SEG, S_SEG, R_SEG],
        [R_SEG, S_SEG, L_SEG],
        [R_SEG, S_SEG, R_SEG],
        [R_SEG, L_SEG, R_SEG],
        [L_SEG, R_SEG, L_SEG],
    ])

    types = DIRDATA[param.type.value - 1]

    param1, param2, param3 = param.seg_final

    mid_pt1 = dubins_segment(
        param1,
        p_init,
        types[0],
    )

    mid_pt2 = dubins_segment(
        param2,
        mid_pt1,
        types[1],
    )

    if tprime < param1:

        end_pt = dubins_segment(
            tprime,
            p_init,
            types[0],
        )

    elif tprime < param1 + param2:

        end_pt = dubins_segment(
            tprime - param1,
            mid_pt1,
            types[1],
        )

    else:

        end_pt = dubins_segment(
            tprime - param1 - param2,
            mid_pt2,
            types[2],
        )

    # Convert normalized coordinates back into UTM metres.
    end_pt[0] = (
        end_pt[0] * param.turn_radius
        + param.p_init.x
    )

    end_pt[1] = (
        end_pt[1] * param.turn_radius
        + param.p_init.y
    )

    end_pt[2] = end_pt[2] % (2 * math.pi)

    return end_pt


# --------------------------------------------------
# Individual Dubins segment
# --------------------------------------------------

def dubins_segment(seg_param, seg_init, seg_type):

    L_SEG = 1
    S_SEG = 2
    R_SEG = 3

    seg_end = np.zeros(3, dtype=float)

    if seg_type == L_SEG:

        seg_end[0] = (
            seg_init[0]
            + math.sin(seg_init[2] + seg_param)
            - math.sin(seg_init[2])
        )

        seg_end[1] = (
            seg_init[1]
            - math.cos(seg_init[2] + seg_param)
            + math.cos(seg_init[2])
        )

        seg_end[2] = seg_init[2] + seg_param

    elif seg_type == R_SEG:

        seg_end[0] = (
            seg_init[0]
            - math.sin(seg_init[2] - seg_param)
            + math.sin(seg_init[2])
        )

        seg_end[1] = (
            seg_init[1]
            + math.cos(seg_init[2] - seg_param)
            - math.cos(seg_init[2])
        )

        seg_end[2] = seg_init[2] - seg_param

    elif seg_type == S_SEG:

        seg_end[0] = (
            seg_init[0]
            + math.cos(seg_init[2]) * seg_param
        )

        seg_end[1] = (
            seg_init[1]
            + math.sin(seg_init[2]) * seg_param
        )

        seg_end[2] = seg_init[2]

    else:
        raise ValueError(f"Unknown Dubins segment type: {seg_type}")

    return seg_end


# --------------------------------------------------
# Standalone test
# --------------------------------------------------

def main():

    import matplotlib.pyplot as plt

    pt1 = Waypoint(0, 0, 0)
    pt2 = Waypoint(6000, 7000, 260)

    param = calcDubinsPath(
        pt1,
        pt2,
        90,
        20,
    )

    if param is None:
        print("No valid Dubins path.")
        return

    path = dubins_traj(param, 20)

    print("Path type:", param.type)
    print("Total points:", len(path))
    print("Start:", path[0])
    print("End:", path[-1])
    print("Target:", pt2.x, pt2.y)

    endpoint_error = math.hypot(
        path[-1, 0] - pt2.x,
        path[-1, 1] - pt2.y,
    )

    print(f"Endpoint error: {endpoint_error:.6f} metres")

    plt.plot(pt1.x, pt1.y, "kx", label="Start")
    plt.plot(pt2.x, pt2.y, "rx", label="Target")
    plt.plot(path[:, 0], path[:, 1], "b-", label="Dubins path")

    plt.grid(True)
    plt.axis("equal")
    plt.legend()
    plt.title("Dubins Trajectory")
    plt.xlabel("UTM X (m)")
    plt.ylabel("UTM Y (m)")
    plt.show()


if __name__ == "__main__":
    main()
