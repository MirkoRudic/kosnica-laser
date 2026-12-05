Važe pravila iz `D:\VAJB\vajb-osnova\RULES.md` (repo MirkoRudic/vajb-osnova). Ovde su arhitektura, zamke i izuzeci. Šta app radi iz ugla korisnika: `SPECIFICATION.md` — svaka izmena ponašanja prvo tamo. Dokle smo stigli: `STATUS.md`. Šta je probano: `ATTEMPTS.md`. Istorija znanja o mašini i formatu: `vajb-osnova/docs/KOSNICA_LASER_PREDAJA.md`.

# Košnica Laser

Lokalna app za CO2 laser u radionici Ožiljak (MBL GS1410C, kontroler Ruida): slika / SVG / tekst / oblici → slojevi → `.rd` fajl za USB.
Port **8803**, folder na računaru u radionici `Desktop\VAJB\kosnica-laser`, repo `MirkoRudic/kosnica-laser`, Python u `.venv`.

## Arhitektura
- `KosnicaLaser.pyw` — pokretač, prepisan iz PDFactory.pyw (sopstveni prozor `appwindow`, Edge `--app` rezerva, ikonica pored sata, `--tiho`, `--restart`, `--instaliraj`). Bez veze sa ekstenzijama fajlova.
- `app/main.py` — FastAPI. Stanje servera: samo slike u `data/images/<id>.png` (sive, učitane jednom, `IMG_CACHE`). Ceo posao (ploča, slojevi, objekti) živi u prozoru (`localStorage` `kosnica-laser.ws`, UI16) i šalje se celom na `/api/panel` i `/api/export`.
- `app/laser/rd.py` — pisanje i čitanje Ruida `.rd`. Pisač je bajt-u-bajt isti kao `vajb-osnova/moduli/laser/rdpis.py` (kojim su napravljeni RDB.rd i A4PECAT2.rd koje mašina radi) — `tests/test_core.py` to proverava. Boja sloja u fajlu: 0xBBGGRR u 5×7 bita.
- `app/laser/job.py` — posao → slojevi za `rd.write`. Gravura (`image`, `fill`) = maska piksela na razmaku sloja → vodoravne linije napred-nazad; vektor (`line`, `cut`) = obrisi. Uvoz SVG (svgelements, CSS px → mm). Tekst: font `assets/fonts/Inter-SemiBold.otf`, crni okvir slova se rasteže u okvir objekta (isto radi prozor preko `measureText`).
- **Ogledalo**: `mirror=True` piše (x, y), `False` piše (W − x, y). Panel u app crta fajl preslikan levo-desno (`drawPanel`), jer je tako izgledalo na pravom panelu (A4PECAT/A4PECAT2, 3.12.2026).
- Pregled panela se crta iz napisanog i ponovo pročitanog `.rd` (`/api/panel` → `rd.parse`), ne iz crteža.
- `app/materials.json` — materijali u repou (F7); `data/materials.json` ih dopunjava/menja. Vrednosti bez testa su `null` → u app prazno polje i crvena provera.
- `app/static/app.js` — ceo UI: Dizajn (ploča u SVG-u, mm), Panel (canvas), Podešavanja (settingsnav), Poništi/Ponovi (snimci stanja).
- Moduli iz `vajb-osnova/moduli/` kopirani (applog, appwindow, hardexit, localguard, runlock, settings, tempdir, update, version, winsetup, selfupdate, static/*).

## Odluka o budućnosti (3.12.2026)
- Lice je u JS, Python je samo jezgro (`app/laser/`) sa jasnim ulazom (posao kao JSON) i izlazom (`.rd` bajtovi). Plan: kasnije verzija u pregledaču na sajtu Ožiljka — prepisuje se samo jezgro u JS, a `tests/golden/*.json` → `*.rd` moraju dati iste bajtove.

## Zamke (izmereno)
- Pillow `ImageDraw.polygon` boji i ivične piksele: pravougaonik 40 mm na 0,5 mm je imao 81 piksel umesto 80 (linija gravure 0,5 mm preko ivice). `_fill` zato sam računa preseke po sredini reda (par-nepar, rupe u slovima ostaju).
- Obrisi više objekata u istom sloju se spajaju sa OR (XOR bi brisao preklapanje).
- `tempdir` prazni `data/tmp` pri startu servera — test fajlovi ne smeju tamo (`tests/test.svg`).
- `.rd` snaga je 14 bita: 150 % se tiho upiše kao 50 %, −10 % kao 90 % (QA 05.12). Opseg (snaga 0–100, brzina i razmak > 0) proveravaju polje (`valueOk`), `job.check_layer` i `rd.p14`/`rd.write` — sva tri puta ostaju.
- Panel i Sačuvaj: `changed()` u režimu Panel ponovo pravi pregled; `exportRd` šalje `panelJob` (posao koji Panel pokazuje), nikad `S` posle izmene.
- Brojevi iz polja samo kroz `parseNum` (par `formatNumber`, T3): „1.300“ = 1300, „0.08“ = 0,08.
- Ime fajla do 8 znakova bez kvačica (panel; „File is not exist“ sa „č“ u putanji).

## Izuzeci od pravila
- P8 (installer) još nije napravljen — app se za sada pokreće iz git kopije (`Install Kosnica Laser.vbs`).

## Testovi
`python tests/test_core.py` (jezgro, zlatni fajl), `python tests/test_api.py` (server preko TestClient: opseg snage/brzine, materijali, Deinstaliraj, localguard, update, pokretač), `python tests/ui_qa_test.py` (Playwright: polje snage, Poništi na Panelu, brojevi „1.300“), `python tests/ui_test.py` (Playwright, svoj server: dodavanje, Poništi/Ponovi, Prag, prevlačenje, Panel, čuvanje, Podešavanja, dnevnik, Ugasi, osvežavanje, uzak prozor; slike u `data/ui_shots`).
