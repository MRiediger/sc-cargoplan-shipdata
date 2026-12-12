# Entscheidungen

Architekturentscheidungen der Schiffsdaten-Pipeline mit ihren Abwägungen, nummeriert in der Reihenfolge, in der sie fielen
(SD1…). Eine Entscheidung ändert sich nur durch einen neuen Eintrag oder ein Addendum. Entscheidungen der App bleiben in
`sc-cargoplan/docs/decisions.md` (D1…); der Datenkanal steht dort als D111.

## SD1 – Zwei Repos: dieses baut und veröffentlicht, `sc-cargoplan` liest

- **Kontext:** v0.5.1 brauchte einen halben Tag Handarbeit für drei neue Schiffe: vier Skripte in zwei Repos (`sc-ship-outlines`, `sc-cargoplan`), Zustand nur in lokalen Dateien, jede Datenänderung ein App-Release.
- **Optionen:** alles im App-Repo (Workflow + Daten-Releases dort); eigenes Daten-Repo; Daten im App-ZIP lassen und nur den Import automatisieren.
- **Entscheidung:** **Eigenes öffentliches Repo `sc-cargoplan-shipdata`.** Es holt, baut, prüft und veröffentlicht die Daten als Release `ships-YYYY.MM[.N]`; die App liest nur das Release (T12.3) und zieht beim Build die Baseline (T12.5). Die Schnittstelle ist `manifest.json` (SD2).
- **Gegenargument:** Zwei Arbeitsordner, zwei TASKS.md, Aufgaben mit Präfix **App:** laufen drüben. Das Gate muss das App-Repo auf einem gepinnten Tag auschecken (Cross-Repo-Gate, SD3), und ein Schema-Bump braucht beide Repos zugleich.
- **Konsequenz:** Im App-Repo wären die monatlichen Daten-Releases Teil des 10er-Fensters von Velopacks `GithubSource` (App-D109, R10) und könnten das letzte App-Release verdrängen; hier stören sie nicht. CIG-Material (Holos) liegt nur in Release-Assets dieses Repos (NOTICE), der Code bleibt MIT. `sc-ship-outlines` wird mit T12.6 archiviert.

## SD2 – Manifest-Format: `manifest.json` ist der Vertrag zwischen Pipeline und App

- **Kontext:** S12.0 Frage 5 hat gemessen, welche Felder ein Lauf braucht: `appTag`, `source`, `missingSince` im Entwurf; es fehlten `model {className, sha256}`, `builtFrom.motherlode` mit `updatedAt` (Re-Export ohne Build-Wechsel), `builtFrom.tools`, `holo.formatVersion`, je Holo `bytes` und `sha256`. T12.1 hat den Entwurf geschrieben (Seed: 108 Schiffe, 101 Holos; `release --dry-run` 213 Dateien, 33 259 967 B).
- **Entscheidung:** **`docs/manifest-format.md` ist ratifiziert.** Zusätzlich zum T12.1-Entwurf: **`ships.<id>.orderKeys`** (D2, 18.11.) – die Grid-Reihenfolge je Schiff als `Größe@x,y,z` in Katalog-Reihenfolge, ein abgeleiteter Wert wie `racksSha256`. Damit prüft `diff` die Reihenfolge gegen das Manifest, `--previous-catalog` entfällt. **`assets {"ships": "ships.zip"}`** (D3, SD4); die Pfade in `files` sind die Pfade im ZIP. **`holo.baseUrl` ist gestrichen:** jedes Release trägt alle Holos, die URL ist `releases/download/<dataVersion>/<file>`; so liest T12.4 sie.
- **Gegenargument:** Ein Manifest, das zugleich Index, Zustand (Zähler, `missingSince`) und Judge-Archiv ist, wird groß und ist schwer von Hand zu lesen; ein Formatfehler trifft alle Leser. OrderKeys im Manifest machen das Manifest zum Gedächtnis der Pipeline – fehlt ein Release, fehlt der Vergleich.
- **Konsequenz:** Kein Zustand in Extradateien (CLAUDE.md, NIEMALS). Der Vorgängerkatalog bleibt draußen (A17, SD7). Schreiber und Leser von `orderKeys` und `assets` baut T12.1b. Ein neues Pflichtfeld ist eine Formatänderung und braucht ein Addendum hier.
- **Addendum T12.1b (F1, 18.11.): `holo.ships.<slug>.fails` ist Pflichtfeld.** SD5 Fall 5 („eine Metrik zusätzlich verfehlt“) braucht die verfehlten Metriken des Vorgängers; `passed` und `metrics` reichen nicht, weil `error` die Schiffslänge braucht, die das Manifest nicht trägt. `verify` schreibt `fails` aus dem Build, `release --seed` leitet es mit `holo_mesh.judge` aus den holo-v3-Metriken ab (`error` zählt dort als nicht verfehlt): **97 / 97** gleich den `PP.json` des byte-gleichen T12.1-Laufs, bei allen 101 passt `passed` zur Ableitung. Gegenargument: ein Feld mehr im Vertrag, im Seed abgeleitet statt gemessen; die Alternative (Fall 5 nur über sieben nachrechenbare Metriken) wäre eine zweite Judge-Logik mit einer blinden Metrik. Zugleich Pflicht: `assets` (flacher Name), `orderKeys` je Schiff (Liste oder `null` = „order not compared“). `manifest.read` lehnt ein Manifest ohne diese Felder ab.
- **Addendum H1 (21.11.): Abschnitt `hauling`, optional.** `{schemaVersion, templates {file, bytes, sha256}, positions {…}} | null`, beschrieben in `docs/manifest-format.md` wortgleich zum App-Vertrag. Die zwei Dateien sind flache Assets, **nicht** in `files` und nicht in `ships.zip` (die Reader von v0.6.0/v0.7.0 lehnten das Release sonst ab). `manifest.read` akzeptiert Manifeste ohne den Abschnitt (alle Releases vor H1) und lehnt einen mit fremden Dateinamen ab; `expected_assets` und `manifest.check` prüfen Länge und SHA-256 wie bei Holos. Kein neues Pflichtfeld.

## SD3 – Gate: beide Stände im selben Job, hash-exakt, keine Schwelle

- **Kontext:** Das Gate soll zeigen, dass nur die geänderten Schiffe anders aussehen. Ein Vergleich gegen eine gespeicherte Baseline hängt an Runner-Image, Treiber und Schriften; eine Bildschwelle braucht eine Lücke zwischen „gleich“ und „anders“.
- **Optionen:** gespeicherte Baseline mit Schwelle (Pixelanteil oder SSIM); Toleranzmodus für gewollte Änderungen; beide Stände im selben Job rendern.
- **Entscheidung:** **Beide Stände im selben `windows-latest`-Job** mit derselben App (`appTag`, SD8): erst alter Datenstand, dann neuer, Vergleich **hash-exakt** (`ShipPictureTests`). Keine Schwelle, kein Toleranzmodus, kein Schalter `render-change`. Gewollte Datenänderungen an vielen Schiffen gehen in den PR-Pfad.
- **Messung (S12.0, Lauf 3):** selbe VM alt↔neu **1 414 / 1 414** Bilder ohne 100i gleich, gesamt 1 427 / 1 427, Placement 108 / 108; VM↔VM und lokal↔Runner ebenfalls 1 427 / 1 427. „Anders“ (holo-v2↔v3, 96 Paare): Pixelanteil min **8,3 · 10⁻⁵**; **Lücke 0 gegen 8,3 · 10⁻⁵**. SSIM trennt erst in der 6. Nachkommastelle (max 0,999998) und fällt weg. Gate-Job ≈ 10 min (B0 271 s, B 139 s).
- **Gegenargument:** Zwei Bildläufe pro Lauf kosten ≈ 7 min Windows-Zeit, und der Job hängt am Cross-Repo-Checkout (SD1). Hash-exakt heißt: auch ein harmloser Re-Export ändert Bilder; das Gate sagt dann nur „anders“, das „wie schlimm“ bleibt dem Judge (SD5).
- **Konsequenz:** Keine gespeicherte Baseline, kein Runner-Pin fürs Gate. Ein neuer App-Tag ist ein gewöhnlicher Commit in `tools/pins.json`; Renderer-Regressionen prüft das App-Repo selbst (App-D90).
- **Addendum T12.6b (19.11.2026):** (1) **Holos sind über Maschinen nicht byte-gleich:** 4 von 98 weichen zwischen WSL und Runner um ±6–50 B ab (gleiche Modelle und Pins, vermutlich CPU-Rundung; T12.2 Befund 10). Das Gate erwartet sie über den Holo-SHA im Manifest und bleibt hash-exakt, weil beide Stände im selben Job entstehen; die Folge ist nur Churn (Backlog). (2) **Ein App-Tag über v0.5.1 ist kein gewöhnlicher Commit mehr:** `gate.py` tauscht die Daten in `ships/` und `outlines/` des App-Checkouts, und seit App-v0.6.0 (App-T12.5, D113) gibt es `ships/` im App-Repo nicht mehr. Jeder neuere `appTag` braucht vorher den Gate-Umbau auf `CARGOPLAN_SHIP_DATA` (Backlog); die Konsequenz oben gilt nur bis dahin.

## SD4 – Release-Reihe `ships-YYYY.MM[.N]`, Pre-Release aus, letzte zwei bleiben, flaches Asset-Layout

- **Kontext:** Die App braucht genau eine URL ohne API (`…/releases/latest/download/manifest.json`). GitHub-Assets können keine Ordner sein; der T12.1-Release-Ordner hat `ships/` und `holo/`.
- **Entscheidung:** Tag `ships-YYYY.MM`, ein zweites Release im selben Monat `ships-YYYY.MM.1`. **Pre-Release-Flag aus**, damit `releases/latest` immer das letzte Data-Release ist; die **letzten zwei** bleiben, ältere löscht der Lauf. **Asset-Layout (D3, 18.11.):** `manifest.json` und `NOTICE.md` flach; **`ships.zip`** mit `ships/**` und `outlines.json` (die App lädt genau dieses Archiv); Holos flach als **`<slug>.holo`** (lazy pro Schiff, wie holo-v3). Heute 101 Holos + ZIP + Manifest + NOTICE = **104 Assets** (holo-v3: 103).
- **Grenzen (GitHub-Doku „About releases“, geprüft 18.11.):** „Up to 1000 release assets may be associated with a single release“, „Each file … must be under 2 GiB“, keine Grenze für die Gesamtgröße. Größtes Holo ≈ 0,1 MB, Release ≈ 33 MB.
- **Gegenargument:** Jedes Release lädt alle Holos neu hoch, auch unveränderte (≈ 30 MB im Monat), statt nur die geänderten. Zwei Releases sind ein kurzes Gedächtnis: eine App, die zwei Monate offline war, findet ihr Holo-Release nicht mehr und fällt auf die Baseline zurück (T12.4).
- **Konsequenz:** Jedes Release ist in sich vollständig, deshalb braucht das Manifest kein `holo.baseUrl` (SD2). `diff --previous` lädt nur Manifest + `ships.zip` (`gh release download` als `run.py`-Schritt, T12.2). Schreiber und Leser des Layouts baut T12.1b.
- **Addendum Release `ships-2026.12.1` (12.12.2026): drei Releases bleiben, nicht zwei.**
  - **Kontext:** Der App-Pin (`build/ship-data.json` in `sc-cargoplan`) ist `ships-2026.11.2`. Die App v0.10.1 lädt
    Holos aus dem aktiven Stand, also ohne Datenupdate aus dem gepinnten Release (App-D114). Mit zwei Releases hätte der
    Publish von `ships-2026.12.1` dieses Release samt Tag gelöscht. Folgen: für jeden Spieler ohne Datenupdate stille
    404-Umrisse, App-CI rot, weil sie den Pin bei jedem Lauf holt.
  - **Entscheidung:** `KEEP = 3` (`workflow.py`). Das gepinnte Release bleibt bis zum Pin-Bump im App-Repo. Gelöscht
    wird es erst von einem Publish danach, frühestens vom Monatslauf am 01.01.2027.
  - **Gegenargument:** Das hilft nur, solange der Pin höchstens ein Release zurückliegt. Ein Publish vor dem Pin-Bump
    (frühestens 01.01.2027, 04:23 UTC) löscht `ships-2026.11.2` trotzdem. Dazu kommen ≈ 33 MB mehr Speicher, und der
    Holo-Kill-Switch muss drei Releases räumen statt zwei.
  - **Konsequenz:** Der Pin-Bump im App-Repo hat eine Frist: vor dem nächsten Publish. Die strukturelle Regel „Publish
    löscht nie das Release, das die App pinnt“ steht im Backlog. Tests: `test_hygiene_keeps_the_last_three_published_releases`,
    `test_hygiene_deletes_nothing_with_three_releases` und der Publish-Test, alle drei vorher rot.
  - Präzisierung in der Planphase, ratifiziert durch Freigabe.

## SD5 – Judge: Verschlechterung heißt Metrik, nicht Flag (ersetzt P9)

- **Vorgeschichte:** T12.1 P9 (Martin, 17.11.): PR bei `passed=false`, wenn das Schiff vorher `passed=true` hatte, neu ist oder ein **neues Modell** bekam. Motherlode exportiert aber ohne Build-Wechsel alle Modelle neu (17.11.: **96 von 99**), und **22** veröffentlichte Holos sind dauerhaft `passed=false` – mit P9 ginge jeder Re-Export-Monat in den PR.
- **Messung:** Alle 22 verfehlen nur **Hausdorff** (0,0058 … 0,0931 bei Schwelle 0,005; IoU, F-Score, Löcher erfüllt). Der Judge rendert die Silhouette mit 512 px auf der langen Seite; ein Pixel ist ≈ 0,002 der Schiffslänge.
- **Entscheidung (D1, 18.11.):** PR, wenn (1) `passed` von true auf false kippt; (2) das Holo über 110 % seines Budgets liegt; (3) die verfehlte Metrik (Hausdorff) um mehr als **`HAUSDORFF_TOLERANCE = 0.0025`** gegenüber dem Vorgänger schlechter wird; (4) das Holo keinen vergleichbaren Vorgänger hat (neues Schiff, Quellwechsel wie F7C Fleetyards → Motherlode); (5) bei einem Schiff mit `passed=false` eine **zusätzliche** Metrik verfehlt wird (F3, 18.11.). Sonst Hinweis, auch bei `passed=false`.
- **Toleranz:** **vorläufig** (bestätigt im Addendum unten). 0,0025 ist gut ein Judge-Pixel bei 512 px: das Pixelrauschen eines Re-Exports feuert nicht, zwei Pixel schon. Gemessen wird in T12.1b (die 22 mit den Modellen vom 17.11.); Bestätigung oder Korrektur als Addendum. Ändert sich die Render-Auflösung des Judge, ist die Zahl neu zu bewerten.
- **Gegenargument:** Eine feste Toleranz lässt eine schleichende Verschlechterung durch, Monat für Monat knapp darunter. Fall (4) schickt jedes neue Schiff einmal in den PR, auch wenn sein Holo besteht.
- **Konsequenz:** Der erste echte Lauf geht weiter in den PR (F7C, Fall 4) – gewollt. Die Konstante steht in `rules.py`; die Regel bekommt in T12.1b einen Test je Fall, jeder einmal provoziert rot. CLAUDE.md verweist auf SD5.
- **Addendum T12.1b (18.11.): `HAUSDORFF_TOLERANCE = 0.0025` bestätigt.** Gemessen: die 22 `passed=false`-Holos aus den neu exportierten Modellen vom 17.11. gebaut (22 Modell-GET, 22,7 MB) und gegen holo-v3 beurteilt. Δ Hausdorff **20 × exakt 0, 2 × besser** (Corsair −0,0592; Starfarer −0,0103, besteht jetzt), max 0 → **0 Stopps**, 21 Hinweise. Der Judge misst in 512-px-Rastern, Hausdorff springt in Pixelschritten (≈ 0,002); das Rauschen eines Re-Exports war **0 Pixel**. 0,0025 lässt eine Verschlechterung um ein Pixel als Hinweis durch und stoppt ab zwei. Präzisiert: Hausdorff = Maximum der drei Ansichten (wie `holo_mesh.judge`); vergleichbar = gleiche `className`. Gegenargument bleibt: Gemessen sind nur Re-Exporte ohne Geometrieänderung und nur die 22; ein echter Modellumbau bei einem der 79 bestehenden zeigt sich erst über Fall 1. Die Befunde stehen als Felder in `verify.json` (E1).

## SD6 – Verschwunden, Variante, wieder da; Stopp-Schwelle > 3

- **Kontext:** Motherlode ist Fremdquelle ohne Vertrag (A11). Am 17.11. fehlten 8 von 105 Schiffen: **6 Varianten** neu (Carrack w/C8X, Carrack Expedition w/C8X, MOLE Carbon, MOLE Talus, Mustang Alpha Vindicator, Valkyrie Liberator), jede mit Basis-`className` im Katalog; Cyclone und 600i Executive fehlten schon am 16.11. Der F7C Hornet Mk II war zurück.
- **Entscheidung:** **Verschwunden** heißt nie löschen: das Schiff behält seinen letzten Stand und Holo, `missingSince` = Datum des ersten Laufs ohne es; nach 3 Läufen eine Backlog-Zeile. **Variante:** steht die Basis-`className` noch im Katalog und waren die Racks im letzten Manifest hash-gleich zur Basis (`racksSha256`), folgt sie der Basis (`follows`); sonst `missingSince`. **Stopp:** mehr als **3** neu Verschwundene ohne Basis → PR-Pfad. **Wieder da (E1, 18.11.):** steht ein Schiff wieder im Katalog, werden `missingSince` und `follows` `null`, und es läuft wie jedes andere Schiff durch `diff`, Build und Judge (bei Quellwechsel Fall 4 in SD5).
- **Gegenargument:** Die Schwelle 3 ist gesetzt, nicht gemessen: am 17.11. 0 ohne Basis, ein Massenabgang (Seite kaputt, halber Katalog) stoppt. Ein Schiff, das monatelang fehlt, zeigt der Hauler weiter mit altem Stand, ohne Hinweis in der App.
- **Konsequenz:** Der Lauf zerstört nie einen gültigen Stand (A11). „Wieder da“ fehlt in den 14 Regeln von T12.1 und kommt in T12.1b mit Test; F7C ist der Live-Fall.
- **Addendum SD15 (11.12.2026):** Die Stopp-Schwelle „mehr als 3“ entfällt; jedes neu verschwundene Schiff ohne Basis stoppt. „Verschwunden“, „Variante“ und „wieder da“ gelten weiter; vor ihnen stehen die Regeln „merged“ und „rename“ aus SD15.

## SD7 – `actions/cache` und Fork-PRs: der Katalog liegt nie im Cache

- **Kontext:** S12.0 E1: Workflows aus Fork-PRs können den Cache des Default-Branch lesen. Der Katalog ist eine API-Antwort mit Key (Rohdaten 180 KB), keine öffentliche Datei; im Repo ist er tabu (A17).
- **Optionen:** Katalog nicht cachen; Workflows aus Fork-PRs abschalten; Katalog verschlüsselt cachen.
- **Entscheidung:** **Der Katalog kommt nie in den Cache, kein Artifact, kein Release.** Jeder Lauf ruft die API genau einmal (CLAUDE.md). Gecacht werden nur Modelle nach SHA (51 MB; bis zum nächsten Release liegen beide Sätze darin, ≈ 2 × 51 MB, T12.1 Auflage B) – sie liegen ohnehin in einem öffentlichen Bucket.
- **Gegenargument:** Ohne Katalog im Cache kann ein abgebrochener Lauf nicht ohne zweiten API-Ruf neu starten, und ein Katalog lässt sich nachträglich nicht untersuchen. Das zeigte die Katalog-Rettung in T12.1 (Workflow + Verschlüsselung für einen Katalog) – sie war Zeremonie: ein lokaler API-Ruf ist billiger.
- **Konsequenz:** Fork-PR-Workflows bleiben an (Standard „Approve workflows to run“). Wer einen Katalog zur Analyse braucht, ruft die API einmal lokal; die Regel heißt „einmal pro Lauf“, nicht „nie“.

## SD8 – Runner-Pin `ubuntu-24.04`, eine maschinenlesbare Quelle je Pin

- **Kontext:** S12.0 Lauf 1 war rot: `ubuntu-latest` ist 26.04, dort gibt es Python 3.14.5 nicht (erst ab 3.14.6). Die Byte-Gleichheit zu holo-v3 hängt an den Pins (S12.0, T12.1: 101 / 101 Holos, 109 / 109 Schiffsdateien).
- **Optionen:** Runner `ubuntu-24.04` mit Python 3.14.5; Python ≥ 3.14.6 auf `ubuntu-latest` (dann neu gegen holo-v3 messen); Pins in `TOOLS.md` und ein Parser dafür.
- **Entscheidung:** **`ubuntu-24.04`, Pins unverändert.** **Eine Quelle je Pin, maschinenlesbar; `TOOLS.md` ist Abschrift mit Test** (Korrektur K1, 18.11.): `.python-version` und `.nvmrc` (gelesen von `setup-python`/`setup-node` per `python-version-file`/`node-version-file`), `tools/pins.json` (`appTag`, `runner`, `pwsh`), `tools/requirements*.txt`, `tools/package-lock.json`. `run.py` liest `APP_TAG` aus `pins.json`, `tools/local-wsl.sh` liest Python, Node und pwsh aus denselben Dateien.
- **Gegenargument:** `ubuntu-24.04` läuft aus (GitHub entfernt alte Images nach ihrem Support-Ende); dann wird der Python-Bump fällig, mit neuer Byte-Messung. Der Runner steht zweimal (YAML kann `pins.json` nicht ohne Logik lesen).
- **Konsequenz:** `tests/test_versions.py` prüft Tabelle gegen Quellen und den gemessenen Stand gegen die Pins (provoziert rot mit verstelltem `.nvmrc`, `appTag` und hart kodiertem Python in `local-wsl.sh`); T12.2 ergänzt den Vergleich Runner im YAML ↔ `pins.json`.
- **Addendum T12.2 (E3, 18.11.): Actions-Pins und Dependabot.** `ship-data.yml` nutzt nur Actions von GitHub (`actions/*`) mit Major-Tag (`@v7` usw.), wie im Spike-Workflow erprobt; die Tabelle steht in `TOOLS.md`, `tests/test_workflow.py` prüft YAML gegen Tabelle. **Optionen:** Dependabot-Version-Updates für `github-actions`, `pip` und `npm` an; ganz aus; nur Sicherheitswarnungen (Dependabot alerts). **Entscheidung (Vorschlag zur Bestätigung):** **keine automatischen Version-Updates**, Sicherheitswarnungen an. Ein Update ändert einen Pin, und ein Pin braucht eine Messung (Byte-Gleichheit zu holo-v3, S12.0/T12.1); ein Dependabot-PR je Monat und Paket wäre ein Handschritt (A15) und würde den Datenlauf-PR verwässern. Eine Warnung wird ein eigener Pin-Bump-Task mit Messung. **Gegenargument:** Major-Tags von `actions/*` wandern innerhalb der Major-Version ohne unser Zutun (kein SHA-Pin), und veraltete Actions fallen erst auf, wenn GitHub sie abkündigt (Warnung im Lauf-Log). SHA-Pins wären strenger, aber jeder Patch der Action wäre dann ein Commit hier. **Konsequenz:** keine `dependabot.yml`; die Einstellung „Dependabot alerts“ bleibt im Repo an (Martin, Settings → Code security).

## SD10 – Entwurfs-Release als Ablage zwischen den Jobs und bis zum Merge

- **Kontext:** Der Lauf verteilt sich auf Ubuntu (Kette) und Windows (Gate); im PR-Pfad muss der gebaute Stand Tage bis zu Martins Merge überleben. T12.2 sah dafür Artefakte vor (`work/`, Kontaktabzug). Artefakte eines öffentlichen Repos sind für jeden angemeldeten Nutzer ladbar; mit Holos, `ships.zip` und Schiffsbildern wäre CIG-Material außerhalb eines Releases (A17).
- **Optionen:** Artefakte mit langer Aufbewahrung (Ausnahme von A17); nach dem Merge alles neu bauen (dritter API-Ruf, ≈ 70 min, ein Katalog, der sich inzwischen geändert haben kann); **Release als Entwurf**.
- **Entscheidung (Martin, 18.11., Rückfrage in der T12.2-Planung):** **Entwurfs-Release.** `chain` legt `ships-YYYY.MM[.N]` als Entwurf an (Assets, `manifest.json` zuletzt, danach gegen das Manifest geprüft); `gate` lädt ihn und hängt `contact-sheet-<n>.png` an (auch bei rotem Gate); `publish` prüft ihn erneut, löscht den Kontaktabzug und veröffentlicht **denselben** Entwurf; im PR-Pfad bleibt er bis zum Merge, `state/pending.json` hält seinen Manifest-SHA. Artefakte tragen nur Berichte (JSON, CSV mit Hashes, Zusammenfassungen); `tests/test_workflow.py` prüft die Pfade.
- **Gegenargument:** `chain` und `gate` brauchen `contents: write` – ein Job, der 60 min Fremddaten verarbeitet, hält ein Schreib-Token (gemildert: `persist-credentials: false`, `GH_TOKEN` nur in den Steps, die `gh` rufen). Entwürfe sind Zustand, den man in der Release-Liste nur mit Schreibrecht sieht; ein liegengebliebener Entwurf verschwindet erst mit dem nächsten Lauf.
- **Konsequenz:** Ein Release ist in jedem Moment vollständig oder nicht sichtbar: `releases/latest` zeigt nie einen halben Stand (Prüfung vor `--draft=false`, Test „Entwurf mit weniger Assets als das Manifest“). Der Release-Name wird in `previous` vor `build` bestimmt, weil das Manifest ihn als `dataVersion` trägt (P11).

## SD11 – Ergebnis eines Laufs: nichts, Release, PR – oder rot

- **Kontext:** Ziel des Repos: „läuft ohne Martin; ein Lauf endet mit nichts, einem Release oder einem PR – nie mit einer Aufgabe für einen Menschen“. Was gilt bei einem Fehler oder einem roten Gate?
- **Entscheidung:** `heartbeat` liest die Ergebnisse aller Jobs und schreibt genau ein Ergebnis nach `state/last-run.json`: `nothing` (Diff ohne Änderung), `release`, `pr`, **`gate-red`** (Bilder unerwartet anders) oder **`error`** (eine Stufe brach ab; die Zeile nennt sie). Ein rotes Gate geht **nicht** in den PR-Pfad: Ein Merge würde ein Release ohne grünes Gate veröffentlichen (NIEMALS). Der Kontaktabzug der unerwartet abweichenden Schiffe steht trotzdem am Entwurf (Martin, 18.11.), sonst wäre „gate red“ nicht zu sehen. Jede Variante endet mit einer Zeile für Martin, z. B. „PR #12: 2 findings“.
- **Gegenargument:** `gate-red` und `error` sind Enden mit Arbeit für einen Menschen. Sie heißen aber, dass die Pipeline selbst falsch ist (ein Schiff anders, dessen Daten gleich sind; ein Absturz) – kein Urteil über Daten, das ein Merge treffen könnte.
- **Konsequenz:** GitHub meldet den roten Lauf per Mail; der Entwurf bleibt zur Ansicht und wird vom nächsten Lauf ersetzt. Ein Gate-Job, der vor dem Bildvergleich scheitert (Build, Checkout), heißt `error`, nicht `gate-red`.

## SD12 – PR aus dem Workflow: Repo-Einstellung statt PAT

- **Kontext:** Dispatch 1 (Lauf 44296781671, 18.11.) brach in `gh pr create` ab. Die Repo-Einstellung **„Allow GitHub Actions to create and approve pull requests“** (Settings → Actions → General → Workflow permissions) war aus (`can_approve_pull_request_reviews: false`). Der Branch-Push mit `contents: write` ging durch, der PR nicht. In Block 10 nicht geprüft (nur Immutability) – Befund gegen die Probe.
- **Optionen:** Einstellung an (der `GITHUB_TOKEN` öffnet den PR); PAT als Secret; GitHub App mit eigenem Schlüssel.
- **Entscheidung:** Einstellung an – Vorschlag, Martins Klick in den Repo-Settings ratifiziert ihn. Passt zu „Kein PAT, solange zwei Klicks reichen“.
- **Gegenargument:** Die Einstellung erlaubt jedem Workflow im Repo auch, PRs zu **approven**. Heute ohne Wirkung: Es gibt keine Branch-Protection mit Pflicht-Review, und der einzige Workflow ist `ship-data.yml`. Fork-PRs bekommen ohnehin nur einen Lese-Token. Kommt mit T12.6 Branch-Protection mit Reviews, ist das neu zu prüfen.
- **Konsequenz:** README nennt die Einstellung als Voraussetzung. `gh`- und `git`-Fehler tragen jetzt die Meldung des Werkzeugs (stderr), damit `found` und `state/last-run.json` den Grund nennen statt „exit status 1“.

## SD9 – Lebenszeichen-Commit `state/last-run.json`

- **Kontext:** GitHub-Doku („Events that trigger workflows“, `schedule`, geprüft 18.11.): „In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days.“ Ein Monatslauf ohne Änderung erzeugt kein Release und keinen Commit.
- **Optionen:** Lebenszeichen-Commit je Lauf; Keepalive-Action eines Dritten; nur Releases als Aktivität.
- **Entscheidung:** **Jeder Lauf schreibt `state/last-run.json`** (Datum, Lauf-ID, Ergebnis, geprüft / gefunden / zu tun) und committet sie, auch wenn sich nichts geändert hat; die Datei ist zugleich die Zusammenfassung des letzten Laufs im Repo.
- **Gegenargument:** Zwölf Commits im Jahr ohne Codeänderung machen die Historie lauter, und der Lauf braucht `contents: write` auf `main` – derselbe Token könnte mehr schreiben.
- **Konsequenz:** Kein Zustand, der nur lokal existiert: Zähler und Herkunft stehen im Manifest (SD2), das Lebenszeichen in `state/`. Den Schreiber baut T12.2; bis dahin gibt es `state/` nicht.

## SD13 – Holo-Formatwechsel: `holo.formatVersion` und ein SD-Eintrag, kein `schemaVersion`-Bump

- **Kontext:** App-T12.4 R1 (18.11.): Ein Manifest mit `holo.formatVersion ≠ 2` ist für die App **nicht** ungültig, sondern heißt „kein Holo für diese App“ (`HoloOffer.UnknownFormat`): Schiffe und Racks kommen, statt des Holos zeigt sie den Umriss. `schemaVersion` beschreibt dagegen die Schiffs-JSON; eine unbekannte Version lehnt die App ab („Ship data … needs an app update“, `ShipDataGate`).
- **Optionen:** neues Holo-Format als `schemaVersion`-Bump; als `formatVersion`-Bump; einen Übergang lang beide Formate im Release.
- **Entscheidung:** **Ein neues Holo-Format zählt `holo.formatVersion` hoch und bekommt einen eigenen SD-Eintrag** (Format, App-Release, das es liest, Messung). `schemaVersion` bleibt der Schiffs-JSON vorbehalten; ihr Bump geht weiter nur zusammen mit einem App-Release (CLAUDE.md).
- **Gegenargument:** Eine ältere App holt einen Datenstand, dessen Holos sie nie zeigt, und fällt still auf den Umriss zurück, bis der Nutzer die App aktualisiert. Ein Übergangsmonat mit beiden Formaten vermiede das, verdoppelt aber die Holo-Assets und braucht Code für zwei Ketten.
- **Konsequenz:** Ein Formatwechsel blockiert nie die Schiffsdaten älterer Apps. Der SD-Eintrag nennt, ab welcher App-Version das neue Format gelesen wird; die Release-Notes der App sagen es den Nutzern. Backlog-Zeile „Holo-Formatwechsel“ verweist hierher.

## SD14 – Hauling-Templates und Stationspositionen im Monatslauf (H1)

- **Kontext:** Der Routenplaner der App (App-D118, D119, Phase 13) braucht jedes Hauling-Template der Boards und die Positionen der Orte. Vertrag: `sc-cargoplan/docs/hauling-data-format.md` (Schema 1, Abschnitt `hauling`) mit den Addenda der H1-Freigabe (V1–V4, V6, V8, K1–K3). Spike S-H0 (21.11.): `StarCitizenWiki/scunpacked-data` (octfx/ScDataDumper, dieselbe Extraktion wie api.star-citizen.wiki) hat in einem Commit `contracts/<uuid>.json` (5 166 Dateien, alle 1 843 Hauling-UUIDs von Martins API-Dump, Felder gleich bis auf die `MaxScu`-Regel der API) und `starmap_positions.json`; Tarball 195,5 MB, 28,6 s, Filtern 3,9 s. Die Wiki-API bräuchte 1 862 Aufrufe (≈ 12 min) und trägt keinen Zeitstempel je Mission; ihre Listen-Paginierung verlor im Dump 22 Einträge (1 865 Zeilen, 1 843 verschieden), darunter 3 Templates des Everus-Boards.
- **Optionen:** Quelle API oder Rohrepo; eigener Job oder Schritt in `chain`; bei Fehlschlag `hauling: null` oder Vorgänger weitertragen; Hauling-Änderungen sammeln oder allein releasen; Lücke als Stopp-Befund im Daten-PR oder eigener PR.
- **Entscheidung:** **Rohrepo, ein Commit für beide Dateien:** `gh api …/commits/master`, dann ein Tarball-GET, gestreamt (stdlib `tarfile`), nichts gecacht (SD7); Build aus der Commit-Message. **Schritt `hauling` in `chain`** nach `previous`, vor `diff`, mit `continue-on-error` – ein paralleler Job müsste CIG-Material als Artefakt übergeben (SD10). **K2: ein Fehlschlag** (Quelle, unbekanntes Titelwort, Ortslücke, Prüfung rot, Absturz) **trägt die Dateien des Vorgängers unverändert weiter**, `null` nur ohne Vorgänger; nie ein Stopp des Schiffsreleases. **Ein Hauling-Diff allein löst ein Release aus** (`changed` = Schiffe oder Hauling; `build` baut 0 Modelle, das Gate rendert unveränderte Schiffe); Stempel (`dataVersion`, `source.*`) zählen nicht. **Alias-Tabelle `tools/hauling-aliases.json`:** Vertragsname → Starmap-`uuid` (der Pool trägt den Starmap-Namen, die Vertragsform steht in `contractNames`, K1) oder `drop` (V6); sonst exakter Name im System des Templates. **Positionen:** `system ∈ {stanton, pyro, nyx}`, `type ∈ {Manmade, Manmade_VisibleOnInteraction, Planet, Star}`, nicht `hidden`, plus jeder Ort eines Pools; Name eindeutig je System (K3). **„Verschoben“ ab 1 km.** **E1: `hauling-pr` meldet jeden Fehlschlag** – Lücke als PR auf `data/hauling-aliases` (Merge erweitert die Tabelle, gibt nichts frei), sonst Issue „Hauling job failed“.
- **Gegenargument:** Spieldaten sind CIG-Material wie die Holos, und zwischen Spiel und uns steht eine Drittextraktion: hören octfx oder das Wiki auf, bekommt der nächste Build keine Templates, bis der Exit-Plan (App-D119: Scans, UEX) greift. Das Rohformat ist kein veröffentlichter API-Vertrag und kann sich mit dem Dumper ändern; die `MaxScu`-Regel ist nachgebaut. Der Monatstakt hinkt einem Patch bis zu einen Monat hinterher. Weitertragen ist stiller als `null` (daher E1). Ein Hauling-only-Release kostet ≈ 11 min Gate für unveränderte Schiffe. Die Alias-Tabelle ist Handpflege; sie wächst nur mit neuen Orten, und jede Lücke kommt als PR.
- **Konsequenz:** Paket `tools/shipdata/hauling/`, `run.py hauling` und `hauling-pr`, Job `hauling-pr`, Manifest-Abschnitt `hauling` (SD2-Addendum). Kein API-Fallback gebaut (A4), Backlog-Zeile mit Anlass. Erster Lauf (lokal, Pin `f182b7f`): 587 Templates, 157 Positionen, 62 Aliase (24 `drop`), 0 Lücken, 570 973 + 42 563 B.
- **Addendum H1 (22.11., Dry-Run 45004552167, Freigabe Claude.ai):** **Ein stellar-Pool, den nur `drop`s leeren würden, ist eine Lücke** (`stage.emptied_by_drops`): `failed`, Lücken-PR mit jedem Namen dieses Pools („its drop empties the … of a stellar template“). Planetary- und local-Pools dürfen leer werden (Räume, Höhlen ohne Position); ein stellar-Pool, der einen Ort behält, bleibt. Befund des Laufs, akzeptiert: 34 stellar-Drops in drei Templates (Stanton4 Exp Direct Medium 9→1, Stanton1 Exp Direct Medium 51→28, Stanton3 Senior Medium 19→9), keine Station, kein leerer Pool. Gegenargument: Der Vorschlag ist für solche Namen meist wieder ein `drop` (kein Kandidat); merged Martin ihn unverändert, scheitert der nächste Lauf erneut – laut, aber erst durch eine Entscheidung im PR (Alias auf einen Ort oder Regel ändern) zu lösen.

## SD15 – Id-Wechsel bei Motherlode: Schlüssel, Id-Karte im Manifest, merged, rename, Verschwinden ab 1

- **Kontext:** Motherlode hat am 10.12.2026 die `id` jedes Schiffs auf eine GUID umgestellt, die frühere RSI-Id steht
  in `rsiId`. Belegt im Dispatch 48818099320: `id` str 102/102 im GUID-Format, `rsiId` int 100 / null 2, gleich der
  Seiten-`guid` bzw. -`id`. SD-A (`docs/sd-a-abruf.md`) zeigte:
  - Die Pipeline las die `id` nie, die Datei-Id kam aus `Get-ShipId(name)`, und aus „Hyūn“ wurde `hy_n`.
  - Eine Umbenennung kam als neu + verschwunden an, gestoppt wurde erst ab 4 (SD6).
  - `ships-2026.12` trug `hyun` (SD6-Rest) und `hy_n`.
  - Die App lehnt unbekannte Felder in Schiffsdateien ab (`ShipJsonContext`, `Disallow`). Ihr Manifest-Leser steht
    seit v0.6.0 auf `Skip` und liest kein `ships`-Element.
- **Optionen:**
  - Schlüssel: GUID, `rsiId` oder `modelKey` + Name.
  - Id-Karte: Manifest, eigenes Asset `ids.json` oder `state/ids.json`.
  - Dedupe: „neuerer“ Datensatz (es gibt kein Datum je Schiff), gleiche Racks oder immer Stopp.
  - Schwelle für „verschwunden“: 3 oder 0.
  - Umbenennung: alte Datei behalten oder entfernen.
- **Entscheidung:**
  - **Schlüssel über Läufe ist `modelKey` + Name-Key.** Der Name-Key ist NFD ohne Mn, ohne Leerzeichen, groß, wie
    App-D137 (`rules.name_key`, `Get-NameKey`). GUID und `rsiId` werden mitgeführt, nie als Schlüssel genutzt.
  - **Die Datei-Id faltet Diakritika** (`Remove-Marks` vor `Get-ShipId`). Gegen die 110 Dateien von `ships-2026.12`
    verschiebt das genau `hy_n → hyun` (Test). Jede weitere Verschiebung macht den Test rot; dann kommt die Id-Karte
    als Slug-Fixierung, keine neue Regel.
  - **Id-Karte im Manifest** als `ships.<id>.ids = {guid, rsiId, name} | null` (Addendum zu SD2), nie in einer
    Schiffsdatei:
    - `guid` aus der API-`id`, wenn sie eine GUID ist, sonst aus der Seiten-`guid`;
    - `rsiId` nur aus der API;
    - was fehlt, bleibt `null`, geraten wird nichts.
  - **Die Id-Karte bleibt im Diff unverglichen**, wie `source` (Bedingung C). Der erste Lauf meldet also nicht 102
    Schiffe als geändert.
  - **Regeln in `verify`, in dieser Reihenfolge**, für jedes neu verschwundene Schiff G:
    1. **merged:** Ein anwesendes Schiff hat denselben `modelKey` und Name-Key. Dann wird `G.json` entfernt, im Report
       steht `merged`, es gibt weder `missingSince` noch `follows` (K3 aus SD-A).
    2. **rename:** Ein in diesem Lauf angelegtes Schiff hat denselben `modelKey` und einen anderen Name-Key → **Stopp**.
       Ebenso **Stopp**, wenn derselbe Slug einen anderen Namen trägt als `ids.name` des letzten Release; das zählt
       auch im Diff als Änderung.
    3. **Variante:** wie in SD6.
    4. **verschwunden** ohne Basis → **Stopp** je Schiff.
  - **Id-Notices:**
    - die erste GUID eines Schiffs → „id recorded“;
    - eine neue GUID → „id changed“, kein Stopp;
    - ein Katalog-Schiff ohne GUID → **Stopp**;
    - `rsiId: null` → kein Stopp.

    Ein Id-Wechsel allein löst kein Release aus.
  - **Dedupe:** Zwei Datensätze auf einer Datei-Id mit gleicher `className`, gleichem Name-Key und gleichen Racks (der
    Vergleich von „racks were equal“) ergeben eine Datei. Es bleibt der Datensatz, dessen Name Diakritika trägt;
    Notice `duplicate`. Jedes andere Paar ist ein `handcheck` (Stopp), die Id wird nicht geschrieben, statt `throw`.
- **Gegenargument:**
  - **H1:** Mit der Schwelle 0 kostet jedes Flackern upstream einen PR (Beispiel 600i EE: weg am 18.11., zurück am
    11.12.).
  - **H3, bekannte Kante:** Der Name-Key faltet keine Satzzeichen. „Hull-A“ → „Hull A“ bei gleichem Slug ergibt einen
    Rename-Stopp. Das ist hinnehmbar und wird nicht behoben.
  - Bei einer Umbenennung bleibt die alte Datei nach SD6 stehen (`missingSince` oder `follows`). Mit dem Merge des PR
    wird ein Rest wie `hy_n` veröffentlicht.
  - Die Id-Karte im Manifest ändert dessen Format. Ein Manifest-Leser der App, der künftig `ships` liest, muss `ids`
    dulden.
  - Der Name-Key in Python faltet `ß` zu `SS`, .NET nicht; kein Schiffsname hat eins.
- **Konsequenz:**
  - Code: `rules.merges`, `rename_findings`, `name_changes`, `id_findings`, `gone_without_base` (ersetzt
    `too_many_gone`); `fetch.catalog_ids`, `fetch.id_report` (Feldbericht in `fetch.json`, ohne Werte);
    `import-motherlode.ps1` mit `-IdsOnly` und dem Report-Feld `name`; `manifest.ids_ok`.
  - Der Schedule läuft wieder.
  - Der erste Lauf danach meldet ≈ 101 Notices „id recorded“ und `merged hy_n`, das Release trägt eine Hyūn-Datei
    `hyun.json` (SD-C).
  - **Offene Folgeentscheidung (H2), nicht gebaut (A4):** Beim ersten echten Rename entscheidet Martin zwischen:
    - die Datei des alten Namens bleibt als Alias (`follows: N`, Daten des neuen Schiffs, damit alte Ids in
      settings.json weiter laden);
    - sie wird entfernt wie `hy_n`.

## SD16 – Monde in `positions[]`, Outposts in `surface[]` (SD-D)

- **Kontext:** App v0.10.1, Gate B23: Die Collect-Zeilen der Karten nennen keinen Mond („Collect Waste from Rayari
  McGrath Research Outpost.“), und `positions.json` kannte Rayari, Shubin und Calliope nicht. Befund SD-D (12.12.2026,
  Starmap `3cc8072` und `997c6a2`): Die Orte stehen in der Quelle. Es fehlte der **Filter**, denn `positions.build`
  nahm nur Stationen, Planeten, den Stern und die Orte, die ein Pool nennt. Kein Pool nennt Calliope oder die
  Rayari-Outposts, der Pool sagt „Clio“. Die App v0.10.1 prüft Pools **exakt per Name** (`TemplateMatch.InPools`) und
  liest nur das Root-Array `positions` (`HaulingFiles.ReadPositions`), Unbekanntes überspringt sie. Ein Outpost in
  `positions[]` hätte „Rayari Cantwell Research Outpost on Clio“ per `Cleaned` auf den Outpost aufgelöst statt per
  `Body` auf Clio, außerhalb des Pools `['Clio']`. Heutige Treffer wären gebrochen (B23b).
- **Optionen:**
  - Outposts in `positions[]`: Regression in v0.10.1 bis zum nächsten App-Release.
  - Nur Monde jetzt, Outposts später zusammen mit dem App-Fix.
  - Monde in `positions[]` und Outposts in einem neuen Root-Array, das v0.10.1 nicht liest.
  - Umfang: eine Regel über alle Outposts oder eine Override-Liste nur für Rayari/Shubin.
- **Entscheidung (Martin, 12.12.2026):**
  - **Alle 18 Monde in `positions[]`**, `parent` = Planet.
  - **Alle sichtbaren Outposts** der drei Systeme mit eindeutiger uuid, die keine Position sind, kommen ins neue
    Root-Array **`surface[]`**. Die Form ist die von `positions[]`, `contractNames` leer, `parent` = Mond oder Planet
    (`positions.surface`). `schemaVersion` bleibt 1.
  - Die Formatregel „`parent` = Name, wenn er in der Datei steht“ gilt einheitlich, ohne Sonderregel. Bestehende
    Positionen auf einem Mond bekommen ihn als Parent (14 bei `997c6a2`). Der Planet bleibt bei allen derselbe: der
    nächste Planet ist gleich dem Planeten über die Parent-Kette.
  - **`check`:**
    - `surface[]` ist sortiert.
    - Jeder Parent ist ein Mond oder Planet aus `positions[]`.
    - K3 gilt über beide Arrays je System. Alle kollidierenden Namen stehen in **einem** Problem, weil der Grund des
      Stopps nur die ersten fünf Probleme trägt.
    - Pools prüfen weiter nur gegen `positions[]`.
  - **Eine Kollision ist der Hauling-Stopp (K2, `stage.py`), kein Release-Stopp:** Status `failed`, Exit 0, die
    Hauling-Dateien des Vorgängers werden getragen, die Schiffsseite bleibt unberührt, `hauling-pr` meldet es als
    Issue.
  - Der Diff hat einen eigenen Block `surface` (neu, weg, umbenannt, verschoben). Eine Änderung nur in `surface[]`
    zählt als `changed` (SD14). Das Changelog bekommt die Zeile „Surface places“.
- **Gegenargument:**
  - Zwei Arrays für eine Sache: Die nächste App muss beide zusammenführen und einen Ort aus `surface[]` über seinen
    Parent gegen den Pool prüfen. Bis dahin bleiben die Karten ohne Mond auch mit den neuen Daten none.
  - `positions.json` wächst von 42 auf 125 KB und wird vor dem ersten Frame gelesen (App-T13.10 misst den Start).
  - Die Regel nimmt 306 Outposts auf, darunter viele, die kein Vertrag nennt. Dafür braucht der nächste fehlende
    Outpost keinen Eintrag.
- **Konsequenz:**
  - Code: `positions.TYPES` + `Moon`, `positions.surface`, `check.surface_problems`, `diff.places_diff` und
    `surface_line`, `stage` schreibt `surface` und nennt die Zahl.
  - Format-Addendum SD-D in `sc-cargoplan/docs/hauling-data-format.md`. Im App-Repo eine Zeile unter „Als Nächstes“:
    `surface[]` einlesen, `InPools` über den Parent prüfen.
  - Lokal gemessen auf `997c6a2` gegen `ships-2026.12`:
    - `positions[]` 157 → 167 (+10 Monde): 116 gleich, 28 verschoben, 14 nur Parent None → Mond (davon 1 auch
      verschoben), 0 weg oder umbenannt.
    - `surface[]` 306 (Stanton 265, Pyro 41).
    - 0 Probleme, 125 417 B.

## SD17 – Pool-Overrides mit Herkunft je Zeile (SD-E)

- **Kontext:** App v0.10.1, Gate B23: Zwei Verträge bietet das Terminal an Port Tressler an, ihr Pickup-Pool nennt nur
  Orte auf microTech (P24, 21 Orte samt MIC-L1…L5): Junior Direct Medium 56.000 Tin (`b54e97d4`) und Rookie Direct XS
  50.250 Tungsten (`c538a943`). Die App-Regel „leere Pool-Seite = Hub“ (App-D121) greift nicht, die Seite ist nicht
  leer. Dazu Junior Small 59.750 Agricultural Supplies (`7548fb6f`): Abholung an Rayari Anvik/Kaltag auf Calliope, P24
  ohne Calliope. Belege: `scans.log` Martin vom 10.12.2026, Zeilen 783, 1090, 1470. P24 steht in 30 Templates; kein
  Template nannte Port Tressler oder Calliope. Es gab nur die Alias-Tabelle (Name → Starmap, `drop`), keinen
  Mechanismus, einem Pool einen Ort hinzuzufügen.
- **Optionen:**
  - Override pro Template in einer eigenen Tabelle, mit Herkunft.
  - Regel „LEO-Hub in jeden Planetary-Pool“: 62 Phantomverträge an Everus (App-D136-Gegenargument), A4.
  - Override am Pool P24: wirkte auf 30 Templates, für die es keinen Beleg gibt.
  - Nichts tun, bis die Quelle nachzieht: die Verträge bleiben none.
- **Entscheidung (Martin, 12.12.2026, Startprompt §5 und Freigabe SD-E):**
  - **`tools/hauling-overrides.json`**, eine Zeile je Template: `uuid` (`debugName` für Menschen), `pickupPool`
    und/oder `dropoffPool` mit den Namen, `origin` (Pflicht). Angewandt nach `normalize`, **vor** der Alias-Tabelle,
    die dann sortiert und die Namen wie jeden anderen auflöst (ein unbekannter Name ist eine Lücke). Nur hinzufügen,
    nie entfernen. `hauling-templates.json` bleibt Schema 1, keine neuen Felder.
  - **Hauling-Stopp (K2)**, kein Release-Stopp: eine Zeile ohne `origin` oder Seite, mit unbekanntem Feld, oder für
    eine Seite, die **leer ist oder nur durch Drops leer würde**. `[]` heißt in der App Hub bzw. jeder Ort (D121), ein
    Name dort änderte die Bedeutung der Seite.
  - **Hinweis**, kein Stopp: Template weg, Name schon im Pool, anderer `debugName`. Die Zeile kann dann gehen.
  - Summary `hauling-templates`, `hauling.json` (`overrides`, `counts.overrides`) und Changelog („Pool overrides“ mit
    Herkunft) nennen jede angewandte Zeile.
  - **Drei Zeilen:** Port Tressler im Pickup von Tin und Tungsten, Calliope im Pickup von Agri. Tungstens Dropoff
    bleibt (kein Beleg).
  - **Die vier Höhlen-Templates auf Calliope bleiben leer** (Option 1, Martin): `8b9cf4a8`, `a5a8a3ce`, `ba8cf0ca`,
    `e4ada47c`. Ihre Calliope-Seite trägt in der Quelle nur „The cave can only be accessed on foot.“ (Drop), also
    `[]`. Leer ist dort der ehrliche Quellstand und in v0.10.1 die funktionierende Wildcard.
  - Keine Regel. Auslöser, über eine nachzudenken: ein dritter Fall derselben Ursache.
- **Gegenargument:**
  - Handgepflegte Daten neben der Quelle: zieht CIG oder die Quelle nach, bleibt die Zeile stehen, bis jemand den
    Hinweis liest. Ein verschwundenes Template ist nur ein Hinweis, kein Stopp.
  - Die Calliope-Zeile wirkt erst mit dem App-Punkt „`surface[]` einlesen, `InPools` über den Parent“. Die
    Collect-Zeilen nennen den Mond nicht, also bleibt der Agri-Scan mit v0.10.1 none.
  - Hätte SD-E auch die vier Höhlen-Templates mit Calliope gefüllt (Option 2), wäre das eine **Regression** in v0.10.1
    gewesen: Junior Small 59.750 Quartz/Corundum und Experienced Small 163.750 Waste/Scrap (Collect-Zeilen ohne Mond,
    heute dank leerer Seite zugeordnet) wären none geworden, dazu neue Loop-Zeilen Port Tressler ⇄ Calliope ohne
    Scan. Die geschärfte Regel 2 schließt das aus.
- **Konsequenz:**
  - Code: `templates.override` (`Overridden`), `stage` lädt `tools/hauling-overrides.json` (Pflichtdatei),
    `diff.override_lines`. Name mit dem Präfix der Alias-Tabelle; `overrides.json` im Wurzelordner bleibt die
    Transform-Tabelle der Schiffe (A1: kein zweiter Mechanismus, ein anderer Gegenstand).
  - Kein App-Commit: das Format ändert sich nicht; Changelog und Notes des Data-Release nennen die Zeilen.
  - Lokal gemessen auf `997c6a2`: 587 Templates, genau 3 geändert (nur `pickupPool`, nur um den Namen),
    `positions[]` 167 und `surface[]` 306 bitgleich, 0 Lücken, 0 Probleme. Port Tressler nur in `b54e97d4` und
    `c538a943`, Calliope nur in `7548fb6f`.
  - Backlog: die vier Höhlen-Templates, Auslöser App-Punkt 4; auch dann ist das Füllen eine eigene Entscheidung.
