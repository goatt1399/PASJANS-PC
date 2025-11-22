"""
Sprawdza dlaczego wszystkie karty są rozpoznawane jako 2D.
"""
import cv2
import numpy as np
from PIL import ImageGrab
from utils import find_exact_window, get_window_region, focus_window
from cv_utils import find_cards_on_board
import time

def check_detection():
    print("=" * 60)
    print("SPRAWDZANIE DETEKCJI KART")
    print("=" * 60)
    print()
    
    win = find_exact_window("Pasjans")
    if not win:
        print("[ERROR] Nie znaleziono okna")
        return
    
    region = get_window_region(win)
    focus_window(win)
    time.sleep(0.5)
    
    left, top, width, height = region
    actual_left = max(0, left)
    actual_top = max(0, top)
    actual_right = min(left + width, 1920)
    actual_bottom = min(top + height, 1080)
    
    screenshot = ImageGrab.grab(bbox=(actual_left, actual_top, actual_right, actual_bottom))
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Test z różnymi progami
    print("[INFO] Testowanie z roznymi progami...")
    
    for min_score in [0.50, 0.45, 0.40, 0.35, 0.30, 0.25]:
        matches = find_cards_on_board(screenshot_cv, "assets/cards", min_score=min_score)
        
        if matches:
            card_names = [m['name'] for m in matches]
            unique_cards = set(card_names)
            
            print(f"\n  Próg {min_score}: {len(matches)} kart, {len(unique_cards)} unikalnych")
            print(f"    Unikalne karty: {sorted(unique_cards)}")
            
            # Sprawdź czy są różne karty
            if len(unique_cards) > 1:
                print(f"    [OK] Znaleziono rozne karty!")
                break
            else:
                print(f"    [PROBLEM] Wszystkie karty to: {list(unique_cards)[0]}")
    
    print(f"\n[INFO] Najlepsze wyniki:")
    matches = find_cards_on_board(screenshot_cv, "assets/cards", min_score=0.30)
    
    if matches:
        print(f"  Znaleziono {len(matches)} kart z progiem 0.30")
        card_names = [m['name'] for m in matches]
        unique_cards = set(card_names)
        print(f"  Unikalne karty: {len(unique_cards)}")
        print(f"  Lista: {sorted(unique_cards)}")
        
        # Pokaż statystyki
        from collections import Counter
        counts = Counter(card_names)
        print(f"\n  Najczestsze karty:")
        for card, count in counts.most_common(5):
            print(f"    {card}: {count} razy")
    
    print(f"\n[DIAGNOZA]")
    print(f"  Problem: Wszystkie karty sa rozpoznawane jako ta sama karta (2D)")
    print(f"  Przyczyna: Szablony nie pasuja do kart w grze")
    print(f"  Rozwiazanie:")
    print(f"    1. Obniz próg detekcji (obecnie 0.40)")
    print(f"    2. Wygeneruj nowe szablony z aktualnego screenshotu")
    print(f"    3. Sprawdz czy karty sa zakryte/odwrocone")

if __name__ == "__main__":
    check_detection()

