# STATUS — Košnica Laser

## Poslednje urađeno
**0.1.1 (5.12.2026), QA 05.12** — popravljeno (testovi u oblaku, nije pokretano na Windows-u):
- L1 (P0): snaga van 0–100 % i brzina ≤ 0 se odbijaju u polju, na serveru (400 + poruka) i u pisaču (ranije 150 % → 50 % u `.rd`); vrednost van opsega iz `data/materials.json` → prazno polje.
- K2 (P0): Poništi/Ponovi dok je Panel otvoren ponovo pravi pregled; Sačuvaj upisuje baš posao sa Panela; ime fajla nije korak za Poništi.
- K3/PR2: „1.300“ u poljima = 1300 (ranije 1,3 mm).
- L12/PR1: Deinstaliraj vraća 200 i gasi app (ranije 500).
- Moduli: localguard 1.2, winsetup 1.5, update 1.5, appwindow 1.4 + `allow_foreground` pre `/api/show` (PR3).

**0.1.0 (4.12.2026)** — prva verzija, napravljena u oblaku, nije pokretana na Windows-u.

Radi (testovi u oblaku): uvoz slike/SVG, tekst, oblici, slojevi, materijali, Prag/Dithering, Poništi/Ponovi, pregled panela iz `.rd`, izvoz `.rd` (isti bajtovi kao proveren pisač), Podešavanja, dnevnik.

## Sledeće
1. Instalirati na računaru u radionici (`git clone` u `Desktop\VAJB\kosnica-laser`, `Install Kosnica Laser.vbs`) i proći prozor, ikonicu, „Sačuvaj kao“.
2. Probe na mašini: (a) tekst na šperu sa ogledalom isključenim — je li čitljiv; (b) fajl sa 4 sloja; (c) mala fotografija dithering-om; (d) samo sečenje.
3. Vrednosti za šper (test kao Test 1 za gumu) → `app/materials.json`.
4. PDF i DXF uvoz; šablon pečata (krug/pravougaonik + otisak + invertuj, margina 5, razmak 2, auto raspored).
5. Relativne komande u `.rd` (manji fajl; dithering pravi mnogo kratkih linija).

## Otvoreno
- **QA 05.12 L2 (P1)**: objekat van ploče — gravura se odseca na ploču, sečenje ne (negativni X u fajlu); Panel/Sačuvaj ne gledaju proveru „Izlazi van ploče“. Predlog: `JobError` u `job.build` za bilo koju tačku van ploče.
- **QA 05.12 L3 (P1)**: ploča 1400×1000 sa razmakom 0,08/0,1 (guma, šper) → 400 „Razmak linija je premali“ i za mali objekat (maska za celu ploču). Predlog: maska za okvir objekata sloja.
- **QA 05.12 L4 (P1)**: SVG sa dugim krivama → previše tačaka (`seg.length()` u px deljeno sa 0,2 mm, ~3,8× gušće), uvoz radi na petlji događaja pa server ne odgovara dok traje. Predlog: px→mm pre deljenja + gornja granica; `def import_file`.
- **QA 05.12 L14 (P1)**: SVG oblik sa rotacijom ili negativnom razmerom gubi `transform` (pogrešna veličina, npr. 5,29 umesto 20 mm). Predlog: `SPath(el) * el.transform`.
- **QA 05.12 K1 (P1)**: SVG `<line>` bez `fill` ide u Gravuru kao popuna i ne pravi ništa; oblik sa popunom i obrisom gubi obris. Predlog: grupa obrisa uvek kad ima `stroke`, otvorene putanje bez popune.
- Ogledalo za drvo (vidi SPECIFICATION „Nije provereno“).
- Licenca repoa (nije izabrana).
