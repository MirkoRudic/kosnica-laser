# Košnica Laser — specifikacija

## Svrha
Jedno mesto za rad sa laserom u radionici Ožiljak: uneseš sliku, SVG, tekst ili oblik, rasporediš na ploču materijala, podesiš slojeve, vidiš kako će izgledati na panelu mašine i sačuvaš `.rd` koji nosiš USB-om u laser. Zamena za Inkscape + RDWorks.

## Delovi i scenariji

### Zaglavlje
- Otvori → izbor fajla (PNG, JPG, BMP, WEBP, GIF, TIFF, SVG) → objekat na sredini ploče (smanjen ako ne staje).
- Poništi / Ponovi (Ctrl+Z / Ctrl+Y) → svaka izmena posla je jedan korak.
- Dizajn / Panel → prelaz između crteža i pregleda fajla.
- Izvezi → Panel. Podešavanja. Ugasi → pita; ako ima izmena posle poslednjeg izvoza: Otkaži / Ugasi bez izvoza / Izvezi.

### Dizajn
- Dodaj: Slika, SVG, Tekst („Ožiljak“, menja se desno), Pravougaonik, Krug. Prevlačenje fajla u prozor = Otvori.
- Slika ide u sloj Slika; tekst u Gravuru; oblici u Sečenje; SVG: popune u Gravuru, crvene linije u Sečenje, ostale linije u Liniju.
- Klik na objekat (na ploči ili u spisku) ga bira; prevlačenje ga pomera; kvadratić dole desno menja veličinu (slika, tekst, SVG i krug čuvaju odnos; Shift = slobodno).
- Desno za izabrani objekat: sloj, X/Y, širina × visina, tekst, zaobljenje (pravougaonik), za sliku Prag / Dithering, prag, svetlina, kontrast, invertuj; Dupliraj, Obriši.
- Slojevi: Slika, Gravura (popuna), Linija, Sečenje — svaki sa brzinom (mm/s), snagom (%), razmakom linija (gravura) i okom (ide / ne ide u fajl). Snaga samo 0–100 %, brzina i razmak veći od 0: drugačija vrednost se ne prihvata (poruka), a server odbija posao sa takvom vrednošću (i iz materijala).
- Brojevi u poljima: tačka za hiljade, zarez za decimale (`1.300` = 1300, `0,08`); tačka koja nije grupa hiljada je decimalna (`0.08`, `1.5`).
- Materijal: izbor puni vrednosti slojeva i ogledalo; Širina × visina ploče; Ogledalo.
- Tastatura: Esc odbeleži, Delete obriše, strelice 1 mm (Shift 10 mm), Ctrl+C/X/V/D, Ctrl+O, Ctrl+S (izvoz).
- Podnožje: provere — Na ploči / Izlazi van ploče, Brzina i snaga (crveno kad sloj koji se koristi nema vrednost), upozorenja za stvari koje nisu proverene na mašini.

### Panel
- Fajl se napravi i ponovo pročita; svaka izmena posla dok je Panel otvoren (Poništi/Ponovi, prevučen fajl) ponovo pravi pregled, a Sačuvaj upisuje baš posao koji Panel pokazuje. Ime fajla nije korak za Poništi.
- Prikaz kao na panelu mašine (crno, gravura sivo, linije u boji sloja), preslikan levo-desno kao pravi panel.
- Spisak slojeva iz fajla (redni broj, boja, brzina · snaga), veličina fajla.
- Ime fajla: do 8 velikih slova/brojeva/_, ostalo se ne može otkucati.
- Sačuvaj .rd → Windows „Sačuvaj kao“ (počinje u poslednjem folderu) → poruka sa putanjom.

### Podešavanja
Izgled (tema), Prozor (ostani pored sata), Dnevnik, O programu, Verzija (Proveri / Ažuriraj odmah), Deinstaliraj.

### Rad se ne gubi
Posao se čuva stalno; zatvoren prozor ili restart vraća sve. Posle gašenja (Ugasi ili X) počinje prazno.

## Šta namerno ne radi (za sada)
- PDF i DXF uvoz, sivi tonovi (promenljiva snaga), slanje direktno na mašinu, GRBL/gcode, šablon pečata, zalet pored crteža (Origin se namešta ručno).

## Nije provereno na pravoj mašini
- Fajl sa više od 2 sloja; fajl samo sa sečenjem (TESTRD1 se nije prikazao); slojevi Linija i boje osim crne i plave.
- Šta znači ogledalo za drvo (je li „normalno na panelu“ = normalno na materijalu).
- Fotografija (dithering) — samo pečati od gume su rađeni ovim pisačem.
- Ništa od ovoga nije pokrenuto na Windows-u: prozor, ikonica, „Sačuvaj kao“, ažuriranje.
