# SSAFY Race Bot Handoff Notes

This document summarizes the current state of the Python driving bot for the next AI/engineer.

## Scope And Constraints

- Main file: `code/my_car.py`
- Do not modify `code/DrivingInterface/drive_controller.py`.
- External packages are not used in `my_car.py`; only `math` is imported.
- The simulator should not be closed during tests. Reset with Backspace or simulator/API reset only.
- Control loop is assumed to run every 0.1 seconds.

## Current Strategy

The bot was intentionally simplified before optimization:

1. Remove racing-line target-middle logic.
2. Remove obstacle avoidance.
3. Prove stable center-line driving.
4. Add conservative corner speed control.
5. Prove stable finish.
6. Reintroduce minimal obstacle avoidance.

The current `my_car.py` has completed steps 1-5 and includes a first minimal version of step 6.

## Current Code State

Core constants in `code/my_car.py`:

- `CENTER_TARGET_MIDDLE = 0.0`
- `AVOIDANCE_ENABLED = True`
- `AVOID_SCAN_DIST = 70.0`
- `AVOID_OVERLAP_WIDTH = 3.0`
- `AVOID_LANE_RATIO = 0.45`
- `STRAIGHT_SPEED = 65.0`
- `LIGHT_CORNER_SPEED = 58.0`
- `MILD_CORNER_SPEED = 48.0`
- `MEDIUM_CORNER_SPEED = 38.0`
- `HARD_CORNER_SPEED = 30.0`
- `MAX_SPEED = 75.0`

Important functions:

- `clamp(x, lo, hi)`: utility clamp.
- `_lookahead_index`: speed-based lookahead index, roughly 3-10 sectors.
- `_weighted_target_angle`: near-biased weighted road-angle target.
- `_corner_strength`: max/average absolute forward-angle strength.
- `_avoidance_target_middle`: minimal obstacle avoidance.
- `_center_steering`: center-line steering plus optional avoidance target.
- `_target_speed`: conservative corner/heading/edge/obstacle speed limit.
- `_speed_control`: throttle/brake from target speed.
- `_recover_if_needed`: collision, stuck, reverse-driving recovery.

## Stable Center-Line Result

Before obstacle avoidance was reintroduced, the center-line-only bot completed a full run.

Observed final log summary:

- `progress=100.00`
- `maxMid=3.31m`
- `avgSpeed=48.34km/h`
- final speed around `57.55km/h`
- final `to_middle=0.36`
- final `moving_angle=2.20`

This proves the conservative center-line driving and corner speed control can finish.

## Minimal Obstacle Avoidance Added

Obstacle avoidance was added after the stable finish:

- Default target is always center: `target_middle = 0.0`.
- Racing line is still disabled.
- If an obstacle is within `70m`, evaluate candidates:
  - left lane: `-min(self.half_road_limit * 0.45, 3.0)`
  - center: `0.0`
  - right lane: `+min(self.half_road_limit * 0.45, 3.0)`
- Penalize candidates that overlap an obstacle by less than `3.0m`.
- Smooth target-middle movement:
  - `0.35m/tick` below 45km/h
  - `0.28m/tick` otherwise
- Obstacle speed control:
  - obstacle < 35m and lateral gap < 3.5m: target speed <= 34
  - obstacle < 60m and lateral gap < 3.0m: target speed <= 46

Only a unit-style fake sensor check was completed after adding obstacle avoidance:

- center obstacle at 35m generated `target_middle=-0.28`
- steering was small: about `-0.035`
- syntax check passed

Obstacle-avoidance real simulator validation is still pending.

## Simulator State Issue

After the stable full finish, the simulator stayed in a completed-race state:

- `ac_RaceComplete_YN=True`
- `ac_player_current_lap=3`
- `ac_max_lap=2`
- `ac_RaceStart_YN=True`

Observed via:

```powershell
& "C:\Users\SSAFY\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "import sys; sys.path.insert(0, 'code/DrivingInterface'); import airsim; c=airsim.CarClient(); c.confirmConnection(); u=c.getAlgoUserAPI('Car1'); a=c.getAlgoAdminAPI('Car1'); print('complete', getattr(u,'ac_RaceComplete_YN',None), 'lap', getattr(u,'ac_player_current_lap',None), 'maxlap', getattr(u,'ac_max_lap',None), 'rematch', getattr(u,'ac_rematch_YN',None), 'start', getattr(a,'ac_RaceStart_YN',None))"
```

Attempts that did not clear the completed flag:

- Backspace reset via `WScript.Shell.SendKeys`
- Enter + Backspace combinations
- AirSim `reset()`
- `ac_rematch_check('Car1')`
- `ac_rematch_check()` without a vehicle name

Important: the simulator process was not closed.

## Reliable Reset/Focus Notes

`AppActivate("Algo")` sometimes fails after a completed run. The most reliable foreground method used was Windows API foregrounding:

```powershell
$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
}
'@
Add-Type $code -ErrorAction SilentlyContinue
$p = Get-Process Algo-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) {
  [Win32]::ShowWindow($p.MainWindowHandle, 9) | Out-Null
  [Win32]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
  Start-Sleep -Milliseconds 500
  $ws = New-Object -ComObject WScript.Shell
  1..5 | ForEach-Object { $ws.SendKeys('{BACKSPACE}'); Start-Sleep -Milliseconds 250 
}
```

This worked before the final completion-state issue.

## Test Commands Used

Syntax check:

```powershell
& "C:\Users\SSAFY\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m py_compile code\my_car.py
```

Run bot:

```powershell
& "C:\Users\SSAFY\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" code\my_car.py
```

Summarize `driving_log.csv`:

```powershell
$lines = Import-Csv driving_log.csv
$last = $lines[-1]
$maxMid = ($lines | ForEach-Object {[math]::Abs([double]$_.to_middle)} | Measure-Object -Maximum).Maximum
$maxProg = ($lines | ForEach-Object {[double]$_.progress} | Measure-Object -Maximum).Maximum
$avgSpeed = ($lines | ForEach-Object {[double]$_.speed} | Measure-Object -Average).Average
"lastProgress=$($last.progress) maxProgress=$maxProg speed=$($last.speed) mid=$($last.to_middle) angle=$($last.moving_angle) maxMid=$maxMid rows=$($lines.Count) avgSpeed=$([math]::Round($avgSpeed,2))"
```

## Next Recommended Steps

1. Clear simulator completed-state without closing the simulator if possible.
2. Re-run current obstacle-avoidance version from a fresh race.
3. If obstacle avoidance destabilizes:
   - set `AVOIDANCE_ENABLED = False`
   - verify center-line finish again
   - re-enable avoidance with smaller movement:
     - `AVOID_LANE_RATIO = 0.35`
     - max step `0.18-0.25m/tick`
4. Once obstacle run completes, only then raise speed gradually:
   - `STRAIGHT_SPEED`: 65 -> 75 -> 85
   - `LIGHT_CORNER_SPEED`: 58 -> 65
   - keep `MEDIUM_CORNER_SPEED` and `HARD_CORNER_SPEED` conservative until lap is reliable.

## Caution

Do not reintroduce racing-line target-middle yet. The earlier left-right oscillation came from mixing:

- outside-line target-middle shifts
- target-angle following
- edge recovery

That caused the car to move left, snap right, then over-recover. The current reliable baseline is center-first.
