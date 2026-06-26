from DrivingInterface.drive_controller import DrivingController
import math

class DrivingClient(DrivingController):
    def __init__(self):
        self.is_debug = False
        self.enable_api_control = True
        super().set_enable_api_control(self.enable_api_control)

        self.is_accident = False
        self.recovery_count = 0

        super().__init__()

    def control_driving(self, car_controls, sensing_info):

        # =============================================================
        # 10차 구조 완전 유지 + 위치 보정만 미세조정
        # 10차: steer_factor 2.0/1.1/0.90, 보정 50%/80%, 강도 0.15/0.10
        # 이번: steer_factor 동일, 보정 개입 65%/90%, 강도 0.10/0.08
        #       → 위치 보정이 핸들 진동 유발하지 않도록 최소화
        # =============================================================

        half_road_width = self.half_road_limit - 1.25
        speed_ms = sensing_info.speed / 3.6

        if sensing_info.collided:
            self.is_accident = True

        if self.is_accident:
            self.recovery_count += 1
            car_controls.steering = 0.0
            car_controls.throttle = -0.7
            car_controls.brake = 0.0
            if self.recovery_count >= 15:
                self.is_accident = False
                self.recovery_count = 0
            return car_controls

        angles = sensing_info.track_forward_angles

        # [레이어 1] 속도 제어 - 10차 그대로
        A_LAT   = 18.0
        A_BRAKE = 30.0
        SEGMENT = 10.0

        min_safe_speed_ms = float('inf')
        critical_dist_m   = float('inf')

        for i in range(15):
            delta_deg = abs(angles[i+1] - angles[i]) if i < 19 else abs(angles[i])
            if delta_deg < 0.5:
                continue
            R      = SEGMENT / math.radians(delta_deg)
            v_safe = math.sqrt(A_LAT * R)
            if v_safe < min_safe_speed_ms:
                min_safe_speed_ms = v_safe
                critical_dist_m   = i * SEGMENT

        set_brake    = 0.0
        set_throttle = 1.0

        if min_safe_speed_ms < speed_ms:
            s_need = (speed_ms**2 - min_safe_speed_ms**2) / (2 * A_BRAKE)
            if s_need >= critical_dist_m:
                overspeed    = (speed_ms - min_safe_speed_ms) / (speed_ms + 0.001)
                set_brake    = min(0.8, overspeed * 1.5)
                set_throttle = max(0.3, 1.0 - set_brake * 1.2)
            elif s_need >= critical_dist_m * 0.25:
                set_throttle = 0.75

        if sensing_info.speed < 80:
            set_throttle = 1.0
        if sensing_info.speed > 200:
            set_throttle = min(set_throttle, 0.3)

        # [레이어 2] 방향 제어 - 10차 그대로
        angle_num = int(sensing_info.speed / 45)
        angle_num = max(1, min(angle_num, 10))
        ref_angle = angles[angle_num]

        # steer_factor - 10차 그대로
        if sensing_info.speed <= 70:
            steer_factor = sensing_info.speed * 1.8
        elif sensing_info.speed <= 100:
            steer_factor = sensing_info.speed * 1.0
        elif sensing_info.speed <= 120:
            steer_factor = sensing_info.speed * 0.72
        elif sensing_info.speed <= 150:
            steer_factor = sensing_info.speed * 0.58
        else:
            steer_factor = sensing_info.speed * 0.50  # 150+ 고속 구간 더 잘 꺾이게

        set_steering = (ref_angle - sensing_info.moving_angle) / (steer_factor + 0.001)

        # [레이어 3] 위치 보정 - 개입 타이밍 더 늦게, 강도 더 약하게
        # 10차: 50%/80%, 강도 0.15/0.10
        # 이번: 65%/90%, 강도 0.10/0.08
        # → 핸들이 거의 다 꺾인 후에야 보정 개입 → 진동 최소화
        middle_ratio = sensing_info.to_middle / (half_road_width + 0.001)
        middle_ratio = max(-1.0, min(1.0, middle_ratio))

        if abs(middle_ratio) > 0.55:          # 10차 0.50 → 0.65
            middle_add = middle_ratio * -0.10  # 10차 0.15 → 0.10
            if abs(middle_ratio) > 0.90:       # 10차 0.80 → 0.90
                middle_add += middle_ratio * -0.08  # 10차 0.10 → 0.08
            set_steering += middle_add

        set_steering = max(-1.0, min(1.0, set_steering))

        # 대전 추월
        if len(sensing_info.opponent_cars_info) > 0:
            for opp in sensing_info.opponent_cars_info:
                opp_dist   = opp['dist']
                opp_to_mid = opp['to_middle']
                if 0 < opp_dist < 30:
                    if abs(opp_to_mid - sensing_info.to_middle) < 3.0:
                        set_steering += 0.25 if opp_to_mid > 0 else -0.25
                        set_steering = max(-1.0, min(1.0, set_steering))
                    break

        # 장애물 회피
        if len(sensing_info.track_forward_obstacles) > 0:
            obs      = sensing_info.track_forward_obstacles[0]
            obs_dist = obs['dist']
            obs_mid  = obs['to_middle']
            if obs_dist < 50:
                avoid_str = min(0.5, 10.0 / (obs_dist + 1.0))
                set_steering += avoid_str if obs_mid > 0 else -avoid_str
                set_steering = max(-1.0, min(1.0, set_steering))
                if obs_dist < 20:
                    set_throttle = min(set_throttle, 0.5)
                    set_brake    = max(set_brake, 0.3)

        car_controls.steering = set_steering
        car_controls.throttle = set_throttle
        car_controls.brake    = set_brake

        if self.is_debug:
            print("[MyCar] spd:{:.1f} steer:{:.3f} thr:{:.2f} brk:{:.2f} mid:{:.0f}%".format(
                sensing_info.speed, set_steering, set_throttle,
                set_brake, abs(middle_ratio)*100))

        return car_controls

    def set_player_name(self):
        player_name = ""
        return player_name


if __name__ == '__main__':
    print("[MyCar] Start Bot! (PYTHON)")
    client = DrivingClient()
    return_code = client.run()
    print("[MyCar] End Bot! (PYTHON)")
    exit(return_code)