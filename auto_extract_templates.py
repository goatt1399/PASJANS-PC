import cv2
import os
import numpy as np


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)


def extract_rectangles(screenshot_path, out_folder='assets', min_area_ratio=0.001, max_area_ratio=0.2):
    img = cv2.imread(screenshot_path)
    if img is None:
        raise SystemExit('Cannot read screenshot')
    ensure_dir(out_folder)
    h_img, w_img = img.shape[:2]

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5,5), 0)
    edged = cv2.Canny(blur, 50, 150)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5,5))
    closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    crops = []
    idx = 0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area_ratio * (w_img * h_img):
            continue
        if area > max_area_ratio * (w_img * h_img):
            continue
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) < 4:
            # sometimes card corners not well defined — try bounding rect fallback
            x, y, w, h = cv2.boundingRect(cnt)
        else:
            x, y, w, h = cv2.boundingRect(approx)

        # aspect ratio filter (cards typically taller than wide or vice versa)
        ar = w / float(h) if h != 0 else 0
        if ar < 0.25 or ar > 4.0:
            continue

        crop = img[y:y+h, x:x+w]
        # avoid tiny crops
        if crop.shape[0] < 20 or crop.shape[1] < 20:
            continue

        out_path = os.path.join(out_folder, f'auto_{idx}_{x}_{y}.png')
        cv2.imwrite(out_path, crop)
        crops.append(out_path)
        idx += 1

    # sort crops by file name
    crops.sort()
    return crops


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('screenshot', nargs='?', default='screenshot_test.png')
    parser.add_argument('--out', default='assets')
    args = parser.parse_args()
    found = extract_rectangles(args.screenshot, args.out)
    print(f'Saved {len(found)} templates to {args.out}')
