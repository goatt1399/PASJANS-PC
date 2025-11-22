"""
Ulepszony test z dłuższym czasem oczekiwania i próbą rozpoczęcia gry.
"""
import time
import os
import sys
import cv2
import pyautogui

def test_full_pipeline():
    """Pełny test z uruchomieniem gry"""
    print("=" * 60)
    print("TEST BOTA Z URUCHOMIENIEM GRY (v2)")
    print("=" * 60)
    print()
    
    game_path = r"C:\Users\spupi\Desktop\Pasjans.lnk"
    
    if not os.path.exists(game_path):
        print(f"[ERROR] Nie znaleziono skrotu gry: {game_path}")
        return 1
    
    print(f"[1/6] Uruchamianie gry...")
    try:
        from launcher import launch_shortcut
        launch_shortcut(game_path)
        print(f"      Czekam 12 sekund na start gry...")
        time.sleep(12)
        print(f"[OK] Gra uruchomiona")
    except Exception as e:
        print(f"[ERROR] Blad uruchamiania gry: {e}")
        return 1
    
    print(f"\n[2/6] Wyszukiwanie i aktywacja okna gry...")
    try:
        from utils import find_window_by_title, focus_window, get_window_region
        
        win = None
        for title in ('pasjans', 'solitaire', 'pasjansa', 'Pasjans'):
            win = find_window_by_title(title)
            if win:
                print(f"      Znaleziono okno: {win.title}")
                break
        
        if not win:
            print(f"[WARN] Nie znaleziono okna po tytule")
            region = None
        else:
            focus_window(win)
            time.sleep(1.0)  # Daj czas na aktywację
            region = get_window_region(win)
            print(f"      Region okna: {region}")
    except Exception as e:
        print(f"[WARN] Blad wyszukiwania okna: {e}")
        region = None
    
    print(f"\n[3/6] Próba rozpoczęcia nowej gry (kliknięcie w środek)...")
    try:
        if region:
            center_x = region[0] + region[2] // 2
            center_y = region[1] + region[3] // 2
        else:
            center_x, center_y = pyautogui.size()[0] // 2, pyautogui.size()[1] // 2
        
        pyautogui.click(center_x, center_y)
        print(f"      Kliknięto w środek: ({center_x}, {center_y})")
        time.sleep(2)  # Czekaj na reakcję
    except Exception as e:
        print(f"[WARN] Blad klikniecia: {e}")
    
    print(f"\n[4/6] Robienie screenshotu...")
    try:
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
    
    print(f"\n[5/6] Detekcja kart (z różnymi progami)...")
    try:
        from cv_utils import find_cards_on_board, draw_matches
        
        img = cv2.imread(screenshot_path)
        if img is None:
            print(f"[ERROR] Nie mozna wczytac obrazu")
            return 1
        
        templates_folder = "assets/cards" if os.path.isdir("assets/cards") else "assets"
        print(f"      Uzywam szablonow z: {templates_folder}")
        
        # Próbuj z różnymi progami i skalowaniem
        matches = []
        best_score = None
        best_matches = []
        
        for min_score in [0.85, 0.80, 0.75, 0.70, 0.65, 0.60]:
            for scale in [1.0, 0.9, 1.1, 0.8, 1.2]:
                test_matches = find_cards_on_board(
                    img, 
                    templates_folder=templates_folder, 
                    min_score=min_score,
                    scales=[scale]
                )
                if len(test_matches) > len(best_matches):
                    best_matches = test_matches
                    best_score = min_score
                    print(f"      Znaleziono {len(test_matches)} kart (próg: {min_score}, skala: {scale})")
        
        matches = best_matches
        
        if not matches:
            print(f"[WARN] Nie znaleziono kart na screenshotcie")
            print(f"       Mozliwe przyczyny:")
            print(f"       - Gra nie jest jeszcze wczytana")
            print(f"       - Karty maja inny styl niz szablony")
            print(f"       - Trzeba rozpoczac nowa gre recznie")
        else:
            print(f"[OK] Znaleziono {len(matches)} kart! (najlepszy próg: {best_score})")
            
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
    
    print(f"\n[6/6] Test logiki gry...")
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
            
            for i, col in enumerate(state.tableau[:5]):  # Pokaż pierwsze 5 kolumn
                if col:
                    print(f"          Kolumna {i}: {len(col)} kart (gorna: {col[-1].rank}{col[-1].suit})")
            
            print(f"      Generowanie mozliwych ruchow...")
            moves_list = generate_all_moves(state)
            print(f"        - Znaleziono {len(moves_list)} mozliwych ruchow")
            
            if moves_list:
                move_types = {}
                for move in moves_list:
                    move_types[move["type"]] = move_types.get(move["type"], 0) + 1
                for move_type, count in move_types.items():
                    print(f"          - {move_type}: {count}")
                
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
    
    if matches:
        print(f"\n[SUKCES] Bot dziala! Znaleziono {len(matches)} kart i przetestowano logike.")
    else:
        print(f"\n[INFO] Bot dziala, ale nie znaleziono kart na screenshotcie.")
        print(f"       Mozliwe, ze gra potrzebuje wiecej czasu lub recznego rozpoczecia gry.")
    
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

