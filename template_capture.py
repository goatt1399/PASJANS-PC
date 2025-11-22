import cv2
import os
import argparse


def interactive_capture(screenshot_path, out_folder):
    img = cv2.imread(screenshot_path)
    if img is None:
        raise SystemExit('Cannot read screenshot')
    r = cv2.selectROI('Select template region, press ENTER when done', img, showCrosshair=True)
    x, y, w, h = map(int, r)
    if w == 0 or h == 0:
        print('No region selected')
        return
    crop = img[y:y+h, x:x+w]
    os.makedirs(out_folder, exist_ok=True)
    base = os.path.splitext(os.path.basename(screenshot_path))[0]
    out_path = os.path.join(out_folder, f"{base}_{x}_{y}.png")
    cv2.imwrite(out_path, crop)
    print(f"Saved template to {out_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('screenshot', help='Path to screenshot image')
    parser.add_argument('--out', default='assets', help='Output folder for templates')
    args = parser.parse_args()
    interactive_capture(args.screenshot, args.out)
