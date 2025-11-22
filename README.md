# Pasjans Bot

Prosty prototyp bota do gry Pasjans.

Cel: uruchomić skrót `C:\Users\spupi\Desktop\Pasjans.lnk`, zrobić screenshot i wykonać proste kliknięcie (punkt startowy do dalszej automatyzacji).

Wymagania: Windows, Python 3.8+.

Szybki start (PowerShell):

```powershell
cd "C:\Users\spupi\Desktop\THE PROJECT\PASJANS NA PC"
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Uruchomienie prostego testu (wywołuje skrót i klika środek ekranu):

```powershell
python bot.py --launch --path "C:\Users\spupi\Desktop\Pasjans.lnk" --wait 8

Detekcja okna i dopasowanie wzorców (katalog `assets/` powinien zawierać obrazy kart):

```powershell
python bot.py --detect
```

Tworzenie szablonów (interaktywnie z istniejącego screenshotu):

```powershell
python template_capture.py screenshot_test.png --out assets
```

Po zapisaniu kilku szablonów w `assets/` uruchom ponownie:

```powershell
python bot.py --detect
```

Tryb debug: `cv_utils.draw_matches` zapisze obraz z narysowanymi prostokątami znalezionych dopasowań.
```

Pliki główne:
- `launcher.py` — uruchamia skrót i czeka na start gry.
- `bot.py` — robi screenshot i wykonuje proste kliknięcie; baza do dalszej logiki CV.

Następne kroki:
- dodać szablony kart w `assets/` i implementować detekcję w `bot.py` (OpenCV)
- napisać solver ruchów i strategię gry
