# SD-B Id-Wechsel – GUID, `rsiId`, Schlüssel und Stopp-Regeln – Plan

Repo `C:\Dev\sc-cargoplan-shipdata`, Shipdata-Session `ships-2026.12.1`, Task 2 von 5. Branch **`feat/sd-b-guid-ids`** ab
`main` `ca16f1f`, Entscheidung **SD15**. Merge `--no-ff` erst nach Martins Abnahme, Martin pusht. Commits ohne
`Co-Authored-By` (CLAUDE.md des Repos).

## Context

Motherlode hat am 10.12. die `id` auf eine GUID umgestellt, die frühere RSI-Id steht in `rsiId`. SD-A hat belegt
(`docs/sd-a-abruf.md`):
- Die Pipeline liest die `id` nirgends. Die Datei-Id kommt aus `Get-ShipId(name)`
  (`tools/import-motherlode.ps1:113-118`), und aus „Hyūn“ wird `hy_n`.
- Eine Umbenennung kommt als neu + verschwunden an, und gestoppt wird erst ab 4 (`rules.py:5`).
- `ships-2026.12` trägt `hyun` (SD6-Rest) und `hy_n`.

Der Schedule ist deshalb ausgesetzt. SD-B baut die Erkennung und schaltet den Schedule wieder an.

## Zusammenfassung SD-B (Task-Text, TASKS.md:723-750)

- Schlüssel über Läufe: `modelKey` + normalisierter Name (NFD ohne Mn, ohne Leerzeichen, groß, wie App-D137). Die
  `id` ist kein Schlüssel.
- Die Slug-Regel faltet Diakritika: „Hyūn“ → `hyun`.
- Merge-Regel K3: `hy_n.json` wird entfernt und im Report als `merged` geführt; SD6 und die Variantenregel greifen
  dafür nicht.
- Umbenennung → Stopp. Verschwinden ohne Basis → Stopp. SD6 „wieder da“ bleibt.
- Id-Wechsel bei gleichem Schlüssel: eine Notice je Schiff.
- GUID und `rsiId` stehen nie in den Schiffsdateien.
- Dedupe von Datensätzen; Varianten bleiben getrennt.
- Schedule wieder an.

## Freigabe (Martin, 11.12.2026) mit Hinweisen

Freigegeben wie vorgelegt, einschließlich der Präzisierungen 1–9 und der Regel-Reihenfolge in `verify`. Die vier
Hinweise ändern den Bauplan nicht:

- **H1 (zu 7):** SD15 nennt als Konsequenz, dass jedes Flackern upstream künftig einen PR kostet. Beispiel: der 600i
  EE, weg am 18.11., zurück am 11.12.
- **H2 (zu 8):** SD15 trägt eine offene Folgeentscheidung. Beim ersten echten Rename entscheidet Martin zwischen:
  - die Datei des alten Namens bleibt als Alias (`follows: N`, Daten des neuen Schiffs, damit alte Ids in
    settings.json weiter laden);
  - sie wird entfernt wie `hy_n`.

  Nichts davon wird jetzt gebaut (A4).
- **H3:** `name_key` spiegelt D137 und faltet keine Satzzeichen. „Hull-A“ → „Hull A“ bei gleichem Slug ergibt einen
  Rename-Stopp. Das ist hinnehmbar; SD15 nennt es als bekannte Kante, behoben wird es nicht.
- **H4:** `..\sc-ship-outlines` ist unter `C:\Dev` nicht geklont. Fehlt der Ordner in Schritt 1, entfällt der Grep
  dort. Nur ein Treffer im Shipdata-Repo selbst ist ein Stopp.

## Präzisierung in der Planphase, ratifiziert durch Freigabe

1. **Id-Karte im Manifest:** `ships.<id>.ids = {guid, rsiId, name} | null`, Addendum zu SD2, eingetragen in
   `docs/manifest-format.md`. Keine Datei `ids.json`. Beleg auf der App-Seite: `ShipDataManifest.cs:239`
   `UnmappedMemberHandling.Skip`, `ManifestDto` (Zeile 221) liest kein `ships`-Element; der Tag v0.6.0 hat ebenfalls
   `Skip` (Zeile 169).
   **Auflage:** `ids` bleibt im Diff unverglichen wie `source` (Bedingung C). Sonst meldet der erste Lauf nach dem
   Einbau 102 Schiffe als `changed`. Dafür gibt es einen Test.
2. **Dedupe:** Zwei Katalog-Datensätze mit gleichem `modelKey`, gleichem Name-Key und gleichen Racks ergeben eine
   Datei. „Gleiche Racks“ ist derselbe Vergleich wie „racks were equal“: die Racks beider Konvertierungen gleich, wie
   `racksSha256`. Es bleibt der Datensatz, dessen Name die Diakritika trägt, mit Notice `duplicate` im Report.
   Bei verschiedenen Racks gibt es Stopp mit PR (`handcheck`), und Martin entscheidet. Ein Datumsfeld je Schiff wird
   nicht angenommen.
3. **Slug-Test gegen `ships-2026.12`.** Fixture: Datei-Id + `name` der 110 Dateien, nur Namen; der App-Pin
   `ships-2026.11.2` hat kein `hy_n`. Der Test erwartet genau eine Abweichung `hy_n → hyun`, `hyun → hyun` bleibt
   unverändert. Jede weitere Verschiebung macht ihn rot. Dann kommt statt einer neuen Slug-Regel die Id-Karte als
   Slug-Fixierung: Stopp und Rückmeldung an Martin, kein Weiterbauen.
4. **Rot/grün lokal** in einer Scratch-venv (Python 3.15, pytest 9.2.0) mit **pwsh 7**, das Martin per winget
   installiert. Fehlt es, laufen die pwsh-Tests über einen Shim mit Windows PowerShell 5.1, und als Beleg zählt dann
   nur der Dispatch. Das Gate mit den Pins ist ein Dispatch-Dry-Run am Ende, Martin klickt. **Sein Ergebnis ist die
   Akzeptanz von SD-B.**
5. **Quelle der Ids:** Die Feldnamen der API (`id`/`guid`/`rsiId`) belegt **zuerst** ein Report-Schritt auf dem
   Runner (Schritt 2 unten). Bis dahin nimmt die Id-Karte, was da ist, und lässt fehlende Felder `null`, statt zu
   raten:
   - `guid` = API-Feld, das laut Report die GUID trägt, sonst Seiten-`guid` per `className` (die Seite trägt sie
     belegt, SD-A), sonst `null`.
   - `rsiId` nur aus dem API-Feld `rsiId`, sonst `null`. Die Seiten-`id` wird nie als `rsiId` genommen (K2 offen).
   - Eine fehlende GUID ist erst ein Stopp, wenn der Report das GUID-Feld belegt hat (Regel „Schiff ohne GUID“).
6. **Id-Wechsel allein löst kein Release aus.** Die Notices kommen im nächsten Lauf mit Release, verglichen mit den
   Ids des letzten Release. Eine Namensänderung bei gleichem Slug zählt im Diff als Änderung und geht damit sicher
   zum Stopp.
7. **Verschwinden ohne Basis stoppt ab dem ersten Schiff.** Die Schwelle „> 3“ aus SD6 entfällt; SD15 ersetzt diesen
   Teil von SD6.
8. **Umbenennung:** Die Datei des alten Namens bleibt im Entwurf mit `missingSince` (SD6). Mit dem Merge des PR werden
   beide veröffentlicht. Gegenargument: Es bleibt ein Rest wie bei `hy_n`. Die Alternative „Entwurf entfernt die alte
   Datei, Merge = Zustimmung“ ist nicht gewählt: kein Lauf zerstört einen gültigen Stand (A11).
9. **`-IdsOnly` im Import-Skript:** Der Schalter schreibt nur `[{name, id}]` je Katalog-Schiff als Report und endet.
   Er ist der Prüfpunkt für den Slug-Test; eine zweite Slug-Implementierung in Python wird nicht gebaut.

## Regeln in `verify` (Reihenfolge für jedes neu verschwundene Schiff G)

1. **merged:** Ein anwesendes P ≠ G hat denselben `modelKey` und denselben Name-Key (aus dem `name` der Dateien). Dann
   wird `G.json` aus dem Stage entfernt, es gibt keinen Manifest-Eintrag und eine Notice `merged` „same ship as P“.
   Kein `missingSince`, kein `follows`.
2. **rename:** Ein in diesem Lauf angelegtes N hat denselben `modelKey` und einen anderen Name-Key → **Stopp**
   `rename G -> N`. Ebenso: gleiche Datei-Id, aber der Name-Key des Katalognamens weicht von `ids.name` des letzten
   Release ab → **Stopp**.
3. **variant / follows** (SD6): unverändert.
4. **gone** ohne Basis → **Stopp** je Schiff (`MISSING_STOP` entfällt).

**Ids** je anwesendem Katalog-Schiff:
- `ids.guid` des letzten Release ist `null` → Notice „id recorded“. Das ist der erste Lauf: n Notices = n Schiffe.
- `ids.guid` weicht ab → Notice „id changed“.
- Das Katalog-Schiff hat keine GUID → **Stopp**.

Ids von verschwundenen, `kept` und `follows`-Schiffen gehen aus dem letzten Manifest weiter.

## Schritte

1. A1: Grep nach `name_key|normaliz|unicodedata|NFD|duplicate` hier und, falls geklont, in `..\sc-ship-outlines`
   (H4). Bei einem Treffer im Shipdata-Repo Ist-Zustand melden und stoppen. Branch, Plan nach `docs/plans/SD-B-guid-ids.md`, Commit `SD-B: plan`.
   **Stopp: Martin pusht, Review im Master-Chat, wörtliche „Freigabe“.**
2. **Report-Schritt auf dem Runner (zuerst):** `fetch` schreibt nach dem einen API-Call `work/api-fields.json` und
   drei Zeilen ins Log. Inhalt:
   - je Feld der API-Schiffe Name, JSON-Typ und Anzahl (z. B. `id: str 102`, `rsiId: int 102`), dazu die Zahl der
     Werte im GUID-Format;
   - die Zähler „API id = page guid k/n“, „API rsiId = page id k/n“;
   - keine Werte, keine Grids, kein Katalog (A17). Die Datei geht ins Report-Artefakt.

   Test zuerst (rot, dann grün), Commit `SD-B: report the API's id fields`. **Stopp: Martin pusht und dispatcht
   `dry-run`.** Danach stehen die belegten Feldnamen in TASKS.md, und K2 ist geschlossen oder bleibt mit Befund
   offen. Weichen die Felder vom Plan ab, wird der Plan nachgezogen und Martin neu gefragt.
3. Fixture `tests/fixtures/pin-ships-2026.12.json` (id → name, 110) aus `ships.zip` von `ships-2026.12`
   (`gh release download` in einen Scratch-Ordner, nur Namen ins Repo).
4. **Tests zuerst, rot lokal**, Commit `SD-B: tests first (red)`, die rote Zusammenfassung wörtlich in TASKS.md:
   - `test_fetch.py`:
     - Ids aus der API-`id` (GUID) und `rsiId`.
     - Fallback auf die Seiten-`guid`, wenn die API-`id` eine Zahl ist.
     - Eine GUID nur aus Ziffern bleibt `str`, eine numerische `id` wird nie GUID.
     - Zählerzeilen im Log.
   - `test_rules.py`:
     - `name_key("GAMA Hyūn") == name_key("gama  hyun")`.
     - merged `hy_n`/`hyun`: weder `missing` noch `follows`.
     - Varianten (4 × carrack, gleicher `modelKey`, andere Namen) werden nicht zusammengelegt.
     - rename → Stopp; gleiche Id mit neuem Namen → Stopp.
     - **ein** verschwundenes Schiff → Stopp (ersetzt den Test „> 3“).
     - Alle Ids gewechselt → n Notices, kein Stopp; Id + Name anders → Stopp; Schiff ohne GUID → Stopp.
   - `test_manifest.py`: `ids` round-trip; `read` lehnt eine `guid`, die kein String ist, ab; ein Manifest ohne `ids`
     bleibt lesbar.
   - `test_diff.py` (Auflage): Das letzte Manifest hat `ids: null`, der Lauf liefert `ids` für alle Schiffe →
     `changed`, `new` und `gone` sind leer, `nothing_changed` ist `True`. Ebenso eine geänderte `guid` allein.
   - `test_import.py` (pwsh):
     - „Hyūn“ → `hyun.json`.
     - Der Report trägt `name`.
     - Slug gegen den Pin über `-IdsOnly`: genau eine Abweichung `hy_n → hyun`, `hyun → hyun` bleibt, sonst rot
       (→ Präzisierung 3).
     - Dedupe: gleiche Racks → eine Datei mit der Diakritika-Schreibweise + `duplicate`; andere Racks → `handcheck`.
   - `test_pipeline.py` (pwsh):
     - Ein verschwundenes Schiff geht jetzt in den PR-Pfad (Exit 2, `missingSince` im Stage-Manifest).
     - Ende-zu-Ende Hyūn: aus `hy_n` + `hyun` (`missingSince`) wird nur `hyun.json`, Notice `merged`.
5. Import, Commit `SD-B: slug folds diacritics, catalog duplicates`:
   - `Get-ShipId` per `String.Normalize(FormD)` ohne `NonSpacingMark`, Quellen als Kommentar (A3), weiter ASCII-only.
   - Kollision: beide Datensätze konvertieren, `modelKey` + Name-Key + Racks vergleichen. Gleich → Dedupe
     (Diakritika-Schreibweise bleibt), sonst `handcheck` statt `throw`.
   - Report-Feld `name`, Zähler `duplicate`, `-IdsOnly`.
   - `rules.import_findings`: `duplicate` = Notice.
6. Pipeline, Commit `SD-B: ids, merge, rename and gone rules (SD15)`:
   - `fetch.join` → `ids` je Katalog-Schiff aus den belegten Feldern; was fehlt, bleibt `null`.
   - `rules.py`: `name_key`, `merged_renamed(...)`, `ids_findings(...)`, `missing` ohne Schwelle.
   - `stages.diff_stage`: `ids` unverglichen (Bedingung C); nur eine Namensänderung bei gleichem Slug gegen `ids.name`
     zählt in `nothing_changed`. Beim ersten Lauf gibt es kein `ids.name`, also keine Meldung.
   - `stages.verify_stage`: Reihenfolge oben, `extra[...]['ids']`. Die Summary nennt entfernte Dateien (`merged`)
     namentlich, damit „`hy_n.json` entfernt“ im Log belegt ist.
   - `manifest.build`/`read`: `ids`.
7. Doku, Commit `SD-B: docs (SD15, manifest ids, rules)`:
   - `docs/decisions.md` **SD15** (Kontext, Entscheidung, Gegenargument, Konsequenz; ersetzt die SD6-Schwelle).
     Konsequenz H1 (Flackern = PR), offene Folgeentscheidung H2 (Alias oder entfernen beim ersten Rename),
     bekannte Kante H3 (Satzzeichen im Namen).
   - `docs/manifest-format.md` `ships.<id>.ids`.
   - CLAUDE.md: Regeltabelle (merged, rename, gone ab 1, Id-Wechsel, Dedupe), Manifest-Zeile, Slug in
     Domänenfakten.
   - Kopf von `import-motherlode.ps1`.
8. Schedule, Commit `SD-B: schedule back on`:
   - Cron in `ship-data.yml` wieder aktiv, Marker weg.
   - `tests/test_workflow.py` zurück auf `test_schedule_permissions_and_timeouts` mit
     `"    - cron: '23 4 1 * *'"`.
9. Lokal grün (dieselbe venv), dann **Stopp: Martin pusht, Martin dispatcht `dry-run` auf `feat/sd-b-guid-ids`.**
   - Auswertung mit `gh run view --log` und `gh run download -n reports-chain` (außerhalb des Repos).
   - Zahlen in TASKS.md, Akzeptanz einzeln abhaken, Abnahme, `git merge --no-ff`, Martin pusht.

## Dateien

`tools/import-motherlode.ps1`, `tools/shipdata/{fetch,rules,stages,manifest}.py`,
`tests/{conftest,test_fetch,test_rules,test_manifest,test_diff,test_import,test_pipeline,test_workflow}.py`,
`tests/fixtures/pin-ships-2026.12.json` (neu), `.github/workflows/ship-data.yml`, `docs/decisions.md`,
`docs/manifest-format.md`, `docs/plans/SD-B-guid-ids.md` (neu), `CLAUDE.md`, `TASKS.md`.
Wiederverwendet werden `diff.racks_hash`, `rules.missing`/`back`, `stages.follow_base`, `importer.run_import`,
`conftest.ship/grid/catalog`.

## Verifikation

- Lokal: `py -3.15 -m venv <scratch>\venv`, `pip install pytest==9.2.0`, dazu **pwsh 7** (winget, installiert
  Martin).
  - Ohne pwsh 7: Shim-Ordner mit `pwsh.cmd` (→ `powershell.exe`) im `PATH` und `PWSH=powershell.exe`, mit dem
    Vermerk in TASKS.md, dass für die pwsh-Tests nur der Dispatch als Beleg zählt.
  - Laufen: `test_rules`, `test_fetch`, `test_manifest`, `test_diff`, `test_import`, `test_workflow`.
  - `test_pipeline` braucht numpy/opencv: Ist es auf 3.15 nicht installierbar, läuft es nur auf dem Runner.
  - Erst rot, dann grün, beide Zusammenfassungen wörtlich.
- Dispatch 1 (Schritt 2): `work/api-fields.json` im Artefakt, Feldnamen und Typen belegt.
- **Gate = Akzeptanz von SD-B:** Dispatch-Dry-Run am Ende, `pytest` komplett mit den Pins, alle Tests grün auf dem
  Runner, Zusammenfassung wörtlich. Erwartung gegen die Live-Antwort:
  - Genau eine Hyūn-Datei `hyun.json`; `hy_n.json` entfernt und im Report als `merged` genannt.
  - diff: 600i EE und `hyun` zurück, `hy_n` neu verschwunden, sonst kein Schiff `changed` durch `ids`.
  - verify: ≈ 101 Notices „id recorded“, **ein** Stopp `judge orig-600i-executive-edition` (bekannt, SD5 Fall 4),
    kein `gone`- oder `rename`-Stopp.
- `git status` vor jedem Commit: keine Binärdateien, kein Katalog (A17). Vor jedem Push `gh run list -L 3`.
- Am Ende: Cron aktiv, `test_workflow.py` prüft den aktiven Cron.
