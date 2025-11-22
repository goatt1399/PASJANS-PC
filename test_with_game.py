"""
Kompleksowy test bota z uruchomieniem gry.
Uruchamia grę, robi screenshot i testuje wszystkie komponenty.
"""
import time
import os
import sys
import cv2
from pathlib import Path

def test_full_pipeline():
    """Pełny test z uruchomieniem gry"""
    print("=" * 60)
    print("TEST BOTA Z URUCHOMIENIEM GRY")
    print("=" * 60)
    print()
    
    game_path = r"C:\Users\spupi\Desktop\Pasjans.lnk"
    
    if not os.path.exists(game_path):
        print(f"[ERROR] Nie znaleziono skrotu gry: {game_path}")
        return 1
    
    print(f"[1/5] Uruchamianie gry...")
    print(f"      Sciezka: {game_path}")
    
    try:
        from launcher import launch_shortcut
        launch_shortcut(game_path)
        print(f"      Czekam 10 sekund na start gry...")
        time.sleep(10)
        print(f"[OK] Gra uruchomiona")
    except Exception as e:
        print(f"[ERROR] Blad uruchamiania gry: {e}")
        return 1
    
    print(f"\n[2/5] Wyszukiwanie okna gry...")
    try:
        from utils import find_window_by_title, focus_window, get_window_region
        
        win = None
        for title in ('pasjans', 'solitaire', 'pasjansa', 'Pasjans'):
            win = find_window_by_title(title)
            if win:
                print(f"      Znaleziono okno: {win.title}")
                break
        
        if not win:
            print(f"[WARN] Nie znaleziono okna po tytule - uzywam calego ekranu")
            region = None
        else:
            focus_window(win)
            time.sleep(0.5)
            region = get_window_region(win)
            print(f"      Region okna: {region}")
    except Exception as e:
        print(f"[WARN] Blad wyszukiwania okna: {e}")
        region = None
    
    print(f"\n[3/5] Robienie screenshotu...")
    try:
        import pyautogui
        from PIL import ImageGrab
        
        if region:
            left, top, width, height = region
            bbox = (left, top, left + width, top + height)
            screenshot = ImageGrab.grab(bbox=bbox)
        else:
            screenshot = pyautogui.screenshot()
        
        screenshot_path = "test_live_screenshot.png"
        screenshot.save(screenshot_path)
        print(f"      Screenshot zapisany: {screenshot_path}")
        print(f"      Rozmiar: {screenshot.size[0]}x{screenshot.size[1]} px")
    except Exception as e:
        print(f"[ERROR] Blad robienia screenshotu: {e}")
        return 1
    
    print(f"\n[4/5] Detekcja kart na screenshotcie...")
    try:
        from cv_utils import find_cards_on_board, draw_matches
        
        img = cv2.imread(screenshot_path)
        if img is None:
            print(f"[ERROR] Nie mozna wczytac obrazu")
            return 1
        
        templates_folder = "assets/cards" if os.path.isdir("assets/cards") else "assets"
        print(f"      Uzywam szablonow z: {templates_folder}")
        
        # Próbuj z różnymi progami
        matches = []
        for min_score in [0.75, 0.70, 0.65]:
            matches = find_cards_on_board(img, templates_folder=templates_folder, min_score=min_score)
            if matches:
                print(f"      Znaleziono {len(matches)} kart (próg: {min_score})")
                break
        
        if not matches:
            print(f"[WARN] Nie znaleziono kart na screenshotcie")
            print(f"       (moze gra nie jest jeszcze wczytana lub karty maja inny styl)")
        else:
            print(f"[OK] Znaleziono {len(matches)} kart!")
            
            # Zapisz obraz z zaznaczonymi kartami
            debug_path = "test_live_debug.png"
            draw_matches(img, matches, out_path=debug_path)
            print(f"      Obraz z zaznaczonymi kartami: {debug_path}")
            
            # Pokaż przykładowe karty
            print(f"\n      Przykładowe znalezione karty:")
            for i, m in enumerate(matches[:10]):
                print(f"        {i+1}. {m['name']} - ({m['x']}, {m['y']}), score: {m['score']:.3f}")
    except Exception as e:
        print(f"[ERROR] Blad detekcji: {e}")
        import traceback
        traceback.print_exc()
        matches = []
    
    print(f"\n[5/5] Test logiki gry...")
    if matches:
        try:
            from solver import build_state_from_matches
            from moves import generate_all_moves
            from ai_policy import load_weights, choose_move
            
            print(f"      Budowanie stanu gry z {len(matches)} kart...")
            state = build_state_from_matches(matches)
            
            print(f"      Stan gry:")
            print(f"        - Kolumny tableau: {len(state.tableau)}")
            total_cards = sum(len(col) for col in state.tableau)
            print(f"        - Lacznie kart w tableau: {total_cards}")
            
            print(f"      Generowanie mozliwych ruchow...")
            moves_list = generate_all_moves(state)
            print(f"        - Znaleziono {len(moves_list)} mozliwych ruchow")
            
            if moves_list:
                weights = load_weights()
                best_move = choose_move(state, moves_list, weights)
                if best_move:
                    card = best_move["card"]
                    print(f"      AI wybralo najlepszy ruch:")
                    print(f"        - Typ: {best_move['type']}")
                    print(f"        - Karta: {card.rank}{card.suit}")
                    print(f"[OK] Logika gry dziala poprawnie!")
                else:
                    print(f"[WARN] AI nie wybralo zadnego ruchu")
            else:
                print(f"[INFO] Brak mozliwych ruchow w obecnym stanie")
        except Exception as e:
            print(f"[ERROR] Blad testu logiki: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"[SKIP] Pomijam test logiki - brak wykrytych kart")
    
    print(f"\n" + "=" * 60)
    print("TEST ZAKONCZONY")
    print("=" * 60)
    print(f"\nScreenshoty zapisane:")
    print(f"  - {screenshot_path}")
    if matches:
        print(f"  - test_live_debug.png (z zaznaczonymi kartami)")
    
    return 0


if __name__ == "__main__":
    try:
        sys.exit(test_full_pipeline())
    except KeyboardInterrupt:
        print("\n\n[INFO] Test przerwany przez uzytkownika")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Nieoczekiwany blad: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

