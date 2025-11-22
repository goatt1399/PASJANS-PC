"""
Skrypt diagnostyczny do analizy problemu z detekcją kart.
Sprawdza screenshot, szablony i proponuje rozwiązania.
"""
import cv2
import numpy as np
import os
from pathlib import Path

def analyze_template(template_path):
    """Analizuje pojedynczy szablon"""
    img = cv2.imread(template_path)
    if img is None:
        return None
    
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 80, 160)
    
    return {
        "size": (w, h),
        "ratio": w / h if h > 0 else 0,
        "edges_count": np.count_nonzero(edges),
        "edges_density": np.count_nonzero(edges) / (w * h)
    }

def analyze_screenshot(screenshot_path):
    """Analizuje screenshot i szuka potencjalnych kart"""
    img = cv2.imread(screenshot_path)
    if img is None:
        print(f"[ERROR] Nie mozna wczytac screenshotu: {screenshot_path}")
        return None
    
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 80, 160)
    
    # Szukaj prostokątów które mogą być kartami
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    potential_cards = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 1000:  # Za małe
            continue
        
        x, y, w_rect, h_rect = cv2.boundingRect(cnt)
        ratio = w_rect / h_rect if h_rect > 0 else 0
        
        # Sprawdź czy proporcje pasują do karty (0.7-0.8)
        if 0.65 <= ratio <= 0.85:
            potential_cards.append({
                "x": x, "y": y, "w": w_rect, "h": h_rect,
                "ratio": ratio, "area": area
            })
    
    return {
        "size": (w, h),
        "edges_count": np.count_nonzero(edges),
        "potential_cards": potential_cards
    }

def test_template_matching(screenshot_path, template_path, min_scores=[0.5, 0.6, 0.7, 0.8]):
    """Testuje dopasowanie jednego szablonu do screenshotu"""
    screenshot = cv2.imread(screenshot_path)
    template = cv2.imread(template_path)
    
    if screenshot is None or template is None:
        return None
    
    # Konwersja do krawędzi
    screen_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
    screen_edges = cv2.Canny(screen_gray, 80, 160)
    
    templ_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    templ_edges = cv2.Canny(templ_gray, 80, 160)
    
    # Template matching
    result = cv2.matchTemplate(screen_edges, templ_edges, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
    
    best_matches = []
    for min_score in min_scores:
        locations = np.where(result >= min_score)
        count = len(list(zip(*locations[::-1])))
        if count > 0:
            best_matches.append((min_score, count, max_val))
    
    return {
        "max_score": max_val,
        "best_location": max_loc,
        "matches_by_threshold": best_matches
    }

def main():
    print("=" * 60)
    print("DIAGNOZA DETEKCJI KART")
    print("=" * 60)
    print()
    
    screenshot_path = "test_live_screenshot.png"
    templates_folder = "assets/cards"
    
    if not os.path.exists(screenshot_path):
        print(f"[ERROR] Screenshot nie istnieje: {screenshot_path}")
        return
    
    print("[1/4] Analiza screenshotu...")
    screen_info = analyze_screenshot(screenshot_path)
    if screen_info:
        print(f"      Rozmiar: {screen_info['size'][0]}x{screen_info['size'][1]} px")
        print(f"      Krawedzie: {screen_info['edges_count']} pikseli")
        print(f"      Potencjalne karty (prostokaty): {len(screen_info['potential_cards'])}")
        
        if screen_info['potential_cards']:
            print(f"\n      Najwieksze potencjalne karty:")
            sorted_cards = sorted(screen_info['potential_cards'], key=lambda x: x['area'], reverse=True)[:5]
            for i, card in enumerate(sorted_cards, 1):
                print(f"        {i}. Rozmiar: {card['w']}x{card['h']}, proporcje: {card['ratio']:.3f}, obszar: {card['area']}")
    
    print(f"\n[2/4] Analiza szablonow kart...")
    template_files = list(Path(templates_folder).glob("*.png"))[:5]  # Sprawdź pierwsze 5
    if not template_files:
        print(f"[ERROR] Brak szablonow w {templates_folder}")
        return
    
    print(f"      Znaleziono {len(list(Path(templates_folder).glob('*.png')))} szablonow")
    print(f"      Analizuje pierwsze 5 szablonow:")
    
    template_sizes = []
    for template_file in template_files:
        info = analyze_template(str(template_file))
        if info:
            template_sizes.append(info['size'])
            print(f"        {template_file.name}: {info['size'][0]}x{info['size'][1]}, ratio: {info['ratio']:.3f}")
    
    if template_sizes:
        avg_size = (np.mean([s[0] for s in template_sizes]), np.mean([s[1] for s in template_sizes]))
        print(f"\n      Sredni rozmiar szablonu: {avg_size[0]:.0f}x{avg_size[1]:.0f}")
    
    print(f"\n[3/4] Test dopasowania szablonu do screenshotu...")
    test_template = template_files[0]  # Użyj pierwszego szablonu
    match_info = test_template_matching(screenshot_path, str(test_template))
    
    if match_info:
        print(f"      Testowany szablon: {test_template.name}")
        print(f"      Najlepsze dopasowanie: {match_info['max_score']:.3f}")
        print(f"      Lokalizacja: {match_info['best_location']}")
        print(f"\n      Dopasowania dla roznych progow:")
        for min_score, count, max_val in match_info['matches_by_threshold']:
            print(f"        Próg {min_score:.2f}: {count} dopasowan (max: {max_val:.3f})")
    
    print(f"\n[4/4] Rekomendacje...")
    print(f"      " + "-" * 50)
    
    if screen_info and screen_info['potential_cards']:
        avg_card_size = np.mean([c['w'] for c in screen_info['potential_cards']]), np.mean([c['h'] for c in screen_info['potential_cards']])
        if template_sizes:
            avg_template_size = (np.mean([s[0] for s in template_sizes]), np.mean([s[1] for s in template_sizes]))
            scale_factor = avg_card_size[0] / avg_template_size[0] if avg_template_size[0] > 0 else 1.0
            print(f"      [INFO] Karty na ekranie sa ~{scale_factor:.2f}x wieksze/mniejsze niz szablony")
            if abs(scale_factor - 1.0) > 0.2:
                print(f"      [REKOMENDACJA] Uzyj skalowania: scales=[{scale_factor:.2f}]")
    
    if match_info and match_info['max_score'] < 0.5:
        print(f"      [WARN] Najlepsze dopasowanie jest bardzo niskie ({match_info['max_score']:.3f})")
        print(f"      [REKOMENDACJA] Szablony moga nie pasowac do kart w grze")
        print(f"      [REKOMENDACJA] Rozwaz wygenerowanie nowych szablonow z aktualnego screenshotu")
    elif match_info and match_info['max_score'] < 0.7:
        print(f"      [INFO] Najlepsze dopasowanie: {match_info['max_score']:.3f}")
        print(f"      [REKOMENDACJA] Obniz próg min_score do 0.60-0.65")
    else:
        print(f"      [OK] Dopasowanie wyglada dobrze")
    
    print(f"\n" + "=" * 60)
    print("DIAGNOZA ZAKONCZONA")
    print("=" * 60)

if __name__ == "__main__":
    main()

