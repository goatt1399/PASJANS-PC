import time
import argparse
import pyautogui
import os
from launcher import launch_shortcut
from PIL import ImageGrab
from utils import find_window_by_title, focus_window, get_window_region, get_active_screen_region
from cv_utils import find_cards_on_board


def find_game_window_region():
    # Basic strategy: assume full screen or centered window; return full screen region
    screen_width, screen_height = pyautogui.size()
    return (0, 0, screen_width, screen_height)


def click_center_of_region(region):
    x = region[0] + region[2] // 2
    y = region[1] + region[3] // 2
    pyautogui.moveTo(x, y, duration=0.3)
    pyautogui.click()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--launch', action='store_true', help='Launch the game via shortcut')
    parser.add_argument('--path', help='Path to .lnk or exe')
    parser.add_argument('--wait', type=int, default=6, help='Seconds to wait after launch')
    parser.add_argument('--detect', action='store_true', help='Run detection pipeline (find window, take screenshot, match templates)')
    parser.add_argument('--templates', help='Folder with templates to use (defaults to assets_norm if exists, else assets)')
    args = parser.parse_args()

    if args.launch:
        if not args.path:
            raise SystemExit('Provide --path to the .lnk or exe')
        launch_shortcut(args.path)
        time.sleep(args.wait)

    region = None
    # If detect mode requested, try to find the window by common titles
    if args.detect:
        # try some common window title fragments; adjust if needed
        for title in ('pasjans', 'solitaire', 'pasjansa'):
            win = find_window_by_title(title)
            if win:
                print(f"Found window: {win.title}")
                focus_window(win)
                region = get_window_region(win)
                break
        if not region:
            print("No window found by title — using full screen as fallback")
            region = get_active_screen_region()
    else:
        region = find_game_window_region()
    print(f"Detected screen region: {region}")
    out_path = os.path.join(os.path.dirname(__file__), 'screenshot_test.png')
    try:
        screenshot = pyautogui.screenshot(region=region)
        screenshot.save(out_path)
    except Exception as e:
        # Fallback: use PIL.ImageGrab which tends to work on Windows
        print(f"pyautogui.screenshot failed: {e}. Falling back to PIL.ImageGrab")
        left, top, width, height = region
        bbox = (left, top, left + width, top + height)
        screenshot = ImageGrab.grab(bbox=bbox)
        screenshot.save(out_path)
    print(f"Saved screenshot to {out_path}")

    print("Clicking center of region")
    click_center_of_region(region)
    print("Done")

    if args.detect:
        # run simple template-matching pipeline
        import cv2
        img = cv2.imread(out_path, cv2.IMREAD_COLOR)
        # choose templates folder
        if args.templates:
            templates_folder = args.templates
        else:
            default_norm = os.path.join(os.path.dirname(__file__), 'assets_norm')
            default_assets = os.path.join(os.path.dirname(__file__), 'assets')
            templates_folder = default_norm if os.path.isdir(default_norm) else default_assets
        found = find_cards_on_board(img, templates_folder=templates_folder)
        # write debug image with matches
        debug_out = os.path.join(os.path.dirname(__file__), 'debug_matches.png')
        if found:
            try:
                img_dbg = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                dbg = None
                try:
                    from cv_utils import draw_matches
                    dbg = draw_matches(img, found, out_path=debug_out)
                except Exception:
                    cv2.imwrite(debug_out, img)
                print(f'Wrote debug image to {debug_out}')
            except Exception as e:
                print(f'Failed to write debug image: {e}')
        print(f"Found {len(found)} template matches:")
        for f in found:
            print(f)
