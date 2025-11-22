"""
Skrypt diagnostyczny do sprawdzenia czy bot trafia w odpowiednie miejsca.
Robi screenshot, wykrywa karty i zaznacza gdzie bot próbowałby kliknąć.
"""
import cv2
import numpy as np
from PIL import ImageGrab
import pyautogui
from utils import find_exact_window, get_window_region, focus_window
from cv_utils import find_cards_on_board, draw_matches
from solver_real import build_state_and_layout, perform_move, logical_to_physical
from moves import generate_all_moves
from ai_policy import load_weights, choose_move, compute_features

def debug_positions():
    print("=" * 60)
    print("DIAGNOZA POZYCJI KLIKNIEC")
    print("=" * 60)
    print()
    
    # Znajdź okno
    win = find_exact_window("Pasjans")
    if not win:
        print("[ERROR] Nie znaleziono okna 'Pasjans'")
        return
    
    region = get_window_region(win)
    focus_window(win)
    print(f"[OK] Okno: {win.title}")
    print(f"     Region: {region}")
    print()
    
    # Zrób screenshot
    left, top, width, height = region
    bbox = (left, top, left + width, top + height)
    screenshot_pil = ImageGrab.grab(bbox=bbox)
    screenshot_cv = cv2.cvtColor(np.array(screenshot_pil), cv2.COLOR_RGB2BGR)
    
    screenshot_path = "debug_screenshot.png"
    cv2.imwrite(screenshot_path, screenshot_cv)
    print(f"[OK] Screenshot zapisany: {screenshot_path}")
    print()
    
    # Wykryj karty
    print("[INFO] Wykrywanie kart...")
    matches = find_cards_on_board(screenshot_cv, "assets/cards", min_score=0.40)
    print(f"[OK] Znaleziono {len(matches)} kart")
    print()
    
    if not matches:
        print("[ERROR] Nie znaleziono kart - nie mozna kontynuowac")
        return
    
    # Zbuduj stan i layout
    state, col_centers, foundation_y, min_y_tableau = build_state_and_layout(matches)
    print(f"[INFO] Stan gry:")
    print(f"     Kolumny tableau: {len(state.tableau)}")
    print(f"     Srodki kolumn X: {col_centers}")
    print(f"     Foundation Y: {foundation_y}")
    print(f"     Min Y tableau: {min_y_tableau}")
    print()
    
    # Znajdź możliwe ruchy
    moves = generate_all_moves(state)
    print(f"[INFO] Mozliwe ruchy: {len(moves)}")
    
    if not moves:
        print("[WARN] Brak mozliwych ruchow")
        return
    
    # Wybierz najlepszy ruch
    weights = load_weights()
    for m in moves:
        m["features"] = compute_features(state, m)
    
    move = choose_move(moves, weights, epsilon=0.1)
    if not move:
        print("[WARN] AI nie wybralo ruchu")
        return
    
    print(f"[INFO] Wybrany ruch: {move['type']} - {move['card'].rank}{move['card'].suit}")
    print()
    
    # Oblicz pozycje kliknięć
    card = move["card"]
    cx_local = card.x + card.w // 2
    cy_local = card.y + card.h // 2 + 10
    
    print(f"[DEBUG] Karta:")
    print(f"     Pozycja na screenshotcie: ({card.x}, {card.y})")
    print(f"     Rozmiar: {card.w}x{card.h}")
    print(f"     Srodek lokalny: ({cx_local}, {cy_local})")
    
    sx_logical = left + cx_local
    sy_logical = top + cy_local
    sx, sy = logical_to_physical(sx_logical, sy_logical)
    
    print(f"     Wspolrzedne logiczne: ({sx_logical}, {sy_logical})")
    print(f"     Wspolrzedne fizyczne: ({sx}, {sy})")
    print()
    
    # Narysuj na obrazie
    debug_img = screenshot_cv.copy()
    
    # Narysuj wszystkie znalezione karty
    for m in matches:
        x, y, w, h = m["x"], m["y"], m["w"], m["h"]
        cv2.rectangle(debug_img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(debug_img, f"{m['name']}", (x, y - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
    
    # Zaznacz kartę do kliknięcia na czerwono
    cv2.rectangle(debug_img, (card.x, card.y), (card.x + card.w, card.y + card.h), (0, 0, 255), 3)
    cv2.circle(debug_img, (cx_local, cy_local), 5, (0, 0, 255), -1)
    cv2.putText(debug_img, f"CLICK HERE: {card.rank}{card.suit}", 
               (card.x, card.y - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    
    # Jeśli to drag, zaznacz cel
    if move["type"] in ("tableau_to_tableau", "tableau_to_empty"):
        dst_col = move["to"][1]
        if 0 <= dst_col < len(col_centers):
            tx_local = col_centers[dst_col]
        else:
            tx_local = cx_local
        
        dst_cards = state.tableau[dst_col] if 0 <= dst_col < len(state.tableau) else []
        if dst_cards:
            bottom = dst_cards[-1]
            ty_local = bottom.y + bottom.h + 25
        else:
            ty_local = min_y_tableau + 30
        
        cv2.circle(debug_img, (tx_local, ty_local), 8, (255, 0, 0), -1)
        cv2.putText(debug_img, "DROP HERE", (tx_local - 30, ty_local - 15),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
        
        print(f"[DEBUG] Cel przeciagniecia:")
        print(f"     Pozycja lokalna: ({tx_local}, {ty_local})")
        tx_logical = left + tx_local
        ty_logical = top + ty_local
        tx, ty = logical_to_physical(tx_logical, ty_logical)
        print(f"     Wspolrzedne logiczne: ({tx_logical}, {ty_logical})")
        print(f"     Wspolrzedne fizyczne: ({tx}, {ty})")
    
    # Zapisz obraz debug
    debug_path = "debug_positions.png"
    cv2.imwrite(debug_path, debug_img)
    print()
    print(f"[OK] Obraz debug zapisany: {debug_path}")
    print(f"     Zielone ramki: wszystkie znalezione karty")
    print(f"     Czerwona ramka + kropka: miejsce klikniecia")
    print(f"     Niebieska kropka: miejsce upuszczenia (dla drag)")
    print()
    print("[INFO] Sprawdz obraz debug_positions.png aby zobaczyc czy pozycje sa poprawne")
    
    # Sprawdź czy pozycje są w zakresie ekranu
    screen_w, screen_h = pyautogui.size()
    print()
    print(f"[INFO] Sprawdzanie zakresu:")
    print(f"     Rozmiar ekranu: {screen_w}x{screen_h}")
    print(f"     Pozycja klikniecia: ({sx}, {sy})")
    if 0 <= sx < screen_w and 0 <= sy < screen_h:
        print(f"     [OK] Pozycja klikniecia jest w zakresie ekranu")
    else:
        print(f"     [ERROR] Pozycja klikniecia jest POZA zakresem ekranu!")
        print(f"            To moze byc przyczyna problemu!")

if __name__ == "__main__":
    debug_positions()

