# SD-A Abrufbeleg – Motherlode nach dem Id-Wechsel (11.12.2026)

Shipdata-Session `ships-2026.12.1`, Task SD-A (`docs/plans/SD-A-schutz.md`). Lesend: kein Entwurf, kein Release,
nichts in `ships/`. Rohantworten nur außerhalb des Repos (A17); die Tabellen unten sind Auszüge, kein Rohdump.

## Ergebnis

- **Upstream** liefert `guid` (GUID-Format, 102 / 102, eindeutig) und eine ganzzahlige `id` (vermutlich die RSI-Id).
  Ob diese `id` dem API-Feld `rsiId` entspricht, ist **offen** (kein Key, K2).
- **Die Pipeline liest die Motherlode-`id` nirgends.** Die Datei-Id kommt aus dem Namen. Der Id-Wechsel ist für den
  Lauf unsichtbar.
- **Hyūn steht upstream einmal** (`GAMA_Hyun`, `id` 330). Das Duplikat in `ships-2026.12` stammt aus SD6
  („nie löschen“), nicht aus zwei Datensätzen.
- **Eine Umbenennungs-Erkennung existiert in der Pipeline nicht**, anders als im Startprompt angenommen (Auflage H2
  v0.9.1). Eine Umbenennung kommt als „neu + verschwunden“ an, und 1–3 davon werden ohne Stopp veröffentlicht. SD-B
  führt sie als Stopp-Regel ein.
- **Nächster automatischer Lauf:** 01.01.2027, 04:23 UTC. **Schedule ausgesetzt** bis SD-B (Commit `95e8546`, wirksam
  mit dem Merge nach `main`).

## 1. Abruf

| Quelle | Wann | Anfragen | Ergebnis |
|---|---|---|---|
| Dispatch `dry-run` auf `feat/sd-a-schutz`, Lauf [48810001222](https://github.com/MRiediger/sc-cargoplan-shipdata/actions/runs/48810001222) | 11.12.2026 15:07–15:10 UTC | 1 API-Call, 1 Seiten-GET, 1 Modell-GET | Katalog `4.10.3-LIVE.13220821`, `updatedAt 2026-11-24T11:06:24.037Z`, 102 Schiffe, 102 mit Modell; `pytest` **270 passed in 34.60s** |
| Seite `cryon.rocks/ops/cargo` ohne Key, lokal (Spike außerhalb des Repos, `fetch.fetch_page` + `fetch.ships_array_text`) | 11.12.2026 | 1 Seiten-GET | 112 905 B, 102 Schiffe; Felder `id, guid, className, name, maker, cargo, sizes, grids, modelUrl` |

Die API-Antwort selbst bleibt auf dem Runner. Die Seite trägt dieselben 102 Schiffe (gleiche `className`-Menge wie der
Diff des Laufs).

## 2. Id-Befund

- `guid`: 102 / 102 im Format `8-4-4-4-12` (Kleinbuchstaben hex), alle eindeutig.
- `id` (Seite): 102 / 102 ganzzahlig und eindeutig, 100 positiv (159 … 330).
  - Zwei sind negativ: **600i Executive Edition** (−1296363801) und **F7C Hornet Mk II** (−750229354). Beides sind
    Schiffe, die bei uns aus Fleetyards stammten. Die Lesart „Ersatz-Id ohne RSI-Listing“ ist eine Vermutung.
- **`rsiId` als Feldname ist auf der Seite nicht zu sehen.** Ohne Key ist die API nicht lesbar (K2). Ob API-`rsiId` ==
  Seiten-`id` gilt, bleibt eine **offene Lücke**. SD-A blockiert das nicht.
- **„`rsiId` == alte `id`“ ist nicht belegbar.** Die alte Motherlode-`id` hat die Pipeline nie gespeichert (Manifest,
  Schiffsdateien, `state/`), und ein alter Katalog liegt nicht mehr vor.
- **Hyūn:** genau ein Eintrag (`Hyūn`, `GAMA_Hyun`, `id` 330, GUID `153f546b…`), Datei-Id nach heutiger Regel `hy_n`.
- **Neue Schiffe seit `ships-2026.12`:** keine. Jeder Name ergibt eine bestehende Datei-Id.
  - **Zurück:** 600i Executive Edition, mit eigenem Modell und 7 Grids.
- **Namensabweichungen:** nur alte Fälle.
  - Mercury: `$IdOverrides`; die Datei heißt „CRUS Mercury Star Runner“.
  - 600i EE: Fleetyards-Schreibweise „Executive-Edition“.

### Schiffe der Seite → Datei-Id (Regel `Get-ShipId`), GUID auf 8 Zeichen gekürzt

| Schiff (Seite) | Datei-Id | className | GUID ok | id (Seite) | Abweichung |
|---|---|---|---|---|---|
| ORIG 100i | `100i` | `ORIG_100i` | ja `990354c2` | 159 | – |
| ORIG 125a | `125a` | `ORIG_125a` | ja `1ce3230f` | 160 | – |
| ORIG 135c | `135c` | `ORIG_135c` | ja `a2969f33` | 161 | – |
| ORIG 300i | `300i` | `ORIG_300i` | ja `00390fe6` | 7 | – |
| ORIG 315p | `315p` | `ORIG_315p` | ja `67ec2dff` | 8 | – |
| ORIG 325a | `325a` | `ORIG_325a` | ja `95c905a8` | 9 | – |
| ORIG 350r | `350r` | `ORIG_350r` | ja `d3bdbe6d` | 10 | – |
| ORIG 400i | `400i` | `ORIG_400i` | ja `9476ab70` | 223 | – |
| ORIG 600i Executive Edition | `600i_executive_edition` | `ORIG_600i_Executive_Edition` | ja `df89d8d4` | -1296363801 | file has missingSince 2026-11-18; name file 'ORIG 600i Executive-Edition' vs page 'ORIG 600i Executive Edition' |
| ORIG 600i Explorer | `600i_explorer` | `ORIG_600i` | ja `d824efdb` | 141 | – |
| ORIG 600i Touring | `600i_touring` | `ORIG_600i_Touring` | ja `b1202aab` | 140 | – |
| ORIG 890 Jump | `890_jump` | `ORIG_890Jump` | ja `fce22a4e` | 55 | – |
| CRUS A2 Hercules | `a2_hercules` | `CRUS_Starlifter_A2` | ja `ef4e969f` | 164 | – |
| RSI Apollo Medivac | `apollo_medivac` | `RSI_Apollo_Medivac` | ja `e349fe31` | 167 | – |
| RSI Apollo Triage | `apollo_triage` | `RSI_Apollo_Triage` | ja `79aaf90d` | 166 | – |
| ANVL Asgard | `asgard` | `ANVL_Asgard` | ja `d510ba28` | 299 | – |
| RSI Aurora Mk I CL | `aurora_mk_i_cl` | `RSI_Aurora_GS_CL` | ja `d5b0df23` | 5 | – |
| RSI Aurora Mk I ES | `aurora_mk_i_es` | `RSI_Aurora_GS_ES` | ja `b78ddbd0` | 1 | – |
| RSI Aurora Mk I LN | `aurora_mk_i_ln` | `RSI_Aurora_GS_LN` | ja `3705c770` | 6 | – |
| RSI Aurora Mk I LX | `aurora_mk_i_lx` | `RSI_Aurora_GS_LX` | ja `a973555e` | 3 | – |
| RSI Aurora Mk I MR | `aurora_mk_i_mr` | `RSI_Aurora_GS_MR` | ja `e83ea31d` | 4 | – |
| RSI Aurora Mk I SE | `aurora_mk_i_se` | `RSI_Aurora_GS_SE` | ja `fa6da362` | 313 | – |
| RSI Aurora Mk II | `aurora_mk_ii` | `RSI_Aurora_Mk2` | ja `aac85eb3` | 312 | – |
| AEGS Avenger Titan | `avenger_titan` | `AEGS_Avenger_Titan` | ja `8f801e33` | 102 | – |
| AEGS Avenger Titan Renegade | `avenger_titan_renegade` | `AEGS_Avenger_Titan_Renegade` | ja `758c5aeb` | 124 | – |
| CRUS C1 Spirit | `c1_spirit` | `CRUS_Spirit_C1` | ja `6bfa4496` | 234 | – |
| CRUS C2 Hercules | `c2_hercules` | `CRUS_Starlifter_C2` | ja `d25318cb` | 162 | – |
| ANVL C8 Pisces | `c8_pisces` | `ANVL_C8_Pisces` | ja `e5133c97` | 191 | – |
| ANVL C8X Pisces Expedition | `c8x_pisces_expedition` | `ANVL_C8X_Pisces_Expedition` | ja `33e7e3bc` | 192 | – |
| ANVL Carrack | `carrack` | `ANVL_Carrack` | ja `07fc562c` | 62 | – |
| ANVL Carrack Expedition | `carrack_expedition` | `ANVL_Carrack_Expedition` | ja `4e1b4f6b` | 206 | – |
| DRAK Caterpillar | `caterpillar` | `DRAK_Caterpillar` | ja `ba26939b` | 24 | – |
| DRAK Clipper | `clipper` | `DRAK_Clipper` | ja `6b17bca0` | 308 | – |
| RSI Constellation Mk IV Andromeda | `constellation_mk_iv_andromeda` | `RSI_Constellation_Andromeda_GS` | ja `7cf3777a` | 45 | – |
| RSI Constellation Mk IV Aquila | `constellation_mk_iv_aquila` | `RSI_Constellation_Aquila_GS` | ja `0775ee70` | 47 | – |
| RSI Constellation Mk IV Phoenix | `constellation_mk_iv_phoenix` | `RSI_Constellation_Phoenix_GS` | ja `5078ee67` | 49 | – |
| RSI Constellation Mk IV Taurus | `constellation_mk_iv_taurus` | `RSI_Constellation_Taurus_GS` | ja `bd326bcf` | 46 | – |
| RSI Constellation Mk V Centaurus | `constellation_mk_v_centaurus` | `RSI_Constellation_Mk5_Centaurus` | ja `b8a000c7` | 325 | – |
| DRAK Corsair | `corsair` | `DRAK_Corsair` | ja `baf232e9` | 178 | – |
| ARGO CSV-SM | `csv_sm` | `ARGO_CSV_Cargo` | ja `10472b8f` | 281 | – |
| DRAK Cutlass Black | `cutlass_black` | `DRAK_Cutlass_Black` | ja `9faed9a0` | 56 | – |
| DRAK Cutlass Blue | `cutlass_blue` | `DRAK_Cutlass_Blue` | ja `92321292` | 58 | – |
| DRAK Cutlass Red | `cutlass_red` | `DRAK_Cutlass_Red` | ja `1e10f5a3` | 57 | – |
| DRAK Cutter | `cutter` | `DRAK_Cutter` | ja `c321862c` | 242 | – |
| DRAK Cutter Rambler | `cutter_rambler` | `DRAK_Cutter_Rambler` | ja `2b33a31f` | 266 | – |
| DRAK Cutter Scout | `cutter_scout` | `DRAK_Cutter_Scout` | ja `9ddebfbf` | 259 | – |
| ANVL F7C Hornet Mk II | `f7c_hornet_mk_ii` | `ANVL_Hornet_F7C_Mk2` | ja `c33747df` | -750229354 | – |
| MISC Fortune | `fortune` | `MISC_Fortune` | ja `eadec391` | 288 | – |
| MISC Freelancer | `freelancer` | `MISC_Freelancer` | ja `7c66a0db` | 16 | – |
| MISC Freelancer DUR | `freelancer_dur` | `MISC_Freelancer_DUR` | ja `6147293f` | 31 | – |
| MISC Freelancer MAX | `freelancer_max` | `MISC_Freelancer_MAX` | ja `dc9a323d` | 32 | – |
| MISC Freelancer MIS | `freelancer_mis` | `MISC_Freelancer_MIS` | ja `88da90fe` | 33 | – |
| RSI Galaxy | `galaxy` | `RSI_Galaxy` | ja `dc6e9178` | 244 | – |
| DRAK Golem OX | `golem_ox` | `DRAK_Golem_OX` | ja `5e967237` | 309 | – |
| AEGS Hammerhead | `hammerhead` | `AEGS_Hammerhead_GS` | ja `23f1c7e9` | 151 | – |
| RSI Hermes | `hermes` | `RSI_Hermes` | ja `70961a18` | 310 | – |
| MISC Hull A | `hull_a` | `MISC_Hull_A` | ja `87d4efa8` | 84 | – |
| MISC Hull B | `hull_b` | `MISC_Hull_B` | ja `78b86d46` | 85 | – |
| MISC Hull C | `hull_c` | `MISC_Hull_C` | ja `0fe2238e` | 41 | – |
| GAMA Hyūn | `hy_n` | `GAMA_Hyun` | ja `153f546b` | 330 | – |
| AEGS Idris-M | `idris_m` | `AEGS_Idris_M` | ja `9fc99d65` | 27 | – |
| AEGS Idris-P | `idris_p` | `AEGS_Idris_P` | ja `0426f6e9` | 28 | – |
| CRUS Intrepid | `intrepid` | `CRUS_Intrepid` | ja `e4c1c4ad` | 280 | – |
| DRAK Ironclad | `ironclad` | `DRAK_Ironclad` | ja `20a32b77` | 274 | – |
| DRAK Ironclad Assault | `ironclad_assault` | `DRAK_Ironclad_Assault` | ja `c48ee625` | 275 | – |
| ANVL Liberator | `liberator` | `ANVL_Liberator` | ja `d904c0c6` | 224 | – |
| CRUS M2 Hercules | `m2_hercules` | `CRUS_Starlifter_M2` | ja `b81d4b6c` | 163 | – |
| ORIG M80 | `m80` | `ORIG_m80` | ja `f2f173af` | 315 | – |
| CRUS Mercury | `mercury_star_runner` | `CRUS_Star_Runner` | ja `337afc79` | 168 | name file 'CRUS Mercury Star Runner' vs page 'CRUS Mercury' |
| ARGO MOLE | `mole` | `ARGO_MOLE` | ja `62e11163` | 201 | – |
| ARGO MOTH | `moth` | `ARGO_MOTH` | ja `a4825b27` | 311 | – |
| ARGO MPUV Cargo | `mpuv_cargo` | `ARGO_MPUV` | ja `ccd1d70f` | 114 | – |
| ARGO MPUV Tractor | `mpuv_tractor` | `ARGO_MPUV_1T` | ja `bdfe0ba0` | 268 | – |
| DRAK Mule | `mule` | `DRAK_Mule` | ja `20da05bd` | 231 | – |
| CNOU Mustang Alpha | `mustang_alpha` | `CNOU_Mustang_Alpha` | ja `0bdd86fb` | 65 | – |
| CNOU Nomad | `nomad` | `CNOU_Nomad` | ja `4d4fe0bc` | 216 | – |
| ANVL Paladin | `paladin` | `ANVL_Paladin` | ja `54801a0c` | 282 | – |
| RSI Perseus | `perseus` | `RSI_Perseus` | ja `cc53af87` | 217 | – |
| RSI Polaris | `polaris` | `RSI_Polaris` | ja `8dc46416` | 116 | – |
| ESPR Prowler Utility | `prowler_utility` | `ESPR_Prowler_Utility` | ja `5606f100` | 300 | – |
| ARGO RAFT | `raft` | `ARGO_RAFT` | ja `a569bda9` | 226 | – |
| GAMA Railen | `railen` | `GAMA_Railen` | ja `7e123911` | 222 | – |
| AEGS Reclaimer | `reclaimer` | `AEGS_Reclaimer` | ja `24988a77` | 51 | – |
| AEGS Redeemer | `redeemer` | `AEGS_Redeemer` | ja `0bd11f6b` | 59 | – |
| MISC Reliant Kore | `reliant_kore` | `MISC_Reliant` | ja `953d7cfe` | 90 | – |
| MISC Reliant Tana | `reliant_tana` | `MISC_Reliant_Tana` | ja `7049e96f` | 107 | – |
| AEGS Retaliator | `retaliator` | `AEGS_Retaliator` | ja `f9c49eee` | 99 | – |
| RSI Salvation | `salvation` | `RSI_Salvation` | ja `8db2e5e8` | 307 | – |
| GREY Shiv | `shiv` | `GLSN_Shiv` | ja `89002d3a` | 304 | – |
| ARGO SRV | `srv` | `ARGO_SRV` | ja `0e66b0eb` | 176 | – |
| MISC Starfarer | `starfarer` | `MISC_Starfarer` | ja `e19c0816` | 88 | – |
| MISC Starfarer Gemini | `starfarer_gemini` | `MISC_Starfarer_Gemini` | ja `cf985bad` | 89 | – |
| MISC Starlancer MAX | `starlancer_max` | `MISC_Starlancer_Max` | ja `28fd4d5f` | 278 | – |
| MISC Starlancer TAC | `starlancer_tac` | `MISC_Starlancer_TAC` | ja `0223db83` | 279 | – |
| GAMA Syulen | `syulen` | `GAMA_Syulen` | ja `0b2d98c9` | 265 | – |
| AEGS Tiburon | `tiburon` | `AEGS_Tiburon` | ja `0a4c7ba8` | 316 | – |
| GAMA Tyilui | `tyilui` | `GAMA_Tyilui` | ja `e2c0ea40` | 320 | – |
| GRIN UTV | `utv` | `GRIN_UTV` | ja `93156122` | 314 | – |
| ANVL Valkyrie | `valkyrie` | `ANVL_Valkyrie` | ja `699f04ea` | 169 | – |
| DRAK Vulture | `vulture` | `DRAK_Vulture` | ja `c6724c1e` | 165 | – |
| RSI Zeus Mk II CL | `zeus_mk_ii_cl` | `RSI_Zeus_CL` | ja `a56b9407` | 257 | – |
| RSI Zeus Mk II ES | `zeus_mk_ii_es` | `RSI_Zeus_ES` | ja `f0e3cf6d` | 251 | – |

### Dateien in `ships-2026.12` ohne Eintrag auf der Seite (8)

| Datei-Id | Name | Manifest | |
|---|---|---|---|
| `carrack_expedition_w_c8x` | ANVL Carrack Expedition w/C8X | missingSince None | follows carrack |
| `carrack_w_c8x` | ANVL Carrack w/C8X | missingSince None | follows carrack |
| `cyclone` | TMBL Cyclone | missingSince 2026-11-18 | follows None |
| `hyun` | GAMA Hyun | missingSince 2026-12-01 | follows None |
| `mole_carbon_edition` | ARGO MOLE Carbon Edition | missingSince None | follows mole |
| `mole_talus_edition` | ARGO MOLE Talus Edition | missingSince None | follows mole |
| `mustang_alpha_vindicator` | CNOU Mustang Alpha Vindicator | missingSince None | follows mustang_alpha |
| `valkyrie_liberator_edition` | ANVL Valkyrie Liberator Edition | missingSince None | follows valkyrie |

Am 01.12. waren es 9: Der 600i EE ist inzwischen zurück.

## 3. Wo die Motherlode-`id` gelesen wird

**Nirgends im Produktionscode.**

| Stelle | Was sie liest |
|---|---|
| `tools/import-motherlode.ps1:113-118` (`Get-ShipId`), Aufruf `:484` | **Datei-Id aus `name`**: Kleinschreibung, `[^a-z0-9]+` → `_`, `$IdOverrides` `:77-81`. Erzeugt `hy_n` aus „Hyūn“ |
| `tools/shipdata/fetch.py:125` (`join`) | kopiert alle API-Felder samt `id` nach `work/catalog.json`; danach liest niemand `id` |
| `tools/shipdata/fetch.py:99-116` (`check_api`) | prüft `gameBuild`, `updatedAt`, `name`, `grids` – nicht `id` |
| `tools/shipdata/manifest.py:37` | Manifest `ships` nach **Datei-Id** |
| `tools/shipdata/stages.py:130-148`, `tools/import-motherlode.ps1:533` | Diff und Import-Report nach Datei-Id |
| `tools/shipdata/stages.py:146, 301` | `overrides.json` nach Datei-Id |
| `tools/import-motherlode.ps1:100-106`, `tools/shipdata/stages.py:65-68` | `modelKey` aus `className` (Holo, Umriss) |
| `tools/import-motherlode.ps1:540, 559` | Model-Map `id,className,modelKey` (Datei-Id) |
| `tests/conftest.py:36`, `tests/test_fetch.py:15-23` | numerische `id` **nur in Fixtures** |
| App: `src/CargoPlan.Core/Ships/ShipJsonContext.cs:10` | liest keine Motherlode-Id; `UnmappedMemberHandling.Disallow` lehnt unbekannte Felder in Schiffsdateien ab |

## 4. Was der Lauf am 01.01.2027 täte (Stand des Katalogs vom 11.12.)

Belegt durch den Dry-Run:
- **diff:** 1 geändert und zurück (`600i_executive_edition`), 0 neu, 0 neu verschwunden, 8 früher verschwunden, 101
  gleich.
  - Modelle: 1 neu (600i EE), 0 Re-Export.
  - Import: `absent 8, kept 1, same 100, updated 1`.
- **build:** 1 Modell in 26 s.
- **verify:** **1 Stopp** → PR-Pfad. Grund: `judge orig-600i-executive-edition`, SD5 Fall 4 (kein vergleichbares Holo:
  „fleetyards (holo-v1)“ → `ORIG_600i_Executive_Edition`, Hausdorff 0,0029 → 0,0045).
- **Neu gegenüber dem 01.12.:** `hyun` gilt jetzt als **Variante** von `hy_n` („gone, takes the data of hy_n (racks were
  equal)“). `ships-2026.12.1` trüge also beide Dateien, `hyun` mit `follows: hy_n`.
- **Hauling:** neuer Quell-Commit `997c6a2e221c` (gleicher Build `4.10.3-LIVE.13165946`). Templates 587 gleich,
  Positionen **28 verschoben** (> 1 km), 0 neu/weg/umbenannt. Der Report nennt nur Zähler.
- **Version:** `ships-2026.12.1` (`next_version`, nächste freie `.N`).
- `release --dry-run`: 107 Assets, 32 747 149 B.

**Zum Stopp:** Heute stoppt der Lauf, aber nur zufällig, wegen des 600i EE. Der Id-Wechsel selbst erreicht keine Regel.
Umbenennungen werden nicht erkannt. Beleg ist der Lauf vom 01.12. ([46764001100](https://github.com/MRiediger/sc-cargoplan-shipdata/actions/runs/46764001100)):
- `1 new (hy_n), 1 newly gone (hyun)`, 0 Findings, veröffentlicht;
- Stopp erst bei mehr als 3 neu Verschwundenen ohne Basis (`rules.py:5, 60-65`).

Damit ist der Stopp nicht belegbar, und die Regel des Startprompts greift: **Schedule ausgesetzt**.

## 5. Lauftermin und Schedule

- Cron `23 4 1 * *` → **Fr 01.01.2027, 04:23 UTC** (05:23 MEZ).
- Ausgesetzt mit `95e8546`: Cron-Zeilen auskommentiert mit Marker, `tests/test_workflow.py` prüft den Pausenzustand.
  `workflow_dispatch` und `publish-merged` bleiben an. Wirksam erst mit dem Merge nach `main` (Cron liest nur den
  Default-Branch).
- SD-B: „Schedule wieder an, Test zurück“.

## 6. Antworten auf die offenen Punkte des Startprompts

1. **Lauftermin / Stopp:** 01.01.2027 04:23 UTC. Bei Id-Wechseln stoppt nichts, weil sie unsichtbar sind. Umbenennungen
   werden nicht erkannt (1–3 ohne Stopp). → Schedule ausgesetzt.
2. **`ShipDto` und unbekannte Felder:** nein. `ShipJsonContext` steht auf `Disallow`. GUID und `rsiId` kommen ohne
   Schema-Bump nicht in die Schiffsdateien.
3. **Slug-Regel:** `Get-ShipId` (`import-motherlode.ps1:113-118`) ersetzt jedes Zeichen außer `a-z0-9` durch `_`. Ob
   eine diakritika-faltende Regel weitere Ids verschiebt, prüft SD-B mit dem Test über alle Ids des Pins. In den 102
   Namen der Seite ist „Hyūn“ der einzige mit Nicht-ASCII-Buchstaben (Tabelle oben).
4. **Fundstellen der `id`:** Abschnitt 3. Kein Produktionscode parst sie als Zahl, nur Fixtures.
5. Rayari/Shubin: SD-D.
6. **Punkt-Release:** Ein Dispatch ohne Dry-Run im Dezember heißt automatisch `ships-2026.12.1` (`workflow.py:35-39`).
   Er geht wegen des 600i EE heute über den Daten-PR, und Martins Merge veröffentlicht.
7. **GUID-Wechsel sichtbar:** ja, `guid` auf der Seite für alle 102 Schiffe. Ein Termin für die Hyūn-Bereinigung ist
   nicht bekannt. Upstream ist Hyūn heute ohnehin nur einmal da.

## 7. Folgen für SD-B (und Hinweise für die weiteren Tasks)

- **Merge-Regel (K3):** Fällt der Slug eines Datensatzes unter der neuen Regel auf eine bestehende Datei (Hyūn →
  `hyun`), wird die Datei mit dem abweichenden Slug (`hy_n.json`) entfernt und im Lauf-Report als `merged` genannt.
  SD6 `missingSince` und die Variantenregel greifen dafür nicht. Ohne diese Regel bliebe `hy_n` per SD6 als
  `missingSince` oder als Variante stehen.
- **Umbenennung als Stopp-Regel:** gleicher `modelKey`, anderer normalisierter Name → Stopp mit PR. Ein Merge nach K3
  ist keine Umbenennung.
- **GUID und `rsiId` mitführen** ohne Key lokal. Zwei Wege, nicht gebaut:
  - (a) Ein Report-Schritt auf dem Runner schreibt je Schiff nur `id`, `rsiId` (bzw. `guid`) und Name als Artefakt;
    A17-konform, keine Grids, kein Katalog.
  - (b) Key-Rotation, damit ein lokaler Abruf möglich wird.
- Die Seite trägt `guid` ohne Key. Für die Id-Karte reicht sie, wenn SD-B die GUID der Seite nimmt. Die
  Feldbenennung der API (`id` vs. `guid`, `rsiId`) bleibt zu belegen.
- **600i EE:** Jeder echte Lauf geht über den Daten-PR (SD5 Fall 4), auch der Release-Lauf von `ships-2026.12.1`.
- **SD-D:** 28 verschobene Positionen im neuen Hauling-Commit. Die Namen stehen nur im PR-Text eines echten Laufs.
  Beim Golden-Vergleich gegen `2026.11.2` mitdenken.
