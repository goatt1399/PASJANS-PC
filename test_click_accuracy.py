"""
Test dokładności kliknięć - sprawdza czy bot trafia w odpowiednie miejsca.
Robi screenshot, wykrywa pierwszą kartę i próbuje w nią kliknąć, 
zaznaczając miejsce kliknięcia na obrazie.
"""
import cv2
import numpy as np
from PIL import ImageGrab
import pyautogui
import time
from utils import find_exact_window, get_window_region, focus_window
from cv_utils import find_cards_on_board
from solver_real import logical_to_physical

def test_click_accuracy():
    print("=" * 60)
    print("TEST DOKLADNOSCI KLIKNIEC")
    print("=" * 60)
    print()
    
    # Znajdź okno
    win = find_exact_window("Pasjans")
    if not win:
        print("[ERROR] Nie znaleziono okna 'Pasjans'")
        return
    
    region = get_window_region(win)
    focus_window(win)
    time.sleep(0.5)
    
    left, top, width, height = region
    print(f"[INFO] Region okna: left={left}, top={top}, width={width}, height={height}")
    
    # Problem: jeśli left jest ujemne, musimy to uwzględnić
    if left < 0:
        print(f"[WARN] Region ma ujemne left={left} - to moze powodowac problemy")
        print(f"       Uzywam poprawionych wspolrzednych")
        # Skoryguj region
        actual_left = max(0, left)
        actual_top = max(0, top)
        actual_width = width + (left - actual_left) if left < 0 else width
        actual_height = height + (top - actual_top) if top < 0 else height
        print(f"       Skorygowany: left={actual_left}, top={actual_top}, width={actual_width}, height={actual_height}")
    else:
        actual_left, actual_top, actual_width, actual_height = left, top, width, height
    
    # Zrób screenshot
    bbox = (actual_left, actual_top, actual_left + actual_width, actual_top + actual_height)
    screenshot_pil = ImageGrab.grab(bbox=bbox)
    screenshot_cv = cv2.cvtColor(np.array(screenshot_pil), cv2.COLOR_RGB2BGR)
    
    # Wykryj karty
    print(f"\n[INFO] Wykrywanie kart...")
    matches = find_cards_on_board(screenshot_cv, "assets/cards", min_score=0.40)
    print(f"[OK] Znaleziono {len(matches)} kart")
    
    if not matches:
        print("[ERROR] Nie znaleziono kart")
        return
    
    # Weź pierwszą kartę
    first_card = matches[0]
    card_x = first_card["x"]
    card_y = first_card["y"]
    card_w = first_card["w"]
    card_h = first_card["h"]
    
    print(f"\n[INFO] Testowa karta: {first_card['name']}")
    print(f"     Pozycja na screenshotcie: ({card_x}, {card_y})")
    print(f"     Rozmiar: {card_w}x{card_h}")
    
    # Oblicz środek karty (współrzędne screenshotu)
    center_x_screenshot = card_x + card_w // 2
    center_y_screenshot = card_y + card_h // 2
    
    print(f"     Srodek na screenshotcie: ({center_x_screenshot}, {center_y_screenshot})")
    
    # Konwersja do współrzędnych ekranu
    # Współrzędne screenshotu są względem (actual_left, actual_top)
    screen_x = actual_left + center_x_screenshot
    screen_y = actual_top + center_y_screenshot
    
    print(f"     Wspolrzedne ekranu: ({screen_x}, {screen_y})")
    
    # Sprawdź zakres
    screen_w, screen_h = pyautogui.size()
    print(f"\n[INFO] Rozmiar ekranu: {screen_w}x{screen_h}")
    
    if 0 <= screen_x < screen_w and 0 <= screen_y < screen_h:
        print(f"[OK] Pozycja jest w zakresie ekranu")
    else:
        print(f"[ERROR] Pozycja jest POZA zakresem!")
        print(f"        To jest problem!")
        return
    
    # Narysuj na obrazie miejsce kliknięcia
    debug_img = screenshot_cv.copy()
    
    # Zaznacz wszystkie karty
    for m in matches:
        x, y, w, h = m["x"], m["y"], m["w"], m["h"]
        cv2.rectangle(debug_img, (x, y), (x + w, y + h), (0, 255, 0), 2)
    
    # Zaznacz testową kartę na czerwono
    cv2.rectangle(debug_img, (card_x, card_y), (card_x + card_w, card_y + card_h), (0, 0, 255), 3)
    cv2.circle(debug_img, (center_x_screenshot, center_y_screenshot), 10, (0, 0, 255), -1)
    cv2.putText(debug_img, f"CLICK: {first_card['name']}", 
               (card_x, card_y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
    debug_path = "test_click_accuracy.png"
    cv2.imwrite(debug_path, debug_img)
    print(f"\n[OK] Obraz zapisany: {debug_path}")
    
    # Test: kliknij w miejsce (ale najpierw zapytaj)
    print(f"\n[INFO] Gotowy do testowego klikniecia w pozycji ({screen_x}, {screen_y})")
    print(f"       Czy chcesz wykonac testowe klikniecie? (t/n): ", end="")
    # Automatycznie wykonaj po 3 sekundach
    print("(automatycznie za 3 sekundy...)")
    time.sleep(3)
    
    # Wykonaj kliknięcie
    print(f"[TEST] Klikam w pozycji ({screen_x}, {screen_y})...")
    pyautogui.click(screen_x, screen_y)
    print(f"[OK] Klikniecie wykonane")
    
    print(f"\n[INFO] Sprawdz czy klikniecie trafilo w karte {first_card['name']}")
    print(f"       Obraz test_click_accuracy.png pokazuje gdzie powinno byc klikniecie")

if __name__ == "__main__":
    test_click_accuracy()

