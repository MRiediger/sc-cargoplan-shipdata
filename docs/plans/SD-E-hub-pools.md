# SD-E – Hub-Pools per Override (Repo `sc-cargoplan-shipdata`)

Branch `feat/sd-e-hub-pools` ab `main` (`3137c48`, SD-D-Merge). **Freigabe 12.12.2026**: Override pro Template in
`tools/hauling-overrides.json`, additiv, Herkunft je Zeile, angewandt vor `resolve`, Hauling-Stopp (K2) bei leerer
Seite oder fehlender Herkunft, Hinweis bei fehlendem Template oder schon vorhandenem Namen, Entscheidung SD17, kein
App-Commit. Danach Calliope-Entscheidung (Option 1) mit geschärfter Regel 2. Martin pusht.

## Startprompt §5 (Wortlaut, Martin 12.12.2026)

„Befund (App, B23): Beide Templates haben einen gefüllten Pickup-Pool nur mit Oberflächenorten; das Terminal bietet
sie an Port Tressler an. Die App-Regel ‚leere Pool-Seite = Hub' (D121-Addendum B23) greift hier nicht, weil die Seite
nicht leer ist. Entscheidung SD-E: Daten-Override, kein Pipeline-Raten: die beiden Pools bekommen Port Tressler per
Override-Zeile mit Herkunft ‚Scan Martin 09.12.2026, S4DC05/Port Tressler, scans.log'. Keine allgemeine Regel
‚LEO-Hub in jeden Planetary-Pool' (A4: 62 Phantomverträge an Everus, D136-Gegenargument). Auslöser für eine Regel: ein
dritter Fall. hauling-templates.json bleibt Schema 1. Tests: Datentest, dass genau diese zwei Templates Port Tressler
im Pickup-Pool tragen und kein anderes Planetary-Template einen Hub bekommen hat (Golden gegen den Vorgänger: alle
anderen Pools bitgleich); App-Handtest mit Martins routes.json: die beiden Verträge verlassen die none-Gruppe.“

Als Herkunft gilt der Zeitstempel aus `scans.log` vom **10.12.2026** (die Scans sind vom 10.12., nicht 09.12.).

## Befund (CC, 12.12.2026; Quelle `997c6a2`, Templates gleich `ships-2026.12`)

| Template | uuid | Pools (nach Drops) | Beleg `scans.log` Martin, 10.12.2026 |
|---|---|---|---|
| Junior Direct Medium 56,000 Tin | `b54e97d4` | Pickup P24 (21 Orte, MIC-L1…L5, ohne Port Tressler) → `New Babbage` | Zeile 783, 10:53:49Z: „Collect Tin from Port Tressler.“ |
| Rookie Direct XS 50,250 Tungsten | `c538a943` | Pickup P24 → Dropoff P24 | Zeile 1090, 10:54:38Z: „Collect Tungsten from Port Tressler.“ |
| Junior Small 59,750 Agricultural Supplies | `7548fb6f` | Pickup P24 (ohne Calliope) → `[]` (Hub) | Zeile 1470, 10:55:29Z: Pickups Rayari Anvik/Kaltag, „Freight elevator at … on Calliope“ |

- P24 steht in 30 Templates; kein Template nennt Port Tressler oder Calliope. Override pro Template, nicht pro Pool.
- Port Tressler (Manmade) und Calliope (Moon, seit SD-D) stehen in `positions[]`.
- Belegt ist nur die Pickup-Seite; Tungstens Dropoff P24 bleibt.

**Die vier Höhlen-Templates (Calliope-Prüfung nach Martins Liste, Zeilen 400/608/835/1347):** `8b9cf4a8` (Junior Small
59,750 Quartz/Corundum, Pickup), `a5a8a3ce` (Member Small 123,500 Fuel/Ammo, Dropoff), `ba8cf0ca` (Experienced Small
123,500 Ice/Food, Dropoff; nicht `2bcea7b0`, dessen 6 Orte kein Calliope nennen), `e4ada47c` (Experienced Small 163,750
Waste/Scrap, Pickup). Die Calliope-Seite hat in der Quelle nur „The cave can only be accessed on foot.“ (Drop, V6),
also `[]`. In v0.10.1 ist `[]` eine Wildcard (`TemplateMatch.cs:174`): heute **zugeordnet**. Ein Override `Calliope`
machte 400 und 1347 (Collect-Zeilen ohne Mond) zu none und erzeugte Hub-Zeilen Port Tressler ⇄ Calliope ohne Scan.
**Entscheidung Martin (Option 1): bleiben leer**, Befund ins Backlog, Auslöser App-Punkt 4; auch dann ist das Füllen
eine eigene Entscheidung.

## Datei `tools/hauling-overrides.json`

```json
{
 "schemaVersion": 1,
 "about": "...",
 "overrides": [
  {"uuid": "b54e97d4-…", "debugName": "HaulCargo_AToB_RefinedOre_Tin_Stanton4_SupplyGrade",
   "pickupPool": ["Port Tressler"], "origin": "Scan Martin 10.12.2026, scans.log line 783 (2026-12-10T10:53:49Z): Collect Tin from Port Tressler"},
  {"uuid": "c538a943-…", "...": "Port Tressler, line 1090"},
  {"uuid": "7548fb6f-…", "...": "Calliope, line 1470"}
 ]
}
```

## Regeln (`templates.override`, in `stage.py` nach `normalize`, vor `resolve`)

1. Nur hinzufügen, nie entfernen; nur `pickupPool`/`dropoffPool`. Sortierung und Namensprüfung über `resolve` (ein
   unbekannter Name ist eine Lücke wie jede andere).
2. **Override auf eine Seite, die leer ist oder nur durch Drops leer wurde, ist ein Hauling-Stopp** (`Stop('verify')`,
   K2): `[]` heißt in der App Hub bzw. jeder Ort (D121). Gleiches Muster wie `emptied_by_drops`.
3. Zeile ohne `origin` oder ohne Seite → Hauling-Stopp.
4. Template fehlt in der Quelle → Hint „template gone – remove the line“; Name schon im Pool → Hint „upstream has … now –
   remove the line“, Pool unverändert; `debugName` abweichend → Hint. Kein Stopp.
5. Summary `hauling-templates` „…; 3 pool overrides applied“; `hauling.json` `overrides` und `counts.overrides`;
   Changelog-Zeile „**Pool overrides:** …“ plus Hints.
6. `hauling-templates.json` Schema 1, keine neuen Felder; `diff` zeigt die drei als `otherwiseChanged` → `changed`
   (SD14).

## Präzisierungen in der Planphase, ratifiziert durch Freigabe

- **P1 Herkunft** = `scans.log` vom 10.12.2026 mit Zeile und Zeitstempel.
- **P2 nur Pickup** bei Tungsten.
- **P3 Doku:** SD17 (Gegenargument: die Regression, die Option 2 ausgelöst hätte), CLAUDE.md (Domäne + Regeltabelle),
  TASKS.md; kein App-Commit.
- **P4 Calliope nur `7548fb6f`**, Regel 2 geschärft (leer oder nur Drops); die vier Höhlen-Templates ins Backlog.

## Umsetzung

1. Tests zuerst, rot sehen (synthetisch, A17; ein Höhlen-Template als Vorbild für Regel 2):
   - `tests/test_hauling_templates.py`: Override fügt hinzu; andere unverändert; leere Seite / nur Drops → Fehler;
     ohne `origin` / ohne Seite → Fehler; Template fehlt / Name schon drin / `debugName` anders → Hint.
   - `tests/test_hauling_stage.py`: guter Lauf (Summary, `hauling.json`, Changelog); Höhlen-Fall → Hauling-Stopp,
     Vorgänger getragen; Override-Name ohne Position → `gap`.
   - Datentest über `tools/hauling-overrides.json`: genau drei Zeilen, je `origin`, Seite `pickupPool`.
2. Code: `templates.py`, `stage.py`, `diff.py` (Changelog-Zeile).
3. Doku: SD17, CLAUDE.md, TASKS.md (SD-E, Backlog Höhlen-Templates, Handtest-Erwartung im Release-Schritt).
4. Lokale Messung (Scratch, `997c6a2` gespeichert, 0 Abrufe): mit vs. ohne Override → genau 3 Templates verschieden,
   nur im Pickup-Pool um den einen Namen; kein anderes Template mit Port Tressler/Calliope; `positions.json` bitgleich.
5. Stopp für Martins Push, Dispatch `dry-run` (Martin klickt), Bericht lesen.

## Handtest-Erwartung (Release-Schritt, Download mit v0.10.1)

- Tin 56,000 und Tungsten 50,250: none → zugeordnet.
- Agri 59,750: bleibt none bis App-Punkt 4.
- Die vier Höhlen-Templates bleiben zugeordnet.

## Akzeptanz

- [ ] Tests zuerst rot, dann grün; `pytest` komplett grün
- [ ] `tools/hauling-overrides.json` mit 3 Zeilen, Herkunft je Zeile
- [ ] Golden: genau diese 3 Templates geändert, nur Pickup um den Namen; alle übrigen Pools bitgleich; `positions.json`
  bitgleich (lokal)
- [ ] Dry-Run grün bis auf 600i EE, Link
- [ ] SD17, CLAUDE.md, TASKS.md (Backlog Höhlen-Templates)
- [ ] Handtest-Erwartung festgehalten; Prüfung im Release-Schritt
- [ ] Abnahme Martin, Merge `--no-ff` nach `main`
