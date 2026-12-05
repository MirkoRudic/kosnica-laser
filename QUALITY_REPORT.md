# Košnica Laser — QUALITY REPORT

## Dopuna 05.12.2026 — popravke na grani `qa-2026-12-05` → **0.1.1**
Mirko je tražio popravku. Svaka popravka ima test koji pada bez nje (`tests/test_core.py`, `tests/test_api.py`, `tests/ui_qa_test.py`). Na `main` ništa nije išlo.
- **L1 (P0)** snaga van 0–100 % i brzina ≤ 0: polje ih ne prima, server vraća 400 sa porukom („Sloj X: snaga mora biti 0–100 %, brzina veća od 0.“), pisač `.rd` baca grešku umesto tihog prelivanja; vrednost van opsega u `data/materials.json` postaje prazna (crvena provera).
- **K2 (P0)** Poništi/Ponovi dok je Panel otvoren ponovo pravi pregled; Sačuvaj upisuje baš posao koji Panel pokazuje; ime fajla više nije korak za Poništi.
- **K3 = PR2 (P1)** „1.300“ u poljima = 1300 (jedan `parseNum`, T3); „0.08“ i dalje 0,08.
- **L12 = PR1 (P1)** Deinstaliraj vraća 200 i gasi app (kao PDFactory fa2be52).
- **PR3 (P1)** appwindow 1.4 + `allow_foreground` pre `/api/show` (ponašanje prozora samo ručno na Windows-u). Uz to localguard 1.2 (B1), winsetup 1.5, update 1.5.
- **Ostalo otvoreno (P1):** L2, L3, L4, L14, K1 — u `STATUS.md` → Otvoreno; P2 spisak ispod nepromenjen.

---

## Pregled stanja: Košnica Laser — pregled stanja (R20), 05.12.2026

**Pokrivenost 134/134 (OK 81, NALAZ 35, NE MOŽE 18).** Verzija 0.1.0 (`main`, b2f8162). Nezavršena app → samo pregled, **bez popravki**. Ovaj fajl stoji u vajb-osnova jer ova sesija nije imala pravo upisa u repo `kosnica-laser`; prebaciti u `kosnica-laser/QUALITY_REPORT.md` i nalaze u `STATUS.md` → Otvoreno. Popis sa statusima: `kosnica-laser-QUALITY_COVERAGE.md` pored ovog fajla.

| Pregledača | Nalaza | P0 | P1 | P2 | Potvrđeno |
|---|---|---|---|---|---|
| 5 uglova (korisnik; logika+bezbednost; pravila+dokumentacija) | 39 | 2 | 10 | 27 | 11 od 11 (9 uzroka) |

## Potvrđeno, redom po važnosti
1. **L1 (P0)** snaga van 0–100 % se u `.rd` tiho pretvori u drugu (150 → 50, −10 → 90); negativna brzina ide u fajl. Ni polje ni server ne proveravaju (`rd.p14`).
2. **K2 (P0)** Ctrl+Z dok je Panel otvoren: Panel pokazuje stari posao, a „Sačuvaj .rd“ upiše drugi (500 B umesto 7.419 B).
3. **K3 = PR2 (P1)** „1.400“ posle izmene u „1.300“ postaje 1,3 mm (`parseDec`, app.js:17) — ploča i brzina.
4. **L2 (P1)** delimično van ploče: gravura se odseče, sečenje ide na negativan X; izvoz se ne blokira.
5. **L14 (P1)** SVG rect/krug sa `scale(-1,1)` ili `rotate` dobija pogrešnu veličinu i gubi rotaciju (job.py:267).
6. **K1 (P1)** SVG `<line>` bez `fill="none"` ide u Gravuru i nestaje; crveni obris oblika sa popunom se gubi (job.py:294).
7. **L4 (P1)** SVG sa krivama: korak 0,2 px umesto 0,2 mm, uvoz minutima, `async` ruta blokira server.
8. **L3 (P1)** ploča 1400×1000 sa razmakom 0,1/0,08 odbija gravuru (maska za celu ploču).
9. **L12 = PR1 (P1)** Deinstaliraj vraća 500 (`shutdown()` sa `Body`), app ostaje upaljena — isti bag kao PDFactory L2 (tamo popravljen 05.12).
10. **PR3 (P1)** appwindow 1.3 (u moduli 1.4), bez `allow_foreground`.

## P2 (spisak)
L5 šper sloj bez vrednosti „Nešto nije uspelo“; L6 ime iz „Sačuvaj kao“ bez provere; L7 pregled slike w=0,1 h=1000 obara server; L8 uvezene slike se ne brišu; L9 settings.json `null`/`[]`; L10 materials.json bez slojeva; L11 GitHub odgovor drugog oblika; L13 `ZatvoriHandle` u install.pyw:46; B1 GET rute sa tuđe stranice (rešeno modulom localguard 1.2 — kopirati); B2 Setup.exe bez heša; K4 „Failed to fetch“; K5 dvoklik na Ugasi; K6 390 px Verzija/Deinstaliraj van ekrana (settingsnav 1.1); K7 Esc zatvara i Podešavanja; PR4–PR11 i D1–D5 (u `qa-out` nalazima).

## Za sledeći rad na KL
- Kopirati iz vajb-osnova (grana `qa-2026-12-05`): localguard 1.2, winsetup 1.5 (`_psq`), update 1.5, appwindow 1.4.
- `.rd` pisač je ispravan: 500/500 nasumičnih poslova isti bajtovi kao `tests/rdpis_ref.py`; greške su u ulazima oko njega.

## Proveri ti (QA ovo ne može)

1. **Panel: Sačuvaj .rd → Windows „Sačuvaj kao“ (počinje u poslednjem folderu) → poruka sa puta** (pravi Windows prozor)  
   Panel → Sačuvaj .rd → mora da se otvori Windows „Sačuvaj kao“ ispred prozora app, u folderu poslednjeg čuvanja, ime XXX.rd; posle čuvanja poruka sa putanjom; ponovo Sačuvaj → počinje u istom folderu → ako ne, pošalji snimak ekrana i `data/logs/kosnica_laser_<datum>.log` [korisnik-status]
2. **Nije provereno na pravoj mašin: Fajl sa više od 2 sloja; fajl samo sa sečenjem (TESTRD1 se** (prava mašina)  
   napravi tekst + pravougaonik + krug (Linija) + slika → Sačuvaj .rd → USB u laser → panel mora da pokaže sve slojeve; posebno fajl samo sa jednim Krugom (Sečenje) → mora da se prikaže na panelu → ako ne, pošalji fotografiju panela i .rd fajl [korisnik-status]
3. **Nije provereno na pravoj mašin: Šta znači ogledalo za drvo (je li „normalno na panelu“ = n** (prava mašina)  
   na šperu tekst „Ožiljak“ sa isključenim Ogledalom → tekst na drvetu mora da se čita normalno → ako je u ogledalu, pošalji fotografiju i .rd [korisnik-status]
4. **Nije provereno na pravoj mašin: Fotografija (dithering) — samo pečati od gume su rađeni ov** (prava mašina)  
   mala fotografija 40×30 mm, Dithering, guma → otisak mora da liči na sliku → ako ne, pošalji fotografiju otiska i .rd [korisnik-status]
5. **Nije provereno na pravoj mašin: Ništa od ovoga nije pokrenuto na Windows-u: prozor, ikonic** (Windows)  
   Install Kosnica Laser.vbs → prečica na Desktopu sa ikonicom Košnice → klik otvara prozor app (ne Python, ne globus), ikonica pored sata; Podešavanja → Verzija → Proveri mora pisati „Najnovija verzija · provereno HH:MM“ → ako nešto ne, pošalji snimak i dnevnik [korisnik-status]
6. **app/winsetup.py:108 os.replace(dst, old) # a running .exe can't be overwritt** ((Windows, pywin32 ikonica .exe))  
   pokreni app posle instalacije → u Task Manager-u proces „KosnicaLaser“ sa ikonicom app (ne Python) → ako je Python ili nema procesa, pošalji data/logs/kosnica_laser_<datum>.log [logika-status]
7. **app/winsetup.py:109 os.replace(tmp, dst)** ((Windows))  
   dok app radi, pokreni je još jednom prečicom → otvori se isti prozor, bez greške → ako ne, pošalji dnevnik (red „in use, icon updated on next start“) [logika-status]
8. **app/winsetup.py:114 ok_flag.write_text(stamp)** ((Windows))  
   drugi start app → u dnevniku nema novog „KosnicaLaser.exe ready“ (zastavica važi) → ako se pojavljuje pri svakom startu, pošalji dnevnik [logika-status]
9. **KosnicaLaser.pyw:138 subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={DA** ((Windows, Edge))  
   pokreni sa `KosnicaLaser.pyw --edge` → otvori se Edge prozor app bez trake adrese → ako ne, pošalji dnevnik [logika-status]
10. **KosnicaLaser.pyw:266 subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture** ((Windows taskkill))  
   retko (stari server ne pusti port 15 s); kad posle „Ažuriraj odmah“ app ne krene → pošalji dnevnik (red „did not stop in 15 s“) [logika-status]
11. **app/selfupdate.py:128 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags** ((nema installera, AGENTS izuzetak P8))  
   kad installer bude napravljen → Podešavanja → Verzija → Ažuriraj odmah → app se zatvori i sama otvori u novoj verziji → ako ne, pošalji data/updates/setup.log i dnevnik [logika-status]
12. **app/selfupdate.py:130 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags** ((isto kao #100))  
   isto kao #100 [logika-status]
13. **app/update.py:97 subprocess.Popen([sys.executable, str(APP_DIR / LAUNCHER), "** ((Windows restart pokretača))  
   Podešavanja → Verzija → Ažuriraj odmah (razvojna kopija) → prozor se osveži sam sa „Ažurirano: X“ → ako ostane stara verzija ili nema prozora, pošalji dnevnik [logika-status]
14. **app/winsetup.py:93 r = subprocess.run([str(tmp), "-c", "import sys;print('PREFI** (Windows .exe iz venv)  
   posle instalacije pokreni Košnicu Laser → u Task Manager-u piše „Košnica Laser“ sa njenom ikonicom, ne „Python“ → ako piše Python, pošalji snimak i data/logs dnevnik
15. **app/winsetup.py:152 r = subprocess.run(["powershell", "-NoProfile", "-ExecutionP** ((Windows PowerShell prečica))  
   posle instalacije na radnoj površini prečica „Košnica Laser“ sa ikonicom app → dvoklik otvara app → ako ne, pošalji dnevnik [logika-status]
16. **app/winsetup.py:470 subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[-** ((Windows deinstalacija))  
   Podešavanja → Deinstaliraj → prečica nestane i app se ugasi → sada se NE gasi (L12); posle popravke ponoviti; ako ne, pošalji dnevnik [logika-status]
17. **install.pyw:61 p = subprocess.Popen([str(c) for c in cmd], cwd=APP, stdout=** ((Windows venv))  
   prvi put „Install Kosnica Laser.vbs“ → prozor instalacije ide do „Gotovo“ → ako stane, pošalji data/logs/install.log [logika-status]
18. **install.pyw:132 subprocess.Popen([str(PYW), str(APP / "KosnicaLaser.pyw"), "** ((Windows))  
   posle „Gotovo“ app se sama otvori → ako ne, pošalji data/logs/install.log i dnevnik [logika-status]
