"""Szybki test detekcji na kilku screenshotach"""
from cv_utils import find_cards_on_board
import cv2
import os

screenshots = [f"captures/{f}" for f in os.listdir("captures") if f.endswith(".png")][:5]

print("Testowanie detekcji kart na kilku screenshotach:\n")
for ss in screenshots:
    if os.path.exists(ss):
        img = cv2.imread(ss)
        if img is not None:
            matches = find_cards_on_board(img, templates_folder="assets/cards", min_score=0.80)
            print(f"{os.path.basename(ss):40s}: {len(matches)} kart")

