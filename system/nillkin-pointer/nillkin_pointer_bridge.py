#!/usr/bin/env python3
"""Temporary pointer bridge for NILLKIN Cube Pocket on Linux/Wayland.

Install: sudo dnf install python3-evdev
Inspect: sudo python3 nillkin_pointer_bridge.py --dry-run
Run:     sudo python3 nillkin_pointer_bridge.py
Stop:    Ctrl+C

The bridge exclusively grabs the NILLKIN touch interface while running and
creates a virtual relative mouse. No persistent system settings are changed.
"""

import argparse
from collections import deque
import math
import select
import sys
import time

from evdev import InputDevice, UInput, ecodes, list_devices


DEVICE_NAME = "Cube Pocket Keyboard 1 Touchpad"


def input_events_with_idle(device):
    """Poll periodically so buffered pointer movements flush when idle."""
    while True:
        readable, _, _ = select.select([device.fd], [], [], 0.02)
        if readable:
            yield from device.read()
        else:
            yield None


def find_device(path):
    if path:
        device = InputDevice(path)
        if device.name != DEVICE_NAME:
            raise RuntimeError(f"Refusing unexpected device: {device.name!r}")
        return device
    matches = []
    for candidate in list_devices():
        device = InputDevice(candidate)
        if device.name == DEVICE_NAME:
            matches.append(device)
        else:
            device.close()
    if len(matches) != 1:
        for device in matches:
            device.close()
        raise RuntimeError(f"Expected one {DEVICE_NAME!r}, found {len(matches)}")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", help="Explicit /dev/input/eventN, checked against device name")
    parser.add_argument("--dry-run", action="store_true", help="Log raw input without grabbing or creating a mouse")
    parser.add_argument("--no-tap", action="store_true", help="Disable tap-to-click; physical clicks still work")
    parser.add_argument("--speed", type=float, default=1.3, help="Pointer gain (default: 1.3)")
    parser.add_argument("--invert-x", action=argparse.BooleanOptionalAction, default=False,
                        help="Reverse horizontal motion (default: off)")
    parser.add_argument("--invert-y", action=argparse.BooleanOptionalAction, default=True,
                        help="Reverse vertical motion (default: on; disable with --no-invert-y)")
    parser.add_argument("--debug-taps", action="store_true", help="Explain every tap decision")
    parser.add_argument("--tap-ms", type=int, default=350, help="Maximum tap duration in ms (default: 350)")
    parser.add_argument("--tap-slop", type=float, default=80, help="Maximum tap travel in raw units (default: 80)")
    parser.add_argument("--click-guard-ms", type=int, default=75,
                        help="Delay pointer motion briefly to suppress press-induced jumps (default: 75)")
    parser.add_argument("--right-corner", action=argparse.BooleanOptionalAction, default=True,
                        help="Use the lower-right corner for right-click (default: on)")
    parser.add_argument("--two-finger-scroll", action=argparse.BooleanOptionalAction, default=True,
                        help="Experimental two-finger vertical scrolling (default: on)")
    parser.add_argument("--scroll-step", type=float, default=32,
                        help="Raw Y movement per wheel tick (default: 32; smaller is faster)")
    parser.add_argument("--reverse-scroll", action="store_true", help="Reverse two-finger scroll direction")
    args = parser.parse_args()
    if not 0.1 <= args.speed <= 10.0:
        parser.error("--speed must be between 0.1 and 10")
    if not 50 <= args.tap_ms <= 2000 or not 1 <= args.tap_slop <= 500:
        parser.error("--tap-ms must be 50..2000 and --tap-slop must be 1..500")
    if not 0 <= args.click_guard_ms <= 250:
        parser.error("--click-guard-ms must be between 0 and 250")
    if not 5 <= args.scroll_step <= 200:
        parser.error("--scroll-step must be between 5 and 200")

    device = find_device(args.device)
    mouse = None
    grabbed = False
    touching = False
    physical_down = False
    pressed_button = None
    physical_click_during_touch = False
    touch_start_time = 0.0
    touch_start_xy = None
    last_xy = None
    current_x = None
    current_y = None
    residual_x = residual_y = 0.0
    exceeded_tap_distance = False
    pending_motion = deque()
    motion_suppressed_until = 0.0
    scroll_mode = False
    scroll_last_y = None
    scroll_accum = 0.0

    def in_right_corner(xy):
        # In this NILLKIN's observed raw coordinates, the lower edge is Y≈0.
        return bool(args.right_corner and xy is not None
                    and xy[0] >= 1887 * 0.8 and xy[1] <= 2015 * 0.25)

    def flush_motion(force=False):
        now = time.monotonic()
        while pending_motion and (force or (now - pending_motion[0][0]) * 1000 >= args.click_guard_ms):
            _, mx, my = pending_motion.popleft()
            mouse.write(ecodes.EV_REL, ecodes.REL_X, mx)
            mouse.write(ecodes.EV_REL, ecodes.REL_Y, my)
            mouse.syn()

    try:
        print(f"Listening to {device.name}: {device.path}", flush=True)
        if args.dry_run:
            print("Dry run: normal GNOME touchscreen actions remain active. Ctrl+C to stop.", flush=True)
        else:
            mouse = UInput(
                {ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT],
                 ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y, ecodes.REL_WHEEL]},
                name="NILLKIN Cube Pocket virtual mouse",
            )
            device.grab()
            grabbed = True
            print("Original touch input grabbed. Mouse pointer should now move. Ctrl+C restores it.", flush=True)

        # Frames are important: the firmware can send two ABS_X/ABS_Y values
        # in one SYN_REPORT during multi-finger activity. Ignore such frames.
        frame_x = frame_y = frame_first_y = None
        x_updates = y_updates = 0
        for event in input_events_with_idle(device):
            if event is None:
                if not args.dry_run:
                    flush_motion()
                continue
            if args.dry_run:
                if event.type == ecodes.EV_KEY and event.code in (
                    ecodes.BTN_TOUCH, ecodes.BTN_0, ecodes.BTN_1
                ):
                    button_name = {
                        ecodes.BTN_TOUCH: "BTN_TOUCH",
                        ecodes.BTN_0: "BTN_0",
                        ecodes.BTN_1: "BTN_1",
                    }[event.code]
                    print(f"KEY {button_name} = {event.value}", flush=True)
                elif event.type == ecodes.EV_ABS and event.code in (
                    ecodes.ABS_X, ecodes.ABS_Y
                ):
                    print(f"ABS {ecodes.ABS[event.code]} = {event.value}", flush=True)
                continue

            # Hold recent motion until we know it wasn't caused by a click.
            # A BTN_0 press discards the preceding 75 ms of movements.
            if not (event.type == ecodes.EV_KEY and event.code == ecodes.BTN_0 and event.value == 1):
                flush_motion()

            if event.type == ecodes.EV_KEY:
                if event.code == ecodes.BTN_TOUCH:
                    if event.value == 1:
                        touching = True
                        touch_start_time = time.monotonic()
                        touch_start_xy = None
                        last_xy = None  # no jump when finger first lands
                        exceeded_tap_distance = False
                        physical_click_during_touch = False
                        scroll_mode = False
                        scroll_last_y = None
                        scroll_accum = 0.0
                    elif event.value == 0:
                        elapsed_ms = (time.monotonic() - touch_start_time) * 1000
                        is_tap = (touching and not args.no_tap and not physical_click_during_touch
                                  and not exceeded_tap_distance and elapsed_ms <= args.tap_ms)
                        if args.debug_taps:
                            print(f"Tap: {'CLICK' if is_tap else 'ignored'} "
                                  f"duration={elapsed_ms:.0f}ms "
                                  f"moved_too_far={exceeded_tap_distance} "
                                  f"physical_click={physical_click_during_touch}", flush=True)
                        if is_tap:
                            flush_motion(force=True)
                            button = ecodes.BTN_RIGHT if in_right_corner(touch_start_xy) else ecodes.BTN_LEFT
                            mouse.write(ecodes.EV_KEY, button, 1)
                            mouse.syn()  # Press and release must be in separate frames.
                            mouse.write(ecodes.EV_KEY, button, 0)
                            mouse.syn()
                        touching = False
                        last_xy = None
                        touch_start_xy = None
                        scroll_mode = False
                        scroll_last_y = None
                elif event.code == ecodes.BTN_0:
                    physical_down = bool(event.value)
                    pending_motion.clear()
                    motion_suppressed_until = time.monotonic() + args.click_guard_ms / 1000
                    last_xy = None
                    if touching:
                        physical_click_during_touch = True
                    if event.value:
                        position = (current_x, current_y) if current_x is not None and current_y is not None else None
                        # A position update may precede BTN_0 in this same frame.
                        if frame_x is not None or frame_y is not None:
                            position = (frame_x if frame_x is not None else current_x,
                                        frame_y if frame_y is not None else current_y)
                        pressed_button = ecodes.BTN_RIGHT if in_right_corner(position) else ecodes.BTN_LEFT
                    mouse.write(ecodes.EV_KEY, pressed_button or ecodes.BTN_LEFT, event.value)
                    mouse.syn()
                    if not event.value:
                        pressed_button = None
                elif event.code == ecodes.BTN_1:
                    mouse.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, event.value)
                    mouse.syn()

            elif event.type == ecodes.EV_ABS:
                if event.code == ecodes.ABS_X:
                    frame_x = event.value
                    x_updates += 1
                elif event.code == ecodes.ABS_Y:
                    if frame_first_y is None:
                        frame_first_y = event.value
                    frame_y = event.value
                    y_updates += 1

            elif event.type == ecodes.EV_SYN and event.code == ecodes.SYN_REPORT:
                if frame_x is not None:
                    current_x = frame_x
                if frame_y is not None:
                    current_y = frame_y

                if touching and args.two_finger_scroll and (x_updates > 1 or y_updates > 1):
                    scroll_mode = True
                    exceeded_tap_distance = True
                    pending_motion.clear()
                    last_xy = None
                    if scroll_last_y is None:
                        scroll_last_y = frame_first_y if frame_first_y is not None else current_y

                if touching and scroll_mode:
                    scroll_y = frame_first_y if frame_first_y is not None else None
                    if scroll_y is not None:
                        if scroll_last_y is not None:
                            dy = scroll_y - scroll_last_y
                            if abs(dy) <= 120:
                                scroll_accum += dy * (-1 if not args.reverse_scroll else 1)
                                ticks = math.trunc(scroll_accum / args.scroll_step)
                                scroll_accum -= ticks * args.scroll_step
                                if ticks:
                                    mouse.write(ecodes.EV_REL, ecodes.REL_WHEEL, ticks)
                                    mouse.syn()
                        scroll_last_y = scroll_y
                elif touching and current_x is not None and current_y is not None:
                    xy = (current_x, current_y)
                    if touch_start_xy is None:
                        touch_start_xy = xy
                    if math.dist(xy, touch_start_xy) > args.tap_slop:
                        exceeded_tap_distance = True

                    if x_updates > 1 or y_updates > 1:
                        # A likely multi-contact report, not reliable motion.
                        last_xy = None
                        exceeded_tap_distance = True
                    elif last_xy is not None and time.monotonic() >= motion_suppressed_until:
                        dx = xy[0] - last_xy[0]
                        dy = xy[1] - last_xy[1]
                        # Drop implausible deltas (e.g. alternating fingers).
                        if abs(dx) <= 120 and abs(dy) <= 120:
                            residual_x += dx * args.speed * (-1 if args.invert_x else 1)
                            residual_y += dy * args.speed * (-1 if args.invert_y else 1)
                            mx, my = math.trunc(residual_x), math.trunc(residual_y)
                            residual_x -= mx
                            residual_y -= my
                            if mx or my:
                                pending_motion.append((time.monotonic(), mx, my))
                        else:
                            exceeded_tap_distance = True
                    last_xy = xy if x_updates <= 1 and y_updates <= 1 else None

                frame_x = frame_y = frame_first_y = None
                x_updates = y_updates = 0
    except KeyboardInterrupt:
        print("\nStopping bridge.", flush=True)
    finally:
        if mouse:
            if physical_down:
                mouse.write(ecodes.EV_KEY, pressed_button or ecodes.BTN_LEFT, 0)
                mouse.syn()
            mouse.close()
        if grabbed:
            device.ungrab()
        device.close()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
