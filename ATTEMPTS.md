# ATTEMPTS — Košnica Laser

Pre ovog repoa (pečati, 3.12.2026) — detalji u `vajb-osnova/docs/KOSNICA_LASER_PREDAJA.md`:
- TESTRD1 (samo sloj sečenja) — **ne radi**: panel ga ne prikazuje (uzrok nepoznat).
- RDA (kopija T2SRCE), RDB (gravura + sečenje, naš pisač) — **radi**.
- A4PECAT (x preslikan) — na panelu normalno, nije pušten. A4PECAT2 (x, y nadole) — **radi**, na gumi u ogledalu kako treba.
- Glava na X 0 → alarm „Not enough buffer space“ — rešava se ručno (Origin 30–40 mm od ivice).

## 0.1.1 (5.12.2026, QA 05.12)
- `parseNum` koji briše sve tačke (predlog iz potvrde) — **ne valja sam**: „0.08“ bi postalo 8. Tačka je hiljada samo u obliku `1.300` / `12.345.678` (prva grupa bez vodeće nule), inače decimalna.
- L1, K2, K3, L12 popravljeni sa testom koji je padao pre popravke; nijedna popravka nije vraćena.

## 0.1.0 (4.12.2026)
- Popuna oblika Pillow `polygon` — **ne radi tačno**: boji i ivični piksel (gravura 1 red/kolona preko ivice). Zamenjeno sopstvenim presecima po sredini reda.
