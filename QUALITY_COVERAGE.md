# QUALITY COVERAGE: kosnica-laser

Napravio `vajb-osnova/moduli/qa/popis.py`. Status: OK | NALAZ <id> | NE MOŽE <razlog>. Prazno = nije provereno.
QA nije gotov dok `popis.py <app> --provera` ne prođe. Redove koje skripta ne vidi agent dopiše pre provere.

## SPEC (20)

Za svaki red: radi kako piše, u svakoj varijanti koja se na to odnosi.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 1 | SPEC | Zaglavlje: Otvori → izbor fajla (PNG, JPG, BMP, WEBP, GIF, TIFF, SVG) → objekat na sredini | SPECIFICATION.md:9 | OK | [korisnik-status] Otvori: PNG, JPG, BMP, WEBP, GIF, TIFF, SVG, svaki na sredini ploče (t1 „Otvori <ext>: na sredini“); 4000×3000 px smanjena na 253×190 u ploči 297×210; PDF daje poruku u dijalogu app |
| 2 | SPEC | Zaglavlje: Poništi / Ponovi (Ctrl+Z / Ctrl+Y) → svaka izmena posla je jedan korak. | SPECIFICATION.md:10 | OK | [korisnik-status] Ctrl+Z/Ctrl+Y i dugmad: dodavanje, širina, sloj, oko, brzina, ploča, ogledalo, strelica, dupliraj, obriši, prevlačenje klizača = tačno 1 korak, napred i nazad isto stanje (t1). Poništi dok je otvoren Panel: NALAZ K2 |
| 3 | SPEC | Zaglavlje: Dizajn / Panel → prelaz između crteža i pregleda fajla. | SPECIFICATION.md:11 | OK | [korisnik-status] Dizajn/Panel prelaz (t1) |
| 4 | SPEC | Zaglavlje: Izvezi → Panel. Podešavanja. Ugasi → pita; ako ima izmena posle poslednjeg izvo | SPECIFICATION.md:12 | OK | [korisnik-status] Izvezi → Panel; Ugasi: bez izmena confirm, sa izmenama Otkaži / Ugasi bez izvoza / Izvezi (t3); Podešavanja otvorena |
| 5 | SPEC | Dizajn: Dodaj: Slika, SVG, Tekst („Ožiljak“, menja se desno), Pravougaonik, Krug. Prevlače | SPECIFICATION.md:15 | OK | [korisnik-status] Slika, SVG, Tekst „Ožiljak“ (menja se desno, širina prati, prazan tekst se vraća), Pravougaonik, Krug; prevlačenje fajla (drop) = Otvori (t1) |
| 6 | SPEC | Dizajn: Slika ide u sloj Slika; tekst u Gravuru; oblici u Sečenje; SVG: popune u Gravuru, | SPECIFICATION.md:16 | NALAZ K1 | [korisnik-status] SVG `<line stroke="#000">` ide u Gravuru kao popuna → fajl prazan; slika→Slika, tekst→Gravura, oblici→Sečenje, crvena linija→Sečenje OK |
| 7 | SPEC | Dizajn: Klik na objekat (na ploči ili u spisku) ga bira; prevlačenje ga pomera; kvadratić | SPECIFICATION.md:17 | OK | [korisnik-status] klik u spisku i na ploči bira, prevlačenje pomera (1 korak), kvadratić: krug čuva odnos, Shift slobodno, pravougaonik slobodno (t2) |
| 8 | SPEC | Dizajn: Desno za izabrani objekat: sloj, X/Y, širina × visina, tekst, zaobljenje (pravouga | SPECIFICATION.md:18 | OK | [korisnik-status] pravougaonik: Sloj, X/Y, Š×V, Zaobljenje, Dupliraj/Obriši; slika: Prag/Dithering, prag, svetlina, kontrast, invertuj (t1) |
| 9 | SPEC | Dizajn: Slojevi: Slika, Gravura (popuna), Linija, Sečenje — svaki sa brzinom (mm/s), snago | SPECIFICATION.md:19 | OK | [korisnik-status] 4 sloja sa mm/s, %, razmak samo Slika/Gravura, oko (t1) |
| 10 | SPEC | Dizajn: Materijal: izbor puni vrednosti slojeva i ogledalo; Širina × visina ploče; Ogledal | SPECIFICATION.md:20 | NALAZ K3 | [korisnik-status] izbor materijala puni slojeve i ogledalo (Šper null + crveno, Guma 20/50 + ogledalo); meni nije pokriven. Širina ploče 1.400 → izmena daje 1,3 mm |
| 11 | SPEC | Dizajn: Tastatura: Esc odbeleži, Delete obriše, strelice 1 mm (Shift 10 mm), Ctrl+C/X/V/D, | SPECIFICATION.md:21 | OK | [korisnik-status] Esc, Delete, strelice 1 / Shift 10 mm, Ctrl+C/X/V/D, Ctrl+O (izbor fajla), Ctrl+S (Panel, pa izvoz) (t1) |
| 12 | SPEC | Dizajn: Podnožje: provere — Na ploči / Izlazi van ploče, Brzina i snaga (crveno kad sloj k | SPECIFICATION.md:22 | OK | [korisnik-status] „Na ploči“/„Izlazi van ploče“, „Bez brzine/snage: …“ crveno, „Više od 2 sloja“, „Samo sečenje“ (t1, snimak 05, 06) |
| 13 | SPEC | Panel: Fajl se napravi i ponovo pročita; prikaz kao na panelu mašine (crno, gravura sivo, | SPECIFICATION.md:25 | NALAZ K2 | [korisnik-status] fajl napravljen i pročitan (/api/panel), crno/sivo/boja sloja, preslikano (slovo X iz slike desno, snimak 11); ali pregled ostaje star posle Ctrl+Z u Panelu i čuva se drugi fajl |
| 14 | SPEC | Panel: Spisak slojeva iz fajla (redni broj, boja, brzina · snaga), veličina fajla. | SPECIFICATION.md:26 | OK | [korisnik-status] spisak „01 Slika 200 · 50% …“, boje iz fajla, „76 KB“ (t2) |
| 15 | SPEC | Panel: Ime fajla: do 8 velikih slova/brojeva/_, ostalo se ne može otkucati. | SPECIFICATION.md:27 | OK | [korisnik-status] „čćžšđ ab-12.xyz_99999“ → „AB12XYZ_“, brojač 8/8, prazno ime → poruka (t2) |
| 16 | SPEC | Panel: Sačuvaj .rd → Windows „Sačuvaj kao“ (počinje u poslednjem folderu) → poruka sa puta | SPECIFICATION.md:28 | NE MOŽE pravi Windows prozor | Mirko: Panel → Sačuvaj .rd → mora da se otvori Windows „Sačuvaj kao“ ispred prozora app, u folderu poslednjeg čuvanja, ime XXX.rd; posle čuvanja poruka sa putanjom; ponovo Sačuvaj → počinje u istom folderu → ako ne, pošalji snimak ekrana i `data/logs/kosnica_laser_<datum>.log` [korisnik-status] |
| 17 | SPEC | Nije provereno na pravoj mašin: Fajl sa više od 2 sloja; fajl samo sa sečenjem (TESTRD1 se | SPECIFICATION.md:40 | NE MOŽE prava mašina | Mirko: napravi tekst + pravougaonik + krug (Linija) + slika → Sačuvaj .rd → USB u laser → panel mora da pokaže sve slojeve; posebno fajl samo sa jednim Krugom (Sečenje) → mora da se prikaže na panelu → ako ne, pošalji fotografiju panela i .rd fajl [korisnik-status] |
| 18 | SPEC | Nije provereno na pravoj mašin: Šta znači ogledalo za drvo (je li „normalno na panelu“ = n | SPECIFICATION.md:41 | NE MOŽE prava mašina | Mirko: na šperu tekst „Ožiljak“ sa isključenim Ogledalom → tekst na drvetu mora da se čita normalno → ako je u ogledalu, pošalji fotografiju i .rd [korisnik-status] |
| 19 | SPEC | Nije provereno na pravoj mašin: Fotografija (dithering) — samo pečati od gume su rađeni ov | SPECIFICATION.md:42 | NE MOŽE prava mašina | Mirko: mala fotografija 40×30 mm, Dithering, guma → otisak mora da liči na sliku → ako ne, pošalji fotografiju otiska i .rd [korisnik-status] |
| 20 | SPEC | Nije provereno na pravoj mašin: Ništa od ovoga nije pokrenuto na Windows-u: prozor, ikonic | SPECIFICATION.md:43 | NE MOŽE Windows | Mirko: Install Kosnica Laser.vbs → prečica na Desktopu sa ikonicom Košnice → klik otvara prozor app (ne Python, ne globus), ikonica pored sata; Podešavanja → Verzija → Proveri mora pisati „Najnovija verzija · provereno HH:MM“ → ako nešto ne, pošalji snimak i dnevnik [korisnik-status] |

## Varijanta (8)

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 21 | Varijanta | Širina prozora 390 / 1024 / 1280+ px |  | NALAZ K6 | [korisnik-status] 390/1024/1280/1600 bez bočnog skrola, zaglavlje vidljivo, Panel canvas ima veličinu (t3d, snimci 30–32); na 390 kartice Podešavanja „Verzija“ i „Deinstaliraj“ van ekrana |
| 22 | Varijanta | Tamna i svetla tema |  | OK | [korisnik-status] svetla i tamna na 4 širine (snimci 30_/31_/32_), tema ostaje posle osvežavanja |
| 23 | Varijanta | Prazno stanje (prvo pokretanje, bez podataka) i puno stanje (mnogo stavki, dugačka imena) |  | OK | [korisnik-status] prazno: Izvezi i Poništi onemogućeni (snimak 01); puno: 73 objekta, imena od 80 znakova se prelamaju, poslednja stavka vidljiva, spisak bez bočnog skrola, Panel radi (snimci 34–36) |
| 24 | Varijanta | Stari podaci (projekat / podešavanja iz prethodne verzije) posle ažuriranja |  | OK | [korisnik-status] prethodne verzije nema (0.1.0 prva); radni prostor sa nepoznatim materijalom i slojem bez `output` se otvara bez greške (materijal „—“, sloj isključen); pokvaren JSON → prazno. Napomena: `{S:{layers:[]}}` (bez sheet) obara start — veštački slučaj, nije nalaz |
| 25 | Varijanta | Spoljni servis nije povezan / ne odgovara / vrati grešku |  | NALAZ K4 | [korisnik-status] Verzija sa lažnim odgovorima (nova / najnovija / greška / server ne odgovara / ažuriranje nije uspelo) prikazuje tačno stanje; ali kad lokalni server ne radi, poruke su „Failed to fetch“ |
| 26 | Varijanta | Osvežavanje strane i restart app usred posla (stanje se vrati, ništa se ne izgubi ni ne ponovi) |  | OK | [korisnik-status] osvežavanje u Panelu i dok se slika šalje: posao ostaje; server ugašen i ponovo pokrenut usred posla: Panel radi, pregled slike učitan iz data/images; posle Ugasi: počinje prazno (t3e, t4) |
| 27 | Varijanta | Dva zahteva istovremeno (dvoklik, dva prozora, dva posla odjednom) |  | NALAZ K5 | [korisnik-status] dvoklik Sačuvaj .rd = 1 izvoz, dvoklik Izvezi = Panel ispravan, dvoklik Tekst = 2 teksta; dvoklik Ugasi: dijalog se otvori i odmah zatvori |
| 28 | Varijanta | Redosled van očekivanog (korisnik odobri / klikne pre nego što prethodni korak završi) |  | NALAZ K2 | [korisnik-status] Ctrl+Z dok je Panel otvoren (posle „Pravim fajl…“): pregled pokazuje stari posao, Sačuvaj .rd čuva novi |
| 29 | Varijanta | SVG `<line>` bez `fill="none"` i oblik sa popunom + crvenim obrisom | dopisano | NALAZ K1 | [korisnik-status] job.import_svg vraća samo grupu popune `#000000` za oba |
| 30 | Varijanta | Ploča ≥ 1000 mm (GS1410 = 1400×1000) i brzina ≥ 1000 mm/s | dopisano | NALAZ K3 | [korisnik-status] t2 „izmena 1.400 -> 1.300“ |
| 31 | Varijanta | Poništi / Ponovi dok je Panel otvoren | dopisano | NALAZ K2 | [korisnik-status] t2 |
| 32 | Varijanta | Ivični ulaz: Prazan dizajn | dopisano | OK | [logika-status] „Nema ničega za lasersku obradu…“ 400 |
| 33 | Varijanta | Ivični ulaz: Ogroman SVG (1,4 MB, 20000 kriva) | dopisano | NALAZ L4 | [logika-status] >180 s, server stoji |
| 34 | Varijanta | Ivični ulaz: SVG krug 500 mm | dopisano | OK | [logika-status] 1,7 s (ali 59374 tačke, 1 MB odgovor — L4) |
| 35 | Varijanta | Ivični ulaz: Slika 1 px (prag i dithering, razmak 0,08) | dopisano | OK | [logika-status] 0,26 mm → 3 linije gravure |
| 36 | Varijanta | Ivični ulaz: Slika 12000×12000 | dopisano | OK | [logika-status] 0,5 s, 3175 mm, smanji se na ploču (RAM vidi L8) |
| 37 | Varijanta | Ivični ulaz: Ploča 1400×1000 | dopisano | NALAZ L3 | [logika-status] razmak 0,1 i 0,08 odbijeni; 0,5 radi |
| 38 | Varijanta | Ivični ulaz: Objekat delimično / potpuno van ploče | dopisano | NALAZ L2 | [logika-status] gravura odsečena / nestaje, sečenje van |
| 39 | Varijanta | Ivični ulaz: Tekst 10× veći od ploče (2970×2100, 0,08) | dopisano | OK | [logika-status] 7 s, odsečen na ploču |
| 40 | Varijanta | Ivični ulaz: Prazan tekst / samo razmaci / krug 0×0 | dopisano | OK | [logika-status] „Nema ničega…“ / jedan sloj sečenja |
| 41 | Varijanta | Ivični ulaz: Snaga >100, <0; brzina <0 | dopisano | NALAZ L1 | [logika-status] fuzz_rd.py |
| 42 | Varijanta | Ivični ulaz: Pokvaren uvoz: prazan PNG, loš PNG, odsečen SVG, SVG bez oblika, 0 B SVG, samo <text>, NaN | dopisano | OK | [logika-status] jasne poruke 400; 1e30 prolazi (napomena) |
| 43 | Varijanta | Ivični ulaz: SVG transformacije (translate, scale, scale(-1,1), rotate; rect vs path) | dopisano | NALAZ L14 | [logika-status] rect/krug sa rotacijom ili preslikavanjem pogrešne veličine |
| 44 | Varijanta | Ivični ulaz: SVG Illustrator (DOCTYPE + unutrašnji entiteti), bez xmlns | dopisano | OK | [logika-status] 200, tačna veličina |

## Ruta (23)

Za svaki red: pogrešan ili prazan ulaz, nepostojeći id, ponovljen poziv, tuđa stranica (F9).

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 45 | Ruta | GET / | app/main.py:86 | NALAZ L9 | [logika-status] GET / → 500 kad je data/settings.json `null` ili `[]` (rute.py + ručno upisan fajl); ispravan rad OK, no-store, tema iz podešavanja |
| 46 | Ruta | GET /static/{name} | app/main.py:97 | OK | [logika-status] /static/app.js 200; /static/..%2Fmain.py 404; /static/nema.js 404; resolve + provera roditelja (main.py:99-100) |
| 47 | Ruta | GET /font.otf | app/main.py:105 | OK | [logika-status] /font.otf 200, 624244 B, font/otf |
| 48 | Ruta | GET /favicon.ico | app/main.py:110 | OK | [logika-status] /favicon.ico 200, image/vnd.microsoft.icon |
| 49 | Ruta | GET /logo.png | app/main.py:115 | OK | [logika-status] /logo.png 200, image/png |
| 50 | Ruta | GET /health | app/main.py:120 | OK | [logika-status] /health {"app":"kosnica-laser","version":"0.1.0","pid":…} |
| 51 | Ruta | GET /api/materials | app/main.py:140 | NALAZ L10 | [logika-status] pokvaren JSON → ugrađena lista (dnevnik); `[{"id":"x"}]` bez "layers" se šalje prozoru i ide prvi |
| 52 | Ruta | POST /api/import | app/main.py:159 | NALAZ L4,L8,L14 | [logika-status] SVG sa krivama: 10 kriva 13,7 s, 50 kriva 56 s, 20000 kriva >180 s, server za to vreme ne odgovara ni na /health. Ostalo OK: prazan/pokvaren PNG i SVG, odsečen SVG, bez oblika, .pdf, bez ekstenzije → jasne poruke 400; 1 px, providna, TIFF, 16-bit, CMYK, dpi 0,5 → 200; bomba 20000×20000 → 400. Vidi i L8 |
| 53 | Ruta | POST /api/image/{src}/preview | app/main.py:188 | NALAZ L7 | [logika-status] w=0,1 h=1000 → server ubijen (OOM). Nepostojeći id 404, loš id 404, w=0/−5 → 200 |
| 54 | Ruta | POST /api/panel | app/main.py:217 | NALAZ L2,L3 | [logika-status] van ploče: gravura odsečena, sečenje ide na x=−20; ploča 1400×1000 sa razmakom 0,1 / 0,08 → greška. Prazan dizajn → „Nema ničega…“ 400; nepostojeća slika → 400 sa porukom; bez "job" → 500 |
| 55 | Ruta | POST /api/export | app/main.py:231 | NALAZ L1,L5,L6 | [logika-status] snaga 150 → 50 % u fajlu, −10 → 90 %; brzina null → 500 opšta poruka; ime "../../EVIL" → data/izlaz/EVIL.rd (očišćeno), prazno/"ččč"/null → 400; 20 istovremenih izvoza istog imena → 20×200, fajl ceo |
| 56 | Ruta | POST /api/dirty | app/main.py:255 | OK | [logika-status] /api/dirty bez polja → dirty=false, 200 |
| 57 | Ruta | GET /api/inbox | app/main.py:262 | OK | [logika-status] /api/inbox vraća i briše ask_quit (vidi bezbednost B1 za GET sa tuđe stranice) |
| 58 | Ruta | GET /api/settings | app/main.py:272 | OK | [logika-status] /api/settings vraća temu, verziju, windows=false, git=true |
| 59 | Ruta | POST /api/settings | app/main.py:280 | OK | [logika-status] theme=pink ignorisano; close_to_tray menja se; telo lista → 422 |
| 60 | Ruta | GET /api/log | app/main.py:291 | OK | [logika-status] days=-1 → prazno 200; days=abc → 422 |
| 61 | Ruta | POST /api/log/delete | app/main.py:296 | OK | [logika-status] {"days":30} radi; {"days":"abc"} → 500 (UI uvek šalje 30) |
| 62 | Ruta | GET /api/update | app/main.py:302 | NALAZ L11 | [logika-status] git (razvojna kopija): ažurno / iza 1 / origin nedostupan OK; bez upstream → „fatal…“ kao novost; selfupdate neočekivan oblik → izuzetak |
| 63 | Ruta | POST /api/update | app/main.py:315 | OK | [logika-status] katalog_git.sh: lokalna izmena → ok:false sa izlazom gita; uspeh → restart pozvan; requirements promenjen → pip pokrenut, pip_error=false |
| 64 | Ruta | POST /api/show | app/main.py:428 | OK | [logika-status] bez prozora → {"ok":false} |
| 65 | Ruta | GET /api/start | app/main.py:436 | OK | [logika-status] prvi poziv briše clear_ws i vraća clear:true, ponovljen → false (vidi B1) |
| 66 | Ruta | POST /api/shutdown | app/main.py:444 | OK | [logika-status] telo lista → 422; {} → {"ok":true}, server ugašen, dnevnik „shutdown from the app“ |
| 67 | Ruta | POST /api/uninstall | app/main.py:452 | NALAZ L12 | [logika-status] POST /api/uninstall → 500 AttributeError: 'Body' object has no attribute 'get' (main.py:456), server ostaje upaljen |

## Kontrola (9)

Za svaki red: vidljiva i klikabilna (uitest.covered), radi, posle klika stanje sačuvano i posle osvežavanja.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 68 | Kontrola | dugme „Dizajn“ (index.html) | app/static/index.html:42 | OK | [korisnik-status] Dizajn: vidljiv na svim širinama (covered prazan), prelaz radi |
| 69 | Kontrola | dugme „Panel“ (index.html) | app/static/index.html:43 | OK | [korisnik-status] Panel: vidljiv, prelaz radi |
| 70 | Kontrola | input sheetW (index.html) | app/static/index.html:80 | NALAZ K3 | [korisnik-status] sheetW: izmena se čuva i posle osvežavanja; vrednost ≥ 1000 se pogrešno čita |
| 71 | Kontrola | input sheetH (index.html) | app/static/index.html:80 | NALAZ K3 | [korisnik-status] sheetH: isto kao sheetW |
| 72 | Kontrola | input/checkbox mirror (index.html) | app/static/index.html:81 | OK | [korisnik-status] Ogledalo: klik menja, 1 korak Poništi, postavlja ga materijal |
| 73 | Kontrola | input fname (index.html) | app/static/index.html:94 | OK | [korisnik-status] fname: filtrira, čuva se u radnom prostoru (save na svaki unos) |
| 74 | Kontrola | input/file fileImage (index.html) | app/static/index.html:106 | OK | [korisnik-status] fileImage preko dugmeta Slika (set_input_files, 6 formata) |
| 75 | Kontrola | input/file fileSvg (index.html) | app/static/index.html:107 | OK | [korisnik-status] fileSvg preko dugmeta SVG |
| 76 | Kontrola | input/file fileAny (index.html) | app/static/index.html:108 | OK | [korisnik-status] fileAny preko Otvori i Ctrl+O (file chooser se otvara) |

## Dijalog (7)

Za svaki red: otvara se, Cancel ne menja ništa, OK radi, Esc, ništa ga ne pokriva.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 77 | Dijalog | vd.confirm „Obrisati zapise starije od 30 dana?“ | app/static/app.js:521 | NALAZ K7 | [korisnik-status] otvara se iz Podešavanja, nije pokriven, Odustani ništa ne briše, Obriši zove server i ostaje u Podešavanjima; Esc zatvara i Podešavanja |
| 78 | Dijalog | vd.confirm „s.installed ?“ | app/static/app.js:532 | OK | [korisnik-status] razvojna („folder app ostaje“) i instalirana kopija (lažni /api/settings: „.rd fajlovi ostaju“), Esc/Odustani bez poziva, OK zove /api/uninstall (lažno). Napomena: posle deinstalacije prozor ne kaže ništa (Esc problem K7 i ovde) |
| 79 | Dijalog | vd.choose „Ima izmena koje nisu izvezene u .rd.“ | app/static/app.js:557 | OK | [korisnik-status] 3 dugmeta, Esc/Otkaži ne gase, Izvezi → Panel, Ugasi bez izvoza → „Košnica Laser je ugašena“, posle toga prazno |
| 80 | Dijalog | vd.confirm „Ugasiti Košnicu Laser?“ | app/static/app.js:561 | OK | [korisnik-status] Esc, Odustani, klik van = odustani; nije pokriven (snimak 20) |
| 81 | Dijalog | vd.confirm „Obrisati projekat?“ | app/static/dialog.js:3 | OK | [korisnik-status] samo primer u komentaru dialog.js (app ga ne zove); vd.confirm direktno: otvoren, nije pokriven, Esc=false, OK=true |
| 82 | Dijalog | vd.prompt „Naziv“ | app/static/dialog.js:5 | OK | [korisnik-status] samo primer u komentaru; vd.prompt: Esc=null, OK vraća vrednost, Enter vraća upisano |
| 83 | Dijalog | vd.choose „Obrada traje.“ | app/static/dialog.js:6 | OK | [korisnik-status] samo primer u komentaru; vd.choose: Esc=false, OK vraća value |
| 84 | Dijalog | Dnevnik (modal) Esc | dopisano | NALAZ K7 | [korisnik-status] Esc zatvara i Dnevnik i Podešavanja |

## Upis (22)

Za svaki red: atomski (tmp + os.replace), pokvaren fajl pri čitanju, istovremeni upis, svi putevi upisa čuvaju sva polja.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 85 | Upis | KosnicaLaser.pyw:124 tmp.write_text(json.dumps(d), encoding="utf-8") | KosnicaLaser.pyw:124 | OK | [logika-status] edge_prefs: tmp + os.replace; bez fajla, {"a":1} → dopunjeno; '{bad', '[]', '' → fajl netaknut, upozorenje u dnevniku (probano na Linux-u, katalog_health deo) |
| 86 | Upis | KosnicaLaser.pyw:125 os.replace(tmp, f) | KosnicaLaser.pyw:125 | OK | [logika-status] isto kao #68 (os.replace) |
| 87 | Upis | app/applog.py:81 crash = open(_dir / "crash.log", "a", encoding="utf-8") | app/applog.py:81 | OK | [logika-status] crash.log "a" za faulthandler, izuzetak utišan namerno (komentar), samo dodavanje |
| 88 | Upis | app/main.py:247 tmp.write_bytes(raw) | app/main.py:247 | OK | [logika-status] tmp `<ime>.rd.klsave` pored cilja; 20 istovremenih izvoza bez greške (F8 rezerva u data/rezerva ne postoji — ugao pravila) |
| 89 | Upis | app/main.py:248 os.replace(tmp, path) | app/main.py:248 | OK | [logika-status] os.replace posle punog upisa |
| 90 | Upis | app/main.py:410 (DATA / "clear_ws").write_text("1", encoding="utf-8") | app/main.py:410 | OK | [logika-status] zastavica clear_ws, sadržaj nebitan (postojanje), čita /api/start |
| 91 | Upis | app/main.py:423 (DATA / "clear_ws").write_text("1", encoding="utf-8") | app/main.py:423 | OK | [logika-status] isto kao #73 |
| 92 | Upis | app/runlock.py:61 self.path.write_text(f"pid={os.getpid()}\ntime={datetime.now | app/runlock.py:61 | OK | [logika-status] runlock.py se u app ne koristi (grep: nijedan import), mrtva kopija modula |
| 93 | Upis | app/selfupdate.py:88 with urllib.request.urlopen(req, timeout=60) as r, open(part | app/selfupdate.py:88 | OK | [logika-status] katalog_selfupdate: odsečen / prazan / HTTP 500 → .part obrisan, None; ispravan → .exe (vidi B2: provera samo veličinom) |
| 94 | Upis | app/selfupdate.py:102 os.replace(part, dst) | app/selfupdate.py:102 | OK | [logika-status] os.replace tek posle provere veličine |
| 95 | Upis | app/settings.py:55 tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), | app/settings.py:55 | NALAZ L9 | [logika-status] atomski upis OK; čitanje: '' i '{bad' → .broken.json + podrazumevano; 'null'/'[]' → pad; '{"theme": 5}' → tema 5 prolazi do prozora |
| 96 | Upis | app/settings.py:56 os.replace(tmp, _path) # atomic: a crash never leaves half | app/settings.py:56 | OK | [logika-status] os.replace |
| 97 | Upis | app/winsetup.py:108 os.replace(dst, old) # a running .exe can't be overwritt | app/winsetup.py:108 | NE MOŽE (Windows, pywin32 ikonica .exe) | Mirko: pokreni app posle instalacije → u Task Manager-u proces „KosnicaLaser“ sa ikonicom app (ne Python) → ako je Python ili nema procesa, pošalji data/logs/kosnica_laser_<datum>.log [logika-status] |
| 98 | Upis | app/winsetup.py:109 os.replace(tmp, dst) | app/winsetup.py:109 | NE MOŽE (Windows) | Mirko: dok app radi, pokreni je još jednom prečicom → otvori se isti prozor, bez greške → ako ne, pošalji dnevnik (red „in use, icon updated on next start“) [logika-status] |
| 99 | Upis | app/winsetup.py:114 ok_flag.write_text(stamp) | app/winsetup.py:114 | NE MOŽE (Windows) | Mirko: drugi start app → u dnevniku nema novog „KosnicaLaser.exe ready“ (zastavica važi) → ako se pojavljuje pri svakom startu, pošalji dnevnik [logika-status] |
| 100 | Upis | app/winsetup.py:150 f.write_text(script, encoding="utf-8-sig") | app/winsetup.py:150 | OK | [logika-status] tempdir.file + finally unlink (winsetup.py:146-157); vrednosti u skripti kroz q() (jednostruki navodnici udvojeni) |
| 101 | Upis | app/winsetup.py:223 tmp.write_text(json.dumps(d), encoding="utf-8") | app/winsetup.py:223 | OK | [logika-status] ista logika kao #68, plus preskače dok Edge radi (lockfile) |
| 102 | Upis | app/winsetup.py:224 os.replace(tmp, f) | app/winsetup.py:224 | OK | [logika-status] os.replace |
| 103 | Upis | app/winsetup.py:373 f.write_bytes(body if ext == ".pdf" else b"") | app/winsetup.py:373 | OK | [logika-status] _marker se ne poziva: ASSOC = None (app bez veze sa ekstenzijama, AGENTS) |
| 104 | Upis | install.pyw:29 with open(LOG, "a", encoding="utf-8") as f: | install.pyw:29 | OK | [logika-status] dodavanje u install.log |
| 105 | Upis | install.pyw:63 with open(LOG, "a", encoding="utf-8") as f: | install.pyw:63 | OK | [logika-status] izlaz pip-a u install.log red po red |
| 106 | Upis | install.pyw:145 LOCK.write_text(str(os.getpid())) | install.pyw:145 | NALAZ L13 | [logika-status] LOCK se upisuje, ali provera drugog instalatera puca na `ZatvoriHandle` → uvek „ne radi“ |
| 107 | Upis | data/materials.json (F7) pokvaren / bez polja | dopisano | NALAZ L10 | [logika-status] rute + app.js:52 |

## Spolja (21)

Za svaki red: uspeh, greška, sporo / timeout, neočekivan oblik odgovora; za Claude i katalog odgovora iz QUALITY_ASSURANCE.md.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 108 | Spolja | KosnicaLaser.pyw:41 with urllib.request.urlopen(URL + "health", timeout=1.5) as | KosnicaLaser.pyw:41 | OK | [logika-status] katalog_health: ispravan, drugi oblik (bez pid) → prihvaćen; druga app, pokvaren, odsečen, prazno, lista, null, HTML, 500, sporo (>1,5 s) → None |
| 109 | Spolja | KosnicaLaser.pyw:49 req = urllib.request.Request(URL + path, data=json.dumps(bod | KosnicaLaser.pyw:49 | OK | [logika-status] post(): pokvaren/odsečen/HTML → JSONDecodeError, 500 → HTTPError, sporo → Timeout; svi pozivi u pokretaču u try (main 351-354, stop_old 255-258, --uninstall 337-340) |
| 110 | Spolja | KosnicaLaser.pyw:51 with urllib.request.urlopen(req, timeout=timeout) as r: | KosnicaLaser.pyw:51 | OK | [logika-status] isto kao #91 |
| 111 | Spolja | KosnicaLaser.pyw:138 subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={DA | KosnicaLaser.pyw:138 | NE MOŽE (Windows, Edge) | Mirko: pokreni sa `KosnicaLaser.pyw --edge` → otvori se Edge prozor app bez trake adrese → ako ne, pošalji dnevnik [logika-status] |
| 112 | Spolja | KosnicaLaser.pyw:229 with urllib.request.urlopen(URL + "health", timeout=1.5): | KosnicaLaser.pyw:229 | OK | [logika-status] alive(): sve što odgovori 200 = True; 500 i sporo → False (namerno: „bilo šta na portu“) |
| 113 | Spolja | KosnicaLaser.pyw:266 subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture | KosnicaLaser.pyw:266 | NE MOŽE (Windows taskkill) | Mirko: retko (stari server ne pusti port 15 s); kad posle „Ažuriraj odmah“ app ne krene → pošalji dnevnik (red „did not stop in 15 s“) [logika-status] |
| 114 | Spolja | app/selfupdate.py:46 req = urllib.request.Request(API, headers={"Accept": "applic | app/selfupdate.py:46 | NALAZ L11 | [logika-status] lista / null / assets null / asset bez URL → izuzetak van try |
| 115 | Spolja | app/selfupdate.py:47 with urllib.request.urlopen(req, timeout=10) as r: | app/selfupdate.py:47 | OK | [logika-status] pokvaren, odsečen, prazno, 403, 404, timeout → {"ok": false}; ponovljen poziv isti rezultat |
| 116 | Spolja | app/selfupdate.py:87 req = urllib.request.Request(_latest["url"], headers={"User- | app/selfupdate.py:87 | OK | [logika-status] zahtev sa User-Agent, URL iz _latest |
| 117 | Spolja | app/selfupdate.py:88 with urllib.request.urlopen(req, timeout=60) as r, open(part | app/selfupdate.py:88 | OK | [logika-status] odsečen / prazan / 500 → odbačen; ispravan → sačuvan (vidi B2) |
| 118 | Spolja | app/selfupdate.py:128 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags | app/selfupdate.py:128 | NE MOŽE (nema installera, AGENTS izuzetak P8) | Mirko: kad installer bude napravljen → Podešavanja → Verzija → Ažuriraj odmah → app se zatvori i sama otvori u novoj verziji → ako ne, pošalji data/updates/setup.log i dnevnik [logika-status] |
| 119 | Spolja | app/selfupdate.py:130 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags | app/selfupdate.py:130 | NE MOŽE (isto kao #100) | Mirko: isto kao #100 [logika-status] |
| 120 | Spolja | app/update.py:47 r = subprocess.run([exe, *args], cwd=APP_DIR, capture_output | app/update.py:47 | NALAZ L11 | [logika-status] git katalog: ažurno, iza, lokalna izmena, origin nedostupan OK; bez upstream → „fatal: no upstream…“ u spisku izmena |
| 121 | Spolja | app/update.py:84 r = subprocess.run([str(py), "-m", "pip", "install", "-q", " | app/update.py:84 | OK | [logika-status] requirements promenjen u origin → pip -r pokrenut, pip_error=false, izlaz dodat u "out" |
| 122 | Spolja | app/update.py:97 subprocess.Popen([sys.executable, str(APP_DIR / LAUNCHER), " | app/update.py:97 | NE MOŽE (Windows restart pokretača) | Mirko: Podešavanja → Verzija → Ažuriraj odmah (razvojna kopija) → prozor se osveži sam sa „Ažurirano: X“ → ako ostane stara verzija ili nema prozora, pošalji dnevnik [logika-status] |
| 123 | Spolja | app/winsetup.py:93 r = subprocess.run([str(tmp), "-c", "import sys;print('PREFI | app/winsetup.py:93 | NE MOŽE Windows .exe iz venv | Mirko: posle instalacije pokreni Košnicu Laser → u Task Manager-u piše „Košnica Laser“ sa njenom ikonicom, ne „Python“ → ako piše Python, pošalji snimak i data/logs dnevnik |
| 124 | Spolja | app/winsetup.py:152 r = subprocess.run(["powershell", "-NoProfile", "-ExecutionP | app/winsetup.py:152 | NE MOŽE (Windows PowerShell prečica) | Mirko: posle instalacije na radnoj površini prečica „Košnica Laser“ sa ikonicom app → dvoklik otvara app → ako ne, pošalji dnevnik [logika-status] |
| 125 | Spolja | app/winsetup.py:470 subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[- | app/winsetup.py:470 | NE MOŽE (Windows deinstalacija) | Mirko: Podešavanja → Deinstaliraj → prečica nestane i app se ugasi → sada se NE gasi (L12); posle popravke ponoviti; ako ne, pošalji dnevnik [logika-status] |
| 126 | Spolja | app/winsetup.py:590 subprocess.Popen(["explorer", "/select,", str(Path(path))], | app/winsetup.py:590 | OK | [logika-status] show_in_folder se nigde ne poziva (grep) |
| 127 | Spolja | install.pyw:61 p = subprocess.Popen([str(c) for c in cmd], cwd=APP, stdout= | install.pyw:61 | NE MOŽE (Windows venv) | Mirko: prvi put „Install Kosnica Laser.vbs“ → prozor instalacije ide do „Gotovo“ → ako stane, pošalji data/logs/install.log [logika-status] |
| 128 | Spolja | install.pyw:132 subprocess.Popen([str(PYW), str(APP / "KosnicaLaser.pyw"), " | install.pyw:132 | NE MOŽE (Windows) | Mirko: posle „Gotovo“ app se sama otvori → ako ne, pošalji data/logs/install.log i dnevnik [logika-status] |
| 129 | Spolja | /api/update GET: nova, najnovija, {ok:false}, prekid; POST: greška | dopisano | OK | [korisnik-status] t3b, poruka „Lažno: ažuriranje nije uspelo.“ u dijalogu |
| 130 | Spolja | lokalni server ne odgovara (Panel, Otvori, Podešavanja) | dopisano | NALAZ K4 | [korisnik-status] t4 |
| 131 | Spolja | GitHub Releases katalog: ispravan, drugi oblik, ista/starija verzija, -beta, 'latest', pokvaren, odsečen, prazno, lista, | dopisano | NALAZ L11 | [logika-status] katalog_selfupdate.py (4 oblika → izuzetak, ostalo OK) |
| 132 | Spolja | GitHub preuzimanje Setup.exe: ispravan, odsečen, prazno, HTML iste dužine, bez size, 500 | dopisano | OK | [logika-status] katalog_selfupdate.py |
| 133 | Spolja | git ažuriranje: ažurno, iza, lokalna izmena, uspeh, requirements, origin nedostupan, bez upstream | dopisano | NALAZ L11 | [logika-status] katalog_git.sh |
| 134 | Spolja | /health pokretača: 11 odgovora | dopisano | OK | [logika-status] katalog_health.py |
