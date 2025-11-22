"""
Skrypt testowy do sprawdzenia działania bota pasjansa.
Testuje wszystkie główne komponenty bez uruchamiania gry.
"""
import os
import sys
import cv2
from pathlib import Path

def test_imports():
    """Test 1: Sprawdzenie czy wszystkie moduły się importują"""
    print("=" * 60)
    print("TEST 1: Importy modułów")
    print("=" * 60)
    try:
        import bot
        import launcher
        import utils
        import cv_utils
        import game_state
        import moves
        import solver
        import ai_policy
        print("[OK] Wszystkie moduly zaimportowane poprawnie")
        return True
    except Exception as e:
        print(f"[ERROR] Blad importu: {e}")
        return False


def test_card_detection(screenshot_path):
    """Test 2: Detekcja kart na screenshotcie"""
    print("\n" + "=" * 60)
    print("TEST 2: Detekcja kart")
    print("=" * 60)
    print(f"Testowanie na: {screenshot_path}")
    
    if not os.path.exists(screenshot_path):
        print(f"[ERROR] Plik nie istnieje: {screenshot_path}")
        return False
    
    try:
        from cv_utils import find_cards_on_board, draw_matches
        
        img = cv2.imread(screenshot_path)
        if img is None:
            print(f"[ERROR] Nie mozna wczytac obrazu: {screenshot_path}")
            return False
        
        print(f"Obraz wczytany: {img.shape[1]}x{img.shape[0]} px")
        
        # Sprawdź czy folder z szablonami istnieje
        templates_folders = ["assets/cards", "assets"]
        templates_folder = None
        for tf in templates_folders:
            if os.path.isdir(tf):
                templates_folder = tf
                break
        
        if not templates_folder:
            print("[ERROR] Nie znaleziono folderu z szablonami kart")
            return False
        
        print(f"Używam szablonów z: {templates_folder}")
        
        matches = find_cards_on_board(img, templates_folder=templates_folder, min_score=0.85)
        
        print(f"Znaleziono {len(matches)} kart")
        
        if matches:
            print("\nPrzykładowe znalezione karty:")
            for i, m in enumerate(matches[:5]):  # Pokaż pierwsze 5
                print(f"  {i+1}. {m['name']} - pozycja ({m['x']}, {m['y']}), score: {m['score']:.3f}")
            
            # Zapisz obraz z zaznaczonymi kartami
            debug_path = "test_debug_matches.png"
            draw_matches(img, matches, out_path=debug_path)
            print(f"\n[OK] Obraz z zaznaczonymi kartami zapisany: {debug_path}")
            return True
        else:
            print("[WARN] Nie znaleziono kart (moze byc normalne jesli screenshot nie zawiera gry)")
            return True  # To nie jest błąd, może po prostu nie ma kart na tym screenshotcie
    
    except Exception as e:
        print(f"[ERROR] Blad detekcji: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_game_state(matches):
    """Test 3: Budowanie stanu gry z dopasowań"""
    print("\n" + "=" * 60)
    print("TEST 3: Budowanie stanu gry")
    print("=" * 60)
    
    if not matches:
        print("[WARN] Brak dopasowan - pomijam test stanu gry")
        return True
    
    try:
        from solver import build_state_from_matches
        from game_state import GameState, Card
        
        state = build_state_from_matches(matches)
        
        print(f"Zbudowano stan gry:")
        print(f"  - Kolumny tableau: {len(state.tableau)}")
        for i, col in enumerate(state.tableau):
            print(f"    Kolumna {i}: {len(col)} kart")
            if col:
                print(f"      Górna karta: {col[-1].rank}{col[-1].suit}")
        
        print(f"  - Fundamenty: {len(state.foundations)}")
        for suit, pile in state.foundations.items():
            if pile:
                print(f"    {suit}: {len(pile)} kart")
        
        print("[OK] Stan gry zbudowany poprawnie")
        return True, state
    
    except Exception as e:
        print(f"[ERROR] Blad budowania stanu: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_moves(state):
    """Test 4: Generowanie możliwych ruchów"""
    print("\n" + "=" * 60)
    print("TEST 4: Generowanie ruchów")
    print("=" * 60)
    
    if state is None:
        print("[WARN] Brak stanu gry - pomijam test ruchow")
        return True
    
    try:
        from moves import generate_all_moves
        
        moves_list = generate_all_moves(state)
        
        print(f"Wygenerowano {len(moves_list)} możliwych ruchów:")
        
        move_types = {}
        for move in moves_list:
            move_type = move["type"]
            move_types[move_type] = move_types.get(move_type, 0) + 1
        
        for move_type, count in move_types.items():
            print(f"  - {move_type}: {count}")
        
        if moves_list:
            print("\nPrzykładowe ruchy:")
            for i, move in enumerate(moves_list[:3]):
                card = move["card"]
                print(f"  {i+1}. {move['type']}: {card.rank}{card.suit} z {move['from']}")
        
        print("[OK] Ruchy wygenerowane poprawnie")
        return True
    
    except Exception as e:
        print(f"[ERROR] Blad generowania ruchow: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ai_policy(state, moves_list):
    """Test 5: AI policy - wybór ruchu"""
    print("\n" + "=" * 60)
    print("TEST 5: AI Policy")
    print("=" * 60)
    
    if state is None or not moves_list:
        print("[WARN] Brak stanu lub ruchow - pomijam test AI")
        return True
    
    try:
        from ai_policy import load_weights, choose_move, compute_features
        
        weights = load_weights()
        print(f"Wagi AI załadowane: {list(weights.keys())}")
        
        if moves_list:
            # Oblicz cechy dla pierwszego ruchu
            features = compute_features(state, moves_list[0])
            print(f"\nCechy przykładowego ruchu: {list(features.keys())}")
            
            # Wybierz najlepszy ruch
            best_move = choose_move(state, moves_list, weights)
            if best_move:
                card = best_move["card"]
                print(f"\n[OK] AI wybralo ruch: {best_move['type']} - {card.rank}{card.suit}")
            else:
                print("[WARN] AI nie wybralo zadnego ruchu")
        
        return True
    
    except Exception as e:
        print(f"[ERROR] Blad AI policy: {e}")
        import traceback
        traceback.print_exc()
        return False


def find_test_screenshot():
    """Znajdź screenshot do testów"""
    captures_dir = Path("captures")
    if captures_dir.exists():
        screenshots = list(captures_dir.glob("*.png"))
        if screenshots:
            # Wybierz najnowszy
            return str(max(screenshots, key=lambda p: p.stat().st_mtime))
    
    # Fallback do screenshot_test.png
    if os.path.exists("screenshot_test.png"):
        return "screenshot_test.png"
    
    return None


def main():
    print("\n" + "=" * 60)
    print("TEST BOTA PASJANSA")
    print("=" * 60)
    print()
    
    results = {}
    
    # Test 1: Importy
    results["imports"] = test_imports()
    
    if not results["imports"]:
        print("\n[ERROR] Testy przerwane - bledy importu")
        return
    
    # Test 2: Detekcja kart
    screenshot = find_test_screenshot()
    if screenshot:
        results["detection"] = test_card_detection(screenshot)
        
        # Jeśli detekcja działa, wczytaj dopasowania dla dalszych testów
        matches = []
        if results["detection"]:
            try:
                from cv_utils import find_cards_on_board
                img = cv2.imread(screenshot)
                templates_folder = "assets/cards" if os.path.isdir("assets/cards") else "assets"
                matches = find_cards_on_board(img, templates_folder=templates_folder, min_score=0.85)
            except:
                pass
    else:
        print("\n[WARN] Nie znaleziono screenshotu do testow")
        results["detection"] = False
        matches = []
    
    # Test 3: Stan gry
    if matches:
        success, state = test_game_state(matches)
        results["game_state"] = success
    else:
        state = None
        results["game_state"] = True  # Nie jest błędem jeśli nie ma kart
    
    # Test 4: Ruchy
    if state:
        from moves import generate_all_moves
        moves_list = generate_all_moves(state)
        results["moves"] = test_moves(state)
    else:
        moves_list = []
        results["moves"] = True
    
    # Test 5: AI
    results["ai"] = test_ai_policy(state, moves_list)
    
    # Podsumowanie
    print("\n" + "=" * 60)
    print("PODSUMOWANIE TESTOW")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name.upper():20s}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "=" * 60)
    if all_passed:
        print("[OK] WSZYSTKIE TESTY PRZESZLY POMYSLNIE!")
    else:
        print("[WARN] NIEKTORE TESTY NIE PRZESZLY")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

