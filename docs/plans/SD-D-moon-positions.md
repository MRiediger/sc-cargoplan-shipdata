# SD-D – Positionen: Monde in `positions[]`, Outposts in `surface[]` (Repo `sc-cargoplan-shipdata`)

Branch `feat/sd-d-moon-positions` ab `main` (`6064e37`). **Freigabe 12.12.2026** mit P1–P4, den Festlegungen 1–4 und
zwei Ergänzungen: dem Hauling-Stopp bei Festlegung 3 und Calliope unter SD-E. Dieser Plan geht wörtlich nach
`docs/plans/SD-D-moon-positions.md` (erster Commit auf dem Branch). Martin pusht.

## Kontext

App v0.10.1, Gate B23: zwei none bleiben als „Datenbefund Rayari/Shubin“. Die Collect-Zeilen nennen keinen Mond
(„Collect Waste from Rayari McGrath Research Outpost.“). In `positions.json` (Pin und `ships-2026.12`) fehlen
Rayari, Shubin und Calliope. Task-Frage „Quelle oder Filter?“

**Befund (CC, 12.12.2026, gelesen aus `starmap_positions.json` der Commits `3cc8072` und `997c6a2`, Scratch):**
- **Filter, nicht Quelle.** Alle Orte stehen in der Starmap: Rayari Cantwell/McGrath (Clio), Anvik/Kaltag
  (Calliope), Deltana (microTech), Shubin SM0-10/13/18/22, SMCa-6/8, SPMC-3/5/10/11/14, SCD-1, SAL/SPAL (Lyria), dazu
  Calliope als `Moon`. `positions.build` nimmt nur `Manmade*`, `Planet`, `Star` und die Orte, die ein Pool nennt.
  Kein Pool nennt Calliope, und kein Pool nennt die Rayari-Outposts (der Pool sagt „Clio“).
- **Zahlen bei `997c6a2`:**
  - 18 Monde, 8 schon in `positions[]`, also +10.
  - 360 sichtbare Outposts mit eindeutiger uuid, 54 schon über Pools in `positions[]`, also **306 nach `surface[]`**
    (Stanton 265, Pyro 41).
  - Jeder Parent ist ein Mond (189) oder ein Planet (117).
  - 0 Namenskollisionen in `surface[]` und gegen `positions[]` mit Monden.
  - 28 bestehende Positionen verschieben sich um mehr als 1 km gegenüber `3cc8072`: 13 Manmade, 12 Outpost, 2 Moon,
    1 LandingZone (= SD-A Befund 6).
- **Warum ein eigenes Root-Array.** App v0.10.1 prüft Pools exakt per Name (`TemplateMatch.cs:173–174`). Hätte ein
  Outpost eine Position in `positions[]`, löste „Rayari Cantwell Research Outpost on Clio“ per `Cleaned` auf den
  Outpost auf statt per `Body` auf Clio. Der Outpost steht nicht im Pool `['Clio']`, also brächen heutige Treffer
  (B23b). `HaulingFiles.cs:177` liest nur `positions`, und Unbekanntes wird übersprungen
  (`UnmappedMemberHandling.Skip`). Deshalb sieht v0.10.1 `surface[]` nicht.

## Festlegungen (Martin, 12.12.2026)

1. Monde nach `positions[]`, `parent` = Planet. Outposts nach neuem Root-Array **`surface[]`**, gleiche Form wie
   `positions[]`, `parent` = Mond oder Planet. `schemaVersion` bleibt 1.
2. Regel statt Liste: alle sichtbaren Outposts (`type` `Outpost`, nicht `hidden`) aller drei Systeme mit eindeutiger
   uuid, die nicht schon in `positions[]` stehen; alle 18 Monde.
3. Kollision eines `surface[]`-Namens mit `positions[]` oder doppelter Name je System (K3) → **Stopp mit Liste**
   (`check.problems` → `Stop('verify', …)`), kein „erster gewinnt“ wie in `build` für `positions[]`. **Gemeint ist der
   Hauling-Stopp (`stage.py`, K2), kein Release-Stopp:** Status `failed`, Exit 0, die Hauling-Dateien des Vorgängers
   werden getragen, die Schiffsseite bleibt unberührt, `hauling-pr` meldet es als Issue. So steht es auch in SD16.
4. App-Repo: nur eine Zeile unter „Als Nächstes“ in `TASKS.md`: `surface[]` einlesen, `InPools` über den Parent prüfen.
   Nicht bauen (A4).

## Präzisierungen in der Planphase, ratifiziert durch Freigabe

- **P1 Ort des Format-Addendums.** Im Shipdata-Repo gibt es keine `docs/hauling-data-format.md`. Das Format liegt nur
  in `sc-cargoplan/docs/hauling-data-format.md`, und `CLAUDE.md` und `positions.py` verweisen dorthin. Vorschlag: das
  Addendum SD-D dort, im selben App-Commit wie die TASKS-Zeile (nur Doku). Hier dazu SD16 in `docs/decisions.md` und
  die Domänenzeile „Hauling-Daten“ in `CLAUDE.md`.
- **P2 „heute rot“.** Der Test „jeder Pickup-/Dropoff-Ort aller 587 Templates hat eine Position in `positions[]`“ ist
  heute **grün**, weil `check.problems` genau das bei jedem Lauf prüft. Rot an den Monden ist ein anderer Test: „alle
  Monde in `positions[]`“. Beide kommen, aber nur der Mond-Test und die `surface[]`-Tests sind Rot-zuerst-Belege.
  Grundlage ist ein synthetisches Fixture, denn die Starmap ist CIG-Material (A17). Die Prüfung über die echten 587
  Templates läuft als Zahl lokal und im Dispatch.
- **P3 Golden „gegen den Stand des Laufs“.** Unit-Test: `build` mit `surface` liefert `positions[]` byte-gleich zu
  `build` ohne `surface`, plus die Monde. Echte Daten: lokale Messung gegen `ships-2026.12`. Erwartet sind 147
  Einträge gleich, 28 verschoben, +10 Monde, 0 weg, 0 umbenannt und `surface` 306 neu. Die Zahlen kommen in
  TASKS.md, Beleg ist der Dispatch-Dry-Run.
- **P4 Diff zählt `surface[]`.** `diff.compare` vergleicht heute nur `positions`. Eine Änderung nur in `surface[]`
  würde nicht als `changed` gelten (SD14: ein Hauling-Diff allein released). Deshalb gibt es einen eigenen Block
  `surface` (neu/weg/umbenannt/verschoben) und `changed` schließt ihn ein. Das Changelog bekommt die Zeile
  „Surface places: …“.

## Erwartung für den Handtest (korrigiert, so auch in TASKS.md unter SD-D)

Mit **App v0.10.1** ändern sich nur die none-Fälle, deren Scan den Mond nennt (Body-Schritt, z. B. „… on Calliope“ löst
jetzt auf Calliope auf). Die **Rayari-/Shubin-Karten ohne Mond bleiben none**, bis die App `surface[]` liest und
`InPools` über den Parent prüft. Zusätzlich gilt: Der Pool von Junior Small 59.750 Agricultural Supplies
(`…AgriculturalSupplies_Stanton4_SmallGrade`) nennt Calliope nicht. Anvik/Kaltag passen also auch mit dem App-Fix
nicht. Das ist ein Datenbefund wie SD-E (Hub-Pools), keine Aufgabe von SD-D. Die Akzeptanz misst nur, was Daten allein
leisten.

**Calliope unter SD-E (Freigabe, 12.12.2026):** Der Befund kommt in TASKS.md als **Kandidat für eine dritte
Override-Zeile unter SD-E**. Martin entscheidet beim SD-E-Start anhand von `scans.log`. Der Befund ist kein Auslöser
für eine Regel.

## Umsetzung (nach Freigabe)

1. **Tests zuerst, rot sehen**, synthetische Fixtures:
   - `tests/test_hauling_positions.py`:
     - Monde kommen in `positions[]` mit `parent` Planet.
     - Outposts außerhalb der Pools kommen in `surface[]` mit `parent` Mond/Planet.
     - Versteckte Outposts und solche mit geteilter uuid kommen nicht nach `surface[]`.
     - Ein Pool-Outpost steht nur in `positions[]`.
     - Golden P3: `positions[]` bleibt ohne Monde gleich.
   - `tests/test_hauling_check.py`:
     - Kollision `surface`↔`positions` → Problem mit Liste.
     - Name doppelt in `surface[]` → Problem.
     - `surface[]` unsortiert → Problem.
     - `surface`-Parent ist kein Mond/Planet aus `positions[]` → Problem.
     - Pool-Name nur in `surface[]` → Problem: Pools prüfen gegen `positions[]`.
     - Jeder Pool-Ort hat eine Position (P2).
   - `tests/test_hauling_diff.py`: `surface` neu/weg/verschoben; `changed` bei einer Änderung nur in `surface`; alte
     Datei ohne `surface` gilt als leer.
   - `tests/test_hauling_stage.py`: `positions.json` trägt `surface`; die Summary nennt die Zahl; ein Stopp bei
     Kollision listet die Namen.
2. **Code:**
   - `tools/shipdata/hauling/positions.py`: `TYPES` + `Moon`; `SURFACE_TYPES = ('Outpost',)`. `build` gibt
     `(positions, surface, hints)` zurück. Für `surface` gilt: nicht `hidden`, uuid nicht in `positions`, `parent` per
     Name aus `positions ∪ surface`, sortiert nach System, dann Name, ohne Dedupe (Stopp in `check`).
   - `check.py`: dieselben Feldprüfungen für `surface[]`, K3 über beide Arrays je System, Sortierung, Parent-Regel.
   - `diff.py`: P4.
   - `stage.py`: `positions_doc['surface']`, die Zahl in `hauling-positions` und `log.num`.
3. **Doku:**
   - SD16 in `docs/decisions.md`: Kontext, Entscheidung, Gegenargument (zwei Arrays, die App muss mergen; Dateigröße
     ca. 42 → 130 KB), Konsequenz.
   - `CLAUDE.md`, Domänenzeile „Hauling-Daten“.
   - TASKS.md SD-D: Befund, Präzisierungen, Erwartung, Zahlen.
   - App-Repo (P1): Addendum SD-D in `docs/hauling-data-format.md` und die Zeile unter „Als Nächstes“, eigener kleiner
     Branch, Merge nach Martins Abnahme.
4. **Lokale Messung** (Scratch-venv, Starmap `997c6a2` aus dem Scratch, nie im Repo): Zahlen P3 und Dateigröße.
5. **Stopp für Martins Push**, dann **Dispatch** `dry-run` auf dem Branch (Martin klickt). Bericht lesen: `hauling-positions` und `hauling-diff`
   müssen die Zahlen von P3 nennen, `pytest` grün, die Schiffsseite unverändert, und der einzige Stopp bleibt der
   bekannte 600i EE.

## Akzeptanz (Vorschlag für TASKS.md)

- [ ] Tests zuerst rot (Mond-Test, `surface[]`, Kollision/K3, Diff `surface`), dann grün
- [ ] `positions[]`: +10 Monde mit Parent Planet, 147 unverändert, 28 verschoben (Quell-Commit), 0 weg/umbenannt
- [ ] `surface[]`: 306 Outposts (Stanton 265, Pyro 41), Parent Mond oder Planet, 0 Kollisionen
- [ ] Jeder Pool-Ort aller Templates in `positions[]` (587 bei `997c6a2`, die Zahl nennt der Lauf)
- [ ] Dry-Run grün bis auf den bekannten Stopp 600i EE, Link zum Lauf
- [ ] SD16, Format-Addendum (P1), App-TASKS-Zeile, CLAUDE.md
- [ ] Handtest-Erwartung wie oben festgehalten; die Prüfung am Download mit v0.10.1 im Release-Schritt

## Verifikation

- `pytest tests` komplett (lokal Scratch-venv bzw. `tools/local-wsl.sh test`), die Zusammenfassung wörtlich zitieren.
- Wegwerf-Skript im Scratch: `positions.build` auf der echten Starmap `997c6a2` gegen `ships-2026.12/positions.json`
  → Tabelle P3.
- Dispatch-Dry-Run: `gh run view` und das Artefakt `reports-chain` (außerhalb des Repos gelesen).
