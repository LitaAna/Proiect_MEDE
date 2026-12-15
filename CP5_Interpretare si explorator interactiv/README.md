# CP5 — Explorator PM2.5 în București

MEDE · U12 · Liță Ana-Maria-Larisa

## Deschiderea aplicației

Deschide prin dublu clic **`explorator/index.html`** în Chrome, Edge sau Firefox. Aplicația este deja pregătită și funcționează local, fără server, instalare Python sau internet. Păstrează toate fișierele din folderul `explorator` împreună.

## Ce se poate explora

- Filtre cerute: **perioadă, stație (obiect), sursă și grup**.
- Filtre suplimentare: metoda PCA/UMAP, anotimp, intervalul zilei și observații neobișnuite.
- Grupările în reprezentarea redusă și aceleași observații în temperatură–PM2.5.
- Profilurile grupurilor, evoluția în timp și comparații între stații, anotimpuri și intervalele zilei.
- Componentele PCA, coeficienții și corelațiile cu variabilele originale.
- Tabelul observațiilor, export CSV al selecției și salvare PNG a graficelor.

Filtrele modifică selecția afișată; **nu refac modelele**. Numerele grupurilor nu au identitate comună între surse sau metode. Modelul PCA prezentat este cel al întregii cohorte, chiar dacă tabelul observațiilor este filtrat.

## Date și continuitatea CP4

Matricea CP2 este păstrată nemodificată: 6.067 observații complete din 6.148, patru stații (B-12, B-14, B-21, B-26), perioada 13.10.2025–31.10.2026. Unitate: stație × zi × interval de 6 ore.

Surse: RNMCA — PM2.5 (µg/m³); Open-Meteo — temperatură (°C) și vânt (km/h).

Intervale păstrate din matrice: noapte 00–06, dimineață 06–12, prânz 12–18, seară 18–24. Anotimpul este păstrat din CP2, nu reatribuit în aplicație.

Se reproduc modelele CP4, seed 42: standardizare separată pe sursă; PCA 1→1 / 2→2 / 3→2; UMAP n_neighbors=15, min_dist=0.1, metrică euclidiană, compatibility_layout=True; K-means k=2..6, ales prin silhouette pe aceiași 1.000 de indici, grupuri de minimum 1% din observații. Isolation Forest (300 arbori, seed 42), scor peste percentila 99. Bootstrap-ul CP4 nu se reexecută pentru simpla vizualizare CP5.

## Reproducerea de la zero

Python 3.12. Din folderul CP5, creează un mediu separat:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Deschide **`CP5_interpretare.ipynb`** în Jupyter sau într-un editor cu suport pentru notebook-uri. Selectează kernelul mediului `.venv`, repornește kernelul și execută toate celulele în ordine. Notebook-ul citește matricea, reface PCA/UMAP și clusteringul și generează datele aplicației și rezultatele interpretării. Prima rulare poate dura câteva minute.

Alternativ, pentru regenerarea acelorași date fără interfață notebook:

```powershell
.\.venv\Scripts\python.exe -X utf8 CP5_pregatire.py
```

Nu este necesar niciun fișier din folderul CP4, acces la alt folder de pe Desktop sau descărcarea unor date externe. Scriptul folosește numai matricea inclusă în `date/`. La regenerare, fișierele de rezultate cu aceleași nume sunt înlocuite. Coordonatele afișate sunt rotunjite la șase zecimale; valorile măsurate sunt păstrate în datele aplicației.

## Fișiere

- `explorator/`: aplicația completă (`index.html`, `styles.css`, `core.js`, `app.js`, `date_explorator.js`).
- `date/CP2_matrice.xlsx`: datele de intrare.
- `CP5_pregatire.py`: pregătirea reproductibilă a modelelor și rezultatelor.
- `CP5_interpretare.ipynb`: notebook-ul de interpretare și verificare.
- `CP5_rezultate/profil_grupuri.csv`: caracteristicile grupurilor în unități fizice.
- `CP5_rezultate/componente_PCA.csv`: coeficienții, corelațiile și varianța explicată pentru componente.
- `CP5_rezultate/comparatii_CP0.csv`: comparațiile descriptive între stații, anotimpuri și intervale.
- `CP5_rezultate/rezumat_CP5.md`: răspunsul descriptiv la întrebarea inițială și limitele lui.
- `previzualizare.png`: captură a aplicației.

## Limite

Rezultatele descriu observațiile complete disponibile; nu demonstrează cauzalitate sau diferențe semnificative statistic. Acoperirea anotimpurilor și numărul observațiilor sunt inegale; datele sunt dependente în timp și între stații. PM2.5 agregat la 6 ore nu este o medie zilnică validată pentru comparații legale.

Numai setul combinat are reducere dimensională efectivă. Axele UMAP nu au semnificație fizică directă, iar separările vizuale nu dovedesc grupuri naturale exclusive. Pentru unele date meteorologice, UMAP folosește fallback aleatoriu după inițializarea spectrală. Numărul observațiilor neobișnuite depinde de prag și reprezentare; acestea nu sunt erori confirmate sau categorii de risc.

## Repository și linkul exploratorului

Repository: https://github.com/LitaAna/Proiect_MEDE

Aplicația este pregătită pentru găzduire statică: folderul `explorator` poate fi publicat pe GitHub Pages sau un serviciu echivalent. Deschiderea locală nu generează un link public. Publicarea nu a fost făcută automat.

Nu încărca `.deps`, `.browsers`, `.qa`, `.numba_cache`, `__pycache__`, `.venv` sau `.ipynb_checkpoints`; sunt ignorate prin `.gitignore`.
