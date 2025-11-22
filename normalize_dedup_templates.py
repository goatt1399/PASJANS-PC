import os
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim


def load_images(folder):
    imgs = []
    for fn in os.listdir(folder):
        if fn.lower().endswith(('.png', '.jpg', '.jpeg')):
            path = os.path.join(folder, fn)
            img = cv2.imread(path)
            if img is not None:
                imgs.append((fn, img))
    return imgs


def resize_to_common(img, size=(64, 64)):
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA)


def dedup_and_normalize(folder, out_folder=None, size=(64,64), ssim_thresh=0.9):
    if out_folder is None:
        out_folder = folder
    os.makedirs(out_folder, exist_ok=True)
    imgs = load_images(folder)
    normalized = []
    used = [False] * len(imgs)
    idx = 0
    for i, (fn, img) in enumerate(imgs):
        if used[i]:
            continue
        base = resize_to_common(img, size=size)
        # compare with others
        for j in range(i+1, len(imgs)):
            if used[j]:
                continue
            other = resize_to_common(imgs[j][1], size=size)
            try:
                grayA = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)
                grayB = cv2.cvtColor(other, cv2.COLOR_BGR2GRAY)
                score = ssim(grayA, grayB)
            except Exception:
                score = 0
            if score >= ssim_thresh:
                used[j] = True
        out_name = f'norm_{idx}_{os.path.splitext(fn)[0]}.png'
        out_path = os.path.join(out_folder, out_name)
        cv2.imwrite(out_path, base)
        normalized.append(out_path)
        idx += 1
    return normalized


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--in', dest='inf', default='assets')
    parser.add_argument('--out', default='assets_norm')
    parser.add_argument('--size', type=int, nargs=2, default=(64,64))
    parser.add_argument('--thresh', type=float, default=0.9)
    args = parser.parse_args()
    res = dedup_and_normalize(args.inf, out_folder=args.out, size=tuple(args.size), ssim_thresh=args.thresh)
    print(f'Wrote {len(res)} normalized templates to {args.out}')
