"""
Test ulepszonej detekcji z parametrami zdiagnozowanymi przez diagnose_detection.py
"""
import cv2
import os
from cv_utils import find_cards_on_board, draw_matches

def test_improved_detection():
    screenshot_path = "test_live_screenshot.png"
    
    if not os.path.exists(screenshot_path):
        print(f"[ERROR] Screenshot nie istnieje: {screenshot_path}")
        return
    
    print("=" * 60)
    print("TEST ULEPSZONEJ DETEKCJI")
    print("=" * 60)
    print()
    
    img = cv2.imread(screenshot_path)
    if img is None:
        print(f"[ERROR] Nie mozna wczytac obrazu")
        return
    
    templates_folder = "assets/cards"
    
    print("[INFO] Diagnoza wykazala:")
    print("  - Karty na ekranie sa ~0.79x mniejsze niz szablony")
    print("  - Najlepsze dopasowanie bylo niskie (0.333)")
    print("  - Rekomendacja: uzyj skalowania i nizszych progow")
    print()
    
    # Test z różnymi parametrami
    test_configs = [
        {"scales": [0.79], "min_score": 0.50, "name": "Skala 0.79, próg 0.50"},
        {"scales": [0.75, 0.80, 0.85], "min_score": 0.45, "name": "Skale 0.75-0.85, próg 0.45"},
        {"scales": [0.7, 0.75, 0.8, 0.85, 0.9], "min_score": 0.40, "name": "Szerszy zakres skal, próg 0.40"},
        {"scales": [1.0], "min_score": 0.30, "name": "Bez skalowania, bardzo niski próg 0.30"},
    ]
    
    best_result = None
    best_count = 0
    
    for config in test_configs:
        print(f"\nTest: {config['name']}")
        print("-" * 60)
        
        try:
            matches = find_cards_on_board(
                img,
                templates_folder=templates_folder,
                min_score=config["min_score"],
                scales=config["scales"]
            )
            
            print(f"  Znaleziono: {len(matches)} kart")
            
            if matches:
                print(f"  Przykładowe karty:")
                for i, m in enumerate(matches[:5]):
                    print(f"    {i+1}. {m['name']} - ({m['x']}, {m['y']}), score: {m['score']:.3f}")
            
            if len(matches) > best_count:
                best_count = len(matches)
                best_result = (config, matches)
        
        except Exception as e:
            print(f"  [ERROR] {e}")
    
    print("\n" + "=" * 60)
    print("PODSUMOWANIE")
    print("=" * 60)
    
    if best_result:
        config, matches = best_result
        print(f"\nNajlepszy wynik: {config['name']}")
        print(f"Znaleziono {len(matches)} kart")
        
        # Zapisz obraz z zaznaczonymi kartami
        debug_path = "test_improved_debug.png"
        draw_matches(img, matches, out_path=debug_path)
        print(f"\nObraz z zaznaczonymi kartami zapisany: {debug_path}")
        
        # Pokaż statystyki
        if matches:
            scores = [m['score'] for m in matches]
            print(f"\nStatystyki dopasowan:")
            print(f"  Sredni score: {sum(scores)/len(scores):.3f}")
            print(f"  Min score: {min(scores):.3f}")
            print(f"  Max score: {max(scores):.3f}")
            
            # Sprawdź czy są różne karty
            card_names = set(m['name'] for m in matches)
            print(f"  Unikalne karty: {len(card_names)}")
            print(f"  Przykłady: {', '.join(list(card_names)[:10])}")
    else:
        print("\n[WARN] Nie znaleziono zadnych kart z zadna konfiguracja")
        print("       Mozliwe, ze:")
        print("       1. Gra nie jest jeszcze wczytana")
        print("       2. Szablony nie pasuja do stylu kart w grze")
        print("       3. Trzeba wygenerowac nowe szablony z aktualnego screenshotu")

if __name__ == "__main__":
    test_improved_detection()

