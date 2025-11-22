"""
Skrypt do naprawy detekcji - aktualizuje cv_utils.py z lepszymi parametrami
lub proponuje wygenerowanie nowych szablonów.
"""
import os
import shutil
from datetime import datetime

def create_improved_cv_utils():
    """Tworzy ulepszoną wersję cv_utils.py z lepszymi parametrami"""
    
    improved_code = '''import cv2
import numpy as np
import os
from typing import Dict, List, Tuple, Any, Optional


# ============================================================
# 1. Wczytanie kart-szablonów
# ============================================================
def load_templates(folder: str) -> Dict[str, np.ndarray]:
    templates = {}
    if not os.path.isdir(folder):
        print(f"[cv_utils] Templates folder does not exist: {folder}")
        return templates

    for fn in os.listdir(folder):
        if not fn.lower().endswith(".png"):
            continue
        name = os.path.splitext(fn)[0]
        path = os.path.join(folder, fn)

        img = cv2.imread(path, cv2.IMREAD_COLOR)
        if img is None:
            continue

        # karty są bardzo kontrastowe → wersja z krawędziami działa stabilniej
        edges = cv2.Canny(img, 80, 160)
        templates[name] = edges
    print(f"[cv_utils] Loaded {len(templates)} templates from {folder}")
    return templates


# ============================================================
# 2. Dopasowanie jednego szablonu
# ============================================================
def _match_single_template(source_edges, templ_edges, name, min_score):
    th, tw = templ_edges.shape[:2]
    sh, sw = source_edges.shape[:2]

    if th > sh or tw > sw:
        return []

    res = cv2.matchTemplate(source_edges, templ_edges, cv2.TM_CCOEFF_NORMED)
    loc = np.where(res >= min_score)

    matches = []
    for y, x in zip(*loc):
        score = float(res[y, x])
        matches.append((x, y, tw, th, score))
    return matches


# ============================================================
# 3. Non-Maximum Suppression
# ============================================================
def _nms(matches, iou_thresh=0.05):
    if not matches:
        return []

    matches = sorted(matches, key=lambda m: m["score"], reverse=True)
    out = []

    def iou(a, b):
        ax1, ay1, aw, ah = a["x"], a["y"], a["w"], a["h"]
        bx1, by1, bw, bh = b["x"], b["y"], b["w"], b["h"]
        ax2, ay2 = ax1 + aw, ay1 + ah
        bx2, by2 = bx1 + bw, by1 + bh

        inter_x1, inter_y1 = max(ax1, bx1), max(ay1, by1)
        inter_x2, inter_y2 = min(ax2, bx2), min(ay2, by2)
        if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
            return 0.0
        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
        a_area = aw * ah
        b_area = bw * bh
        return inter_area / (a_area + b_area - inter_area + 1e-6)

    for m in matches:
        if all(iou(m, k) < iou_thresh for k in out):
            out.append(m)
    return out


# ============================================================
# 4. Główna funkcja wyszukiwania kart (ULEPSZONA)
# ============================================================
def find_cards_on_board(
    source_img,
    templates_folder="assets/cards",
    min_score=0.35,  # Obniżony próg (było 0.92)
    scales=None,
):
    """
    Ulepszona wersja z lepszymi parametrami domyślnymi.
    Działa lepiej z kartami które nie pasują idealnie do szablonów.
    """
    if isinstance(source_img, str):
        img = cv2.imread(source_img)
        if img is None:
            return []
    else:
        img = source_img.copy()

    # tylko krawędzie – stabilne nawet gdy kolory się zlewają
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 80, 160)

    templates = load_templates(templates_folder)
    if not templates:
        return []

    # ULEPSZENIE: Użyj szerszego zakresu skal jeśli nie podano
    if scales is None:
        scales = [0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1]  # Szerszy zakres

    raw = []

    for name, templ_edges_full in templates.items():
        base_h, base_w = templ_edges_full.shape[:2]

        for scale in scales:
            if abs(scale - 1.0) > 0.01:  # Jeśli skala != 1.0, przeskaluj
                new_w = int(base_w * scale)
                new_h = int(base_h * scale)
                if new_w < 10 or new_h < 10:  # Za małe
                    continue
                templ_edges = cv2.resize(templ_edges_full, (new_w, new_h), interpolation=cv2.INTER_AREA)
            else:
                templ_edges = templ_edges_full
                th, tw = base_h, base_w

            th, tw = templ_edges.shape[:2]
            matches = _match_single_template(edges, templ_edges, name, min_score)
            for x, y, w, h, score in matches:

                # FILTR: karta musi mieć proporcje 120x160 = 0.75 (zwiększona tolerancja)
                ratio = w / h
                if not (0.65 <= ratio <= 0.85):  # Zwiększona tolerancja (było 0.70-0.80)
                    continue

                raw.append(
                    {"name": name, "x": x, "y": y, "w": w, "h": h,
                     "score": score, "scale": scale}
                )

    filtered = _nms(raw, iou_thresh=0.05)
    print(f"[cv_utils] Total matches after NMS: {len(filtered)}")
    return filtered


# ============================================================
# 5. Debug – rysowanie ramek
# ============================================================
def draw_matches(source_img, matches, out_path=None):
    img = source_img.copy()

    for m in matches:
        x, y, w, h = m["x"], m["y"], m["w"], m["h"]
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(img, f"{m['name']} {m['score']:.2f}",
                    (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX,
                    0.4, (0, 255, 0), 1)

    if out_path:
        cv2.imwrite(out_path, img)
        print("[cv_utils] Debug image saved:", out_path)

    return img
'''
    
    # Backup oryginalnego pliku
    backup_path = f"cv_utils_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
    if os.path.exists("cv_utils.py"):
        shutil.copy("cv_utils.py", backup_path)
        print(f"[INFO] Utworzono backup: {backup_path}")
    
    # Zapisz ulepszoną wersję
    with open("cv_utils.py", "w", encoding="utf-8") as f:
        f.write(improved_code)
    
    print("[OK] Zaktualizowano cv_utils.py z lepszymi parametrami:")
    print("  - Obniżony próg min_score: 0.35 (było 0.92)")
    print("  - Szerszy zakres skal: 0.7-1.1 (było tylko 1.0)")
    print("  - Zwiększona tolerancja proporcji: 0.65-0.85 (było 0.70-0.80)")

if __name__ == "__main__":
    print("=" * 60)
    print("NAPRAWA DETEKCJI")
    print("=" * 60)
    print()
    
    response = input("Czy chcesz zaktualizowac cv_utils.py z lepszymi parametrami? (t/n): ")
    if response.lower() in ['t', 'tak', 'y', 'yes']:
        create_improved_cv_utils()
        print("\n[INFO] Teraz uruchom ponownie test z grą, aby sprawdzic czy dziala lepiej")
    else:
        print("[INFO] Anulowano")

