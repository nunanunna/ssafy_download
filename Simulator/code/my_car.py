from DrivingInterface.drive_controller import DrivingController
import math


# =========================
# Tuning constants
# =========================

# This version intentionally drives the center line only.
# Obstacle avoidance and racing-line offsets are disabled until center driving
# finishes reliably.
CENTER_TARGET_MIDDLE = 0.0

# Minimal obstacle avoidance. Racing line stays disabled; this target only
# changes when a forward obstacle blocks the center path.
AVOIDANCE_ENABLED = True
AVOID_SCAN_DIST = 70.0
AVOID_OVERLAP_WIDTH = 3.0
AVOID_LANE_RATIO = 0.45

# Lookahead: each track_forward_angles index is about 10 m.
LOOKAHEAD_MIN_IDX = 3
LOOKAHEAD_MAX_IDX = 12
CORNER_MIN_SAMPLES = 5
CORNER_MAX_SAMPLES = 18

# Steering gains. Larger values make steering calmer.
ANGLE_GAIN_LOW = 50.0
ANGLE_GAIN_HIGH = 110.0
MIDDLE_GAIN_LOW = 5.0
MIDDLE_GAIN_HIGH = 15.0
STEER_SMOOTH_LOW = 0.18
STEER_SMOOTH_HIGH = 0.1

# Speed targets. High speed settings.
STRAIGHT_SPEED = 150.0
LIGHT_CORNER_SPEED = 135.0
MILD_CORNER_SPEED = 120.0
MEDIUM_CORNER_SPEED = 105.0
HARD_CORNER_SPEED = 90.0
MAX_SPEED = 160.0

# Safety and recovery.
EDGE_RECOVERY_RATIO = 0.72
EDGE_DANGER_RATIO = 0.90
STUCK_SPEED = 7.0
STUCK_TICKS = 25
COLLISION_REVERSE_TICKS = 12
RECOVERY_FORWARD_TICKS = 28

# Logging.
ENABLE_LOG = True
LOG_EVERY_TICKS = 1
LOG_FILE = "driving_log.csv"


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def sign(x):
    if x > 0:
        return 1.0
    if x < 0:
        return -1.0
    return 0.0


class DrivingClient(DrivingController):
    def __init__(self):
        self.is_debug = False
        self.enable_api_control = True
        super().set_enable_api_control(self.enable_api_control)

        self.prev_steering = 0.0
        self.prev_target_middle = CENTER_TARGET_MIDDLE
        self.prev_progress = 0.0
        self.stuck_count = 0
        self.is_recovering = False
        self.recovery_count = 0

        self.enable_log = ENABLE_LOG
        self.log_count = 0
        if self.enable_log:
            self._init_log()

        super().__init__()

    # -------------------------
    # Logging
    # -------------------------

    def _init_log(self):
        try:
            with open(LOG_FILE, "w") as f:
                f.write(
                    "tick,progress,speed,to_middle,moving_angle,target_angle,"
                    "target_middle,corner_strength,target_speed,steering,"
                    "throttle,brake\n"
                )
        except Exception:
            self.enable_log = False

    def _maybe_log(self, sensing_info, target_angle, target_middle, corner_strength,
                   target_speed, steering, throttle, brake):
        if not self.enable_log:
            return

        self.log_count += 1
        if self.log_count % LOG_EVERY_TICKS != 0:
            return

        try:
            with open(LOG_FILE, "a") as f:
                f.write(
                    "{},{:.2f},{:.2f},{:.2f},{:.2f},{:.2f},{:.2f},"
                    "{:.2f},{:.2f},{:.5f},{:.3f},{:.3f}\n".format(
                        self.log_count,
                        sensing_info.lap_progress,
                        sensing_info.speed,
                        sensing_info.to_middle,
                        sensing_info.moving_angle,
                        target_angle,
                        target_middle,
                        corner_strength,
                        target_speed,
                        steering,
                        throttle,
                        brake,
                    )
                )
        except Exception:
            self.enable_log = False

    # -------------------------
    # Road sensing
    # -------------------------

    def _lookahead_index(self, speed, angles_len):
        if angles_len <= 0:
            return 0
        if angles_len <= LOOKAHEAD_MIN_IDX:
            return angles_len - 1

        if speed < 60.0:
            idx = 3.0 + speed / 60.0 * 2.0
        elif speed < 120.0:
            idx = 5.0 + (speed - 60.0) / 60.0 * 4.0
        else:
            idx = 9.0 + (speed - 120.0) / 60.0 * 3.0

        return int(clamp(round(idx), LOOKAHEAD_MIN_IDX, min(LOOKAHEAD_MAX_IDX, angles_len - 1)))

    def _weighted_target_angle(self, angles, lookahead_idx):
        if not angles:
            return 0.0

        end = min(len(angles), lookahead_idx + 1)
        total = 0.0
        weight_sum = 0.0

        # Use a near-biased average. This follows the current road direction
        # without overreacting to far-away bends.
        for i in range(end):
            weight = 1.0 / (1.0 + i * 0.70)
            total += angles[i] * weight
            weight_sum += weight

        return total / weight_sum if weight_sum else 0.0

    def _corner_strength(self, angles, speed):
        if not angles:
            return 0.0

        if speed < 60.0:
            sample_count = 5.0 + (speed / 60.0) * 2.0
        else:
            sample_count = 7.0 + ((speed - 60.0) / 80.0) * 11.0

        sample_count = int(clamp(round(sample_count), CORNER_MIN_SAMPLES, CORNER_MAX_SAMPLES))
        samples = angles[:sample_count]
        if not samples:
            return 0.0

        max_abs = max(abs(angle) for angle in samples)
        avg_abs = sum(abs(angle) for angle in samples) / len(samples)
        return max(max_abs, avg_abs * 1.20)

    # -------------------------
    # Steering
    # -------------------------

    def _angle_gain(self, speed):
        scale = clamp(speed / 120.0, 0.0, 1.0)
        return ANGLE_GAIN_LOW + scale * (ANGLE_GAIN_HIGH - ANGLE_GAIN_LOW)

    def _middle_gain(self, speed):
        scale = clamp(speed / 120.0, 0.0, 1.0)
        return MIDDLE_GAIN_LOW + scale * (MIDDLE_GAIN_HIGH - MIDDLE_GAIN_LOW)

    def _smooth_limit(self, speed):
        scale = clamp(speed / 120.0, 0.0, 1.0)
        return STEER_SMOOTH_LOW + scale * (STEER_SMOOTH_HIGH - STEER_SMOOTH_LOW)

    def _max_steer(self, sensing_info):
        edge_ratio = abs(sensing_info.to_middle) / max(1.0, self.half_road_limit)
        speed = sensing_info.speed

        if edge_ratio > EDGE_DANGER_RATIO:
            return 1.0
        if edge_ratio > EDGE_RECOVERY_RATIO:
            return 0.85 if speed < 90.0 else 0.70
        if speed < 70.0:
            return 0.85
        if speed < 110.0:
            return 0.70
        return 0.55

    def _avoidance_target_middle(self, sensing_info):
        if not AVOIDANCE_ENABLED:
            self.prev_target_middle = CENTER_TARGET_MIDDLE
            return CENTER_TARGET_MIDDLE

        lane_limit = min(self.half_road_limit * AVOID_LANE_RATIO, 3.0)
        candidates = [-lane_limit, CENTER_TARGET_MIDDLE, lane_limit]

        obstacle_near = False
        for obs in sensing_info.track_forward_obstacles:
            dist = obs.get("dist", 999.0)
            if 0.0 < dist <= AVOID_SCAN_DIST:
                obstacle_near = True
                break

        if not obstacle_near:
            target = CENTER_TARGET_MIDDLE
        else:
            def lane_score(lane):
                score = abs(lane) * 0.55
                score += abs(lane - self.prev_target_middle) * 0.35

                for obs in sensing_info.track_forward_obstacles:
                    dist = obs.get("dist", 999.0)
                    if dist <= 0.0 or dist > AVOID_SCAN_DIST:
                        continue

                    gap = abs(lane - obs.get("to_middle", 0.0))
                    if gap < AVOID_OVERLAP_WIDTH:
                        urgency = (AVOID_SCAN_DIST - dist) / AVOID_SCAN_DIST
                        score += 80.0 * urgency
                        score += (AVOID_OVERLAP_WIDTH - gap) * 38.0

                return score

            target = min(candidates, key=lane_score)

        max_step = 0.35 if sensing_info.speed < 45.0 else 0.28
        target = clamp(target, self.prev_target_middle - max_step, self.prev_target_middle + max_step)
        self.prev_target_middle = target
        return target

    def _center_steering(self, sensing_info, target_angle, target_middle):
        speed = sensing_info.speed

        # Ignore unstable heading samples while the car is barely moving and
        # already near the center.
        if speed < 8.0 and abs(sensing_info.to_middle) < 1.2:
            raw = -(sensing_info.to_middle - target_middle) / max(5.0, self.half_road_limit)
        else:
            angle_error = target_angle - sensing_info.moving_angle
            middle_error = sensing_info.to_middle - target_middle

            # Pure-pursuit-like lateral angle helps center recovery without
            # creating a separate racing line.
            lookahead_m = clamp(20.0 + speed * 0.20, 24.0, 70.0)
            lateral_angle = math.degrees(math.atan2(-middle_error, lookahead_m))

            raw = angle_error / self._angle_gain(speed)
            raw += lateral_angle / 85.0
            raw -= middle_error / self._middle_gain(speed)

            # Damping reduces left-right weaving on gentle bends.
            raw -= sensing_info.moving_angle * (0.002 if speed < 80.0 else 0.008)

        # Stronger but still bounded recovery near the road edge.
        edge_ratio = sensing_info.to_middle / max(1.0, self.half_road_limit)
        if abs(edge_ratio) > EDGE_RECOVERY_RATIO:
            raw -= edge_ratio * 0.30

        smooth = self._smooth_limit(speed)
        steering = clamp(raw, self.prev_steering - smooth, self.prev_steering + smooth)
        steering = clamp(steering, -self._max_steer(sensing_info), self._max_steer(sensing_info))
        steering = clamp(steering, -1.0, 1.0)
        self.prev_steering = steering
        return steering

    # -------------------------
    # Speed control
    # -------------------------

    def _target_speed(self, sensing_info, corner_strength):
        if corner_strength >= 50.0:
            target_speed = HARD_CORNER_SPEED
        elif corner_strength >= 35.0:
            target_speed = MEDIUM_CORNER_SPEED
        elif corner_strength >= 25.0:
            target_speed = MILD_CORNER_SPEED
        elif corner_strength >= 14.0:
            target_speed = LIGHT_CORNER_SPEED
        else:
            target_speed = STRAIGHT_SPEED

        heading = abs(sensing_info.moving_angle)
        if heading > 35.0:
            target_speed = min(target_speed, 75.0)
        elif heading > 25.0:
            target_speed = min(target_speed, 100.0)
        elif heading > 15.0:
            target_speed = min(target_speed, 125.0)

        edge_ratio = abs(sensing_info.to_middle) / max(1.0, self.half_road_limit)
        if edge_ratio > EDGE_DANGER_RATIO:
            target_speed = min(target_speed, 90.0)
        elif edge_ratio > EDGE_RECOVERY_RATIO:
            target_speed = min(target_speed, 110.0)
        elif edge_ratio > 0.50:
            target_speed = min(target_speed, 130.0)

        for obs in sensing_info.track_forward_obstacles:
            dist = obs.get("dist", 999.0)
            lateral_gap = abs(obs.get("to_middle", 0.0) - sensing_info.to_middle)
            if 0.0 < dist < 35.0 and lateral_gap < 3.5:
                target_speed = min(target_speed, 50.0)
            elif 0.0 < dist < 60.0 and lateral_gap < 3.0:
                target_speed = min(target_speed, 75.0)

        return clamp(target_speed, 35.0, MAX_SPEED)

    def _speed_control(self, speed, target_speed):
        if speed < target_speed:
            return 1.0, 0.0
        elif speed < target_speed + 5.0:
            return 0.0, 0.0
        else:
            overspeed = speed - target_speed
            brake = clamp(overspeed * 0.15, 0.0, 1.0)
            return 0.0, brake

    # -------------------------
    # Recovery
    # -------------------------

    def _recovery_steer(self, sensing_info):
        center = -sensing_info.to_middle / max(3.2, self.half_road_limit * 0.55)
        heading = -sensing_info.moving_angle / 85.0
        if sign(sensing_info.moving_angle) == -sign(sensing_info.to_middle):
            heading *= 0.25
        return clamp(center * 0.90 + heading, -1.0, 1.0)

    def _recover_if_needed(self, car_controls, sensing_info):
        if sensing_info.collided:
            self.is_recovering = True
            self.recovery_count = 0

        race_has_started = sensing_info.speed > 10.0 or sensing_info.lap_progress > 0.05
        if race_has_started and sensing_info.speed < STUCK_SPEED:
            if sensing_info.lap_progress <= self.prev_progress + 0.001:
                self.stuck_count += 1
            else:
                self.stuck_count = 0
        else:
            self.stuck_count = 0
        self.prev_progress = sensing_info.lap_progress

        if not sensing_info.moving_forward and sensing_info.speed > 8.0:
            car_controls.steering = self._recovery_steer(sensing_info)
            car_controls.throttle = 0.0
            car_controls.brake = 0.85
            return True

        if self.stuck_count > STUCK_TICKS:
            self.is_recovering = True
            self.recovery_count = 0
            self.stuck_count = 0

        if not self.is_recovering:
            return False

        self.recovery_count += 1
        if self.recovery_count <= COLLISION_REVERSE_TICKS:
            car_controls.steering = clamp(-self._recovery_steer(sensing_info), -0.65, 0.65)
            car_controls.throttle = -0.42
            car_controls.brake = 0.0
            return True

        if self.recovery_count <= RECOVERY_FORWARD_TICKS:
            car_controls.steering = self._recovery_steer(sensing_info)
            car_controls.throttle = 0.70
            car_controls.brake = 0.0
            return True

        self.is_recovering = False
        self.recovery_count = 0
        self.prev_steering = 0.0
        return False

    # -------------------------
    # Main control loop
    # -------------------------

    def control_driving(self, car_controls, sensing_info):
        if self._recover_if_needed(car_controls, sensing_info):
            return car_controls

        angles = sensing_info.track_forward_angles
        lookahead_idx = self._lookahead_index(sensing_info.speed, len(angles))
        target_angle = self._weighted_target_angle(angles, lookahead_idx)
        corner_strength = self._corner_strength(angles, sensing_info.speed)

        target_middle = self._avoidance_target_middle(sensing_info)
        steering = self._center_steering(sensing_info, target_angle, target_middle)
        target_speed = self._target_speed(sensing_info, corner_strength)
        throttle, brake = self._speed_control(sensing_info.speed, target_speed)

        if abs(steering) > 0.45 and sensing_info.speed > 80.0:
            throttle = min(throttle, 0.60)

        heading = abs(sensing_info.moving_angle)
        edge_ratio = abs(sensing_info.to_middle) / max(1.0, self.half_road_limit)

        if heading > 40.0 and sensing_info.speed > 30.0:
            throttle = min(throttle, 0.20)
            brake = max(brake, 0.40 if heading > 48.0 else 0.20)

        if edge_ratio > EDGE_RECOVERY_RATIO and sensing_info.speed > 30.0:
            throttle = min(throttle, 0.30)
            brake = max(brake, 0.40 if edge_ratio > EDGE_DANGER_RATIO else 0.15)

        if sensing_info.speed < 18.0 and not sensing_info.collided:
            low_speed_edge_ratio = abs(sensing_info.to_middle) / max(1.0, self.half_road_limit)
            if low_speed_edge_ratio > EDGE_DANGER_RATIO:
                steering = self._recovery_steer(sensing_info)
                throttle = 0.25
                brake = 0.0 if sensing_info.speed < 6.0 else 0.30
            elif abs(sensing_info.moving_angle) > 18.0:
                steering = clamp(
                    -sensing_info.moving_angle / 70.0
                    - sensing_info.to_middle / max(4.0, self.half_road_limit),
                    -0.70,
                    0.70,
                )
                throttle = 0.45
                brake = 0.0
            elif abs(sensing_info.to_middle) < 1.2:
                steering = 0.0
                throttle = 1.0
                brake = 0.0
            else:
                steering = clamp(self._recovery_steer(sensing_info), -0.65, 0.65)
                throttle = 0.70
                brake = 0.0

        car_controls.steering = clamp(steering, -1.0, 1.0)
        car_controls.throttle = clamp(throttle, -1.0, 1.0)
        car_controls.brake = clamp(brake, 0.0, 1.0)

        self._maybe_log(
            sensing_info,
            target_angle,
            target_middle,
            corner_strength,
            target_speed,
            car_controls.steering,
            car_controls.throttle,
            car_controls.brake,
        )

        if self.is_debug:
            print(
                "[MyCar] spd:{:.1f}/{:.0f} steer:{:.3f} thr:{:.2f} brk:{:.2f} "
                "mid:{:.2f} ang:{:.1f}->{:.1f} corner:{:.1f}".format(
                    sensing_info.speed,
                    target_speed,
                    car_controls.steering,
                    car_controls.throttle,
                    car_controls.brake,
                    sensing_info.to_middle,
                    sensing_info.moving_angle,
                    target_angle,
                    corner_strength,
                )
            )

        return car_controls

    def getPlayerName(self, json_data):
        player_name = self.set_player_name()
        if not player_name:
            try:
                vehicles = json_data.get("Vehicles", {})
                player_name = sorted(vehicles.keys())[0] if vehicles else ""
            except Exception:
                player_name = ""
        self.player_name = player_name
        print("[DrivingController] Player name : {}".format(self.player_name))

    def set_player_name(self):
        return "Car1"


if __name__ == "__main__":
    print("[MyCar] Start Bot! (PYTHON)")
    client = DrivingClient()
    return_code = client.run()
    print("[MyCar] End Bot! (PYTHON)")
    exit(return_code)
