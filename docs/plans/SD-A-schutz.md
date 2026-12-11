# SD-A Schutz – lesender Abruf, Id-Leser, Pipeline-Termin – Plan

Shipdata-Session `ships-2026.12.1`, Task 1 von 5 (SD-A … SD-E, dann Release). Repo `sc-cargoplan-shipdata`, Branch
**`feat/sd-a-schutz`** ab `main` `f18c521`. Merge `--no-ff` erst nach Martins Abnahme; Martin pusht.

## Freigabe (Martin, 11.12.2026) mit Korrekturen

**Freigabe:** Schedule aussetzen wie geplant (Cron auskommentieren mit Marker, Test auf Pausenzustand, kein
`gh workflow disable`). Die Präzisierung mit `tests/test_workflow.py` ist ratifiziert. SD-B bekommt den
Akzeptanzpunkt „Schedule wieder an, Test zurück“. Keine SD-Nummer für SD-A, **SD15 ist für SD-B reserviert**.

- **K1 Reihenfolge:** Der Dispatch auf `feat/sd-a-schutz` setzt voraus, dass der Branch auf GitHub liegt. Nach den
  Commits aus Schritt 1 und 2 **Stopp**, Martin pusht den Branch; erst dann Schritt 3. Der Merge `--no-ff` bleibt am
  Ende nach der Abnahme.
- **K2 kein Key:** Lokal gibt es keinen `MOTHERLODE_API_KEY`, und Martin legt keinen an. Fehlen GUID oder `rsiId` auf
  `/ops/cargo`, steht das als offene Lücke in `docs/sd-a-abruf.md`. Für SD-B werden zwei Wege genannt, aber nicht
  gebaut:
  - ein Report-Schritt auf dem Runner, der je Schiff nur `id`, `rsiId` und Name als Artefakt schreibt (A17-konform,
    keine Grids);
  - Key-Rotation.

  SD-A bleibt in diesem Punkt offen, blockiert aber nicht.
- **K3 TASKS.md:** Befund 3 wird ein eigener Punkt unter SD-B: „Merge-Regel: Fällt der Slug eines Datensatzes unter
  der neuen Regel auf eine bestehende Datei (Hyūn → hyun), wird die Datei mit dem abweichenden Slug (hy_n.json)
  entfernt und im Lauf-Report als merged genannt; SD6 missingSince greift dafür nicht.“ Martins Festlegung „hyun.json
  bleibt, hy_n.json entfällt“ ist unverändert. Dedupe allein reicht laut Befund 3 nicht.
- **Zusatz Abrufbeleg:** der Satz, dass die im Startprompt angenommene Umbenennungs-Erkennung (H2 v0.9.1) in der
  Pipeline nicht existiert und SD-B sie als Stopp-Regel einführt.

## Kontext

Sciirof hat am 10.12.2026 die Motherlode-`id` aller Schiffe auf eine datenbankgenerierte GUID umgestellt; die frühere
RSI-Id steht in `rsiId`. Bevor SD-B etwas baut, muss feststehen, was der nächste automatische Lauf mit dieser Antwort
täte. SD-A ändert an der Pipeline nichts außer gegebenenfalls dem Schedule.

## Befund aus dem Code (Planphase, nur gelesen)

1. **Die Pipeline liest die Motherlode-`id` nirgends.**
   - Datei-Id = Slug aus dem **Namen**: `Get-ShipId`, `tools/import-motherlode.ps1:113-118`, Aufruf `:484`.
     Die Regel: Kleinschreibung, `[^a-z0-9]+` → `_`, dazu `$IdOverrides` (`:77-81`). Aus „Hyūn“ wird `hy_n`.
   - `fetch.join` kopiert alle API-Felder samt `id` nach `work/catalog.json` (`tools/shipdata/fetch.py:125`).
     `check_api` prüft `id` nicht (`fetch.py:99-116`), und danach liest niemand das Feld.
   - Alles Weitere hängt an der Datei-Id oder an `className`/`modelKey`:
     - Manifest `ships`: `manifest.py:37`
     - Diff und Import-Report: `stages.py:130-148`, `import-motherlode.ps1:533`
     - `overrides.json`: `stages.py:146, 301`
     - Holo und Umriss per `modelKey`: `import-motherlode.ps1:100-106`, `stages.py:65-68`
     - Model-Map: `import-motherlode.ps1:540, 559`
   - Eine numerische `id` gibt es nur in Test-Fixtures: `tests/conftest.py:36`, `tests/test_fetch.py:15-23`.
   - Die App liest keine Motherlode-Id. Ihr `ShipJsonContext` steht auf `UnmappedMemberHandling.Disallow`, also lehnt
     sie unbekannte Felder in Schiffsdateien ab. Ohne Schema-Bump kommen GUID und `rsiId` nicht in die Dateien.
2. **Eine Umbenennungs-Erkennung gibt es nicht.**
   - Eine Umbenennung kommt als „neu + verschwunden“ an.
   - Gestoppt wird erst bei **mehr als 3** neu verschwundenen Schiffen ohne Basis (`rules.py:5, 60-65`).
   - Ein neues Schiff ohne neues Modell löst keinen Judge-PR aus.
   - Beleg ist der Lauf vom 01.12. (`state/last-run.json`): `1 new (hy_n), 1 newly gone (hyun)`, 0 Findings,
     veröffentlicht.
3. **In `ships-2026.12` hatte Motherlode nur einen Hyūn-Datensatz.** Laut Manifest:
   - `hyun` hat `missingSince 2026-12-01` und `source` vom 21.11.;
   - `hy_n` ist der lebende Eintrag mit `source` vom 24.11.

   Das Duplikat kommt also aus SD6 („nie löschen“), nicht von upstream. Faltet die neue Slug-Regel „Hyūn“ zu `hyun`,
   wäre `hyun` „back“ und `hy_n` „newly gone“, und `hy_n.json` bliebe per SD6 bestehen. Deshalb gibt es K3.
4. **Nächster automatischer Lauf:** cron `23 4 1 * *`, also **01.01.2027, 04:23 UTC**.
5. **Punkt-Release:** `next_version` (`workflow.py:35-39`) vergibt die nächste freie `.N`. Ein Dispatch ohne Dry-Run
   im Dezember heißt also `ships-2026.12.1`.
6. **Alte Motherlode-Ids** sind nirgends gespeichert, und es gibt keinen alten Katalog mehr. „`rsiId` == alte `id`“
   lässt sich nicht belegen. Ersatz: `rsiId` vorhanden, numerisch, eindeutig; Name und `className` passen zur Datei.
7. **Zählung:** Der Pin hat 110 Dateien, der Katalog vom 01.12. 101 Schiffe. 9 Dateien haben keinen Eintrag.

**Aussage:** Der Id-Wechsel allein ist für die Pipeline unsichtbar. Gehen mit ihm 1–3 Umbenennungen einher, stoppt
der Lauf nicht. Die Bedingung des Startprompts („Stopp nicht belegbar → Schedule aussetzen“) ist damit erfüllt.
Gegenargument: Der Termin ist erst in drei Wochen, und ein vergessenes Wieder-Einschalten kostet einen Monatslauf.
Abhilfe ist der Akzeptanzpunkt in SD-B.

## Schritte

1. Branch, dieser Plan, Commit `SD-A: plan`.
2. Schedule aussetzen:
   - In `.github/workflows/ship-data.yml` werden `schedule:` und die Cron-Zeile auskommentiert, mit Marker
     `paused by SD-A`.
   - `tests/test_workflow.py` prüft den Pausenzustand.

   Commit `SD-A: pause the monthly schedule until SD-B`. **Stopp: Martin pusht den Branch (K1).**
3. Martin startet den Dispatch auf `feat/sd-a-schutz` mit `dry-run` ✓. Der Lauf macht einen API-Call, `pytest` läuft
   komplett mit den Pins, dazu echter Import und Diff gegen `ships-2026.12`. Kein Entwurf, kein Gate, kein Commit.
4. Auswertung: `gh run view --log`; `gh run download -n reports-chain` in einen Ordner außerhalb des Repos.
   `diff.json` und `verify.json` zeigen, was der 01.01. täte.
5. Ein GET von `https://cryon.rocks/ops/cargo` ohne Key, geparst mit `fetch.fetch_page()` und
   `fetch.ships_array_text()`. Das Spike-Skript und die Rohantwort liegen außerhalb des Repos (A17).
   - Je Schiff geprüft: GUID-Format, `rsiId`, Hyūn-Anzahl, neue Schiffe.
   - Join zur Datei-Id über die `Get-ShipId`-Regel, mit Gegenprobe gegen `diff.json`.
   - Fehlen die Felder, siehe K2.
6. Abrufbeleg `docs/sd-a-abruf.md`:
   - Tabelle ohne Rohdump, GUID auf 8 Zeichen gekürzt;
   - Liste der Id-Leser, Lauftermin, Dry-Run-Ergebnis;
   - Aussage „Schedule ausgesetzt“ und den Zusatz zu H2;
   - Folgen für SD-B.
7. `TASKS.md`: Abschnitt der Session mit SD-A … SD-E + Release. SD-A mit Befund; SD-B mit Merge-Regel (K3), Stopp-Regel
   für Umbenennungen und „Schedule wieder an, Test zurück“.

## Dateien

- `.github/workflows/ship-data.yml`
- `tests/test_workflow.py`
- `docs/plans/SD-A-schutz.md` (neu)
- `docs/sd-a-abruf.md` (neu)
- `TASKS.md`

## Akzeptanz (Martin)

- Dispatch-Lauf auf `feat/sd-a-schutz` mit Link. `pytest` komplett im Log, die Zusammenfassung wörtlich zitiert.
- `docs/sd-a-abruf.md` mit:
  - Tabelle (≈ 101 + 9);
  - Liste der Id-Leser;
  - Lauftermin 01.01.2027 04:23 UTC;
  - Aussage **„Schedule ausgesetzt“**;
  - Ergebnis des Dry-Runs am Katalog vom Abruftag.
- Vor jedem Commit `git status` ohne Binärdateien und ohne Katalog (A17).
