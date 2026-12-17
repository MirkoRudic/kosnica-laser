# STATUS — Košnica Laser

**0.1.0 (4.12.2026)** — prva verzija, napravljena u oblaku, nije pokretana na Windows-u.
**0.1.2 (14.12.2026)** — Instalacija git kopije po P14: `Install Kosnica Laser.vbs` + `install.pyw` (modul `moduli/install/`) (opšti modul napravljen iz ovog; popravljeno `ZatvoriHandle` → `CloseHandle`, zbog čega drugi dvoklik nije dovodio prozor instalacije napred). Nije pokretano na Windows-u (ne znam da li radi dok Mirko ne proba).
**0.1.3 (17.12.2026, grana `ui33-37`)** — RULES_UI UI33–UI37: base.css 1.10 (slojevi `--raised`, krive, smanjen pokret, UI27), pill.js (Dizajn/Panel), hold.js (brisanje dnevnika), prekidač se izduži pa sleti, dnevnik ostaje za obeležavanje. Proba u Chrome-u (Linux), `ui_test.py` prolazi; na Windows-u nije provereno.

Radi (testovi u oblaku): uvoz slike/SVG, tekst, oblici, slojevi, materijali, Prag/Dithering, Poništi/Ponovi, pregled panela iz `.rd`, izvoz `.rd` (isti bajtovi kao proveren pisač), Podešavanja, dnevnik.

## Sledeće
1. Instalirati na računaru u radionici (`git clone` u `Desktop\VAJB\kosnica-laser`, `Install Kosnica Laser.vbs`) i proći prozor, ikonicu, „Sačuvaj kao“.
2. Probe na mašini: (a) tekst na šperu sa ogledalom isključenim — je li čitljiv; (b) fajl sa 4 sloja; (c) mala fotografija dithering-om; (d) samo sečenje.
3. Vrednosti za šper (test kao Test 1 za gumu) → `app/materials.json`.
4. PDF i DXF uvoz; šablon pečata (krug/pravougaonik + otisak + invertuj, margina 5, razmak 2, auto raspored).
5. Relativne komande u `.rd` (manji fajl; dithering pravi mnogo kratkih linija).

## Otvoreno
- Ogledalo za drvo (vidi SPECIFICATION „Nije provereno“).
- Licenca repoa (nije izabrana).
