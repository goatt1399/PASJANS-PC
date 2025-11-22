"""
Debug pozycji stock - sprawdza gdzie bot znajduje stock i gdzie powinien kliknąć.
"""
import cv2
import numpy as np
from PIL import ImageGrab
from utils import find_exact_window, get_window_region, focus_window
from solver_real import grab_game_screenshot, find_stock_center_local
import time

def debug_stock():
    print("=" * 60)
    print("DEBUG POZYCJI STOCK")
    print("=" * 60)
    print()
    
    win = find_exact_window("Pasjans")
    if not win:
        print("[ERROR] Nie znaleziono okna")
        return
    
    region = get_window_region(win)
    focus_window(win)
    time.sleep(0.5)
    
    print(f"[INFO] Region okna: {region}")
    
    # Zrób screenshot
    screenshot = grab_game_screenshot(region)
    cv2.imwrite("debug_stock_screenshot.png", screenshot)
    print(f"[OK] Screenshot zapisany: debug_stock_screenshot.png")
    
    # Znajdź stock
    print(f"\n[INFO] Wyszukiwanie stock...")
    stock_center = find_stock_center_local(screenshot)
    
    if stock_center:
        sx_local, sy_local = stock_center
        print(f"[OK] Stock znaleziony w lokalnych: ({sx_local}, {sy_local})")
        
        # Konwertuj do współrzędnych ekranu
        left, top, _, _ = region
        actual_left = max(0, left)
        actual_top = max(0, top)
        
        sx_screen = actual_left + sx_local
        sy_screen = actual_top + sy_local
        
        print(f"[INFO] Wspolrzedne ekranu: ({sx_screen}, {sy_screen})")
        
        # Narysuj na obrazie
        debug_img = screenshot.copy()
        cv2.circle(debug_img, (sx_local, sy_local), 20, (0, 0, 255), 3)
        cv2.putText(debug_img, "STOCK HERE", (sx_local - 50, sy_local - 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Narysuj też prostokąt wokół stock (szablon ma ~120x160)
        cv2.rectangle(debug_img, 
                     (sx_local - 60, sy_local - 80),
                     (sx_local + 60, sy_local + 80),
                     (0, 255, 0), 2)
        
        cv2.imwrite("debug_stock_position.png", debug_img)
        print(f"[OK] Obraz z zaznaczonym stock zapisany: debug_stock_position.png")
        print(f"\n[INFO] Sprawdz obraz debug_stock_position.png")
        print(f"       Czerwona kropka: gdzie bot chce kliknac")
        print(f"       Zielony prostokat: przyblizony obszar stock")
    else:
        print(f"[ERROR] Nie znaleziono stock!")
        
        # Spróbuj znaleźć wszystkie dopasowania
        from solver_real import _stock_template_gray
        if _stock_template_gray is not None:
            img_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(img_gray, _stock_template_gray, cv2.TM_CCOEFF_NORMED)
            
            # Znajdź wszystkie dopasowania powyżej progu
            threshold = 0.25
            locations = np.where(res >= threshold)
            
            print(f"\n[INFO] Wszystkie dopasowania powyzej {threshold}:")
            for pt in zip(*locations[::-1]):
                score = res[pt[1], pt[0]]
                print(f"  Pozycja: {pt}, score: {score:.3f}")

if __name__ == "__main__":
    debug_stock()

