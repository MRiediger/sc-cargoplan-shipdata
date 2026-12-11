"""tools/import-motherlode.ps1 as this repo changes it (plan T12.1, P6): the date stays the API's string, -Create takes
modelKey from the key map, a never-seen className gets a derived key, no anchors at the racks' middle, a machine-readable
report. The rest of the import is tested in the app repo (ImportMotherlodeScriptTests.cs) until T12.5."""
import json
import shutil
from pathlib import Path

import pytest

from conftest import FIXTURES, catalog, grid, needs_pwsh, ship, write_json
from shipdata import importer, rules

OUTLINES = {'schemaVersion': 1, 'generatedAt': 'x', 'dataVersion': 'x', 'ships': [
    {'slug': 'test-known', 'lengthM': 10, 'beamM': 5, 'heightM': 3, 'floorM': -2.5, 'outline': [[0, 0], [1, 0], [1, 1]]},
    {'slug': 'test-fresh', 'lengthM': 10, 'beamM': 5, 'heightM': 3, 'floorM': -1.25, 'outline': [[0, 0], [1, 0], [1, 1]]}]}


def run(tmp: Path, cat: dict, key_map: dict[str, str] | None = None, outlines: dict | None = None,
        ships: dict[str, Path] | None = None) -> importer.ImportResult:
    folder = tmp / 'ships'
    folder.mkdir(exist_ok=True)
    for sid, src in (ships or {}).items():
        shutil.copyfile(src, folder / f'{sid}.json')
    return importer.run_import(write_json(tmp / 'catalog.json', cat), folder, write_json(tmp / 'outlines.json', outlines or OUTLINES),
                               tmp / 'map.csv', tmp / 'report.json', key_map or {}, create=True)


@needs_pwsh
def test_source_keeps_the_api_date_string(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Known', 'TEST_Known', [grid('a', [2, 2, 1], [0, 0, 0])])]), {'TEST_Known': 'test-known'})
    text = (tmp_path / 'ships' / 'known.json').read_text(encoding='utf-8')
    assert '"source": "cryon.rocks (Motherlode) 4.10.3-LIVE.13165946, 2026-11-12T20:50:33.036Z",' in text, r.output


@needs_pwsh
def test_create_takes_model_key_from_the_key_map(tmp_path: Path) -> None:
    """An older key that the className does not give (as crus-mercury-star-runner for CRUS_Star_Runner) stays."""
    run(tmp_path, catalog([ship('Known', 'TEST_Known', [grid('a', [2, 2, 1], [0, 0, 0])])]), {'TEST_Known': 'test-legacy-key'})
    assert json.loads((tmp_path / 'ships' / 'known.json').read_text(encoding='utf-8'))['modelKey'] == 'test-legacy-key'


@needs_pwsh
def test_a_never_seen_class_name_gets_a_derived_key_and_anchors_from_the_model(tmp_path: Path) -> None:
    run(tmp_path, catalog([ship('Fresh', 'TEST_Fresh', [grid('a', [2, 2, 1], [0.3, 0, 0])])]))
    doc = json.loads((tmp_path / 'ships' / 'fresh.json').read_text(encoding='utf-8'))
    assert doc['modelKey'] == 'test-fresh'
    # Anchors from the model: holoOrigin = s, outlineOrigin.z = s.z + floorM / 1.25 (= -1); never the racks' middle.
    assert doc['outlineOrigin'][2] == doc['holoOrigin'][2] - 1
    assert doc['holoOrigin'] != [1, 1, 0.5]


@needs_pwsh
def test_a_new_ship_without_a_floor_is_written_without_anchors_and_reported(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Other', 'TEST_Other', [grid('a', [2, 2, 1], [0, 0, 0])])]))
    doc = json.loads((tmp_path / 'ships' / 'other.json').read_text(encoding='utf-8'))
    assert 'holoOrigin' not in doc and 'outlineOrigin' not in doc
    entry = r.by_id['other']
    assert (entry['status'], entry['anchorsKept'], entry['modelKey']) == ('created', True, 'test-other')


@needs_pwsh
def test_a_new_ship_without_a_model_is_not_written(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Nomodel', None, [grid('a', [2, 2, 1], [0, 0, 0])])]))
    assert not (tmp_path / 'ships' / 'nomodel.json').exists()
    assert r.by_id['nomodel']['status'] == 'new'


@needs_pwsh
def test_the_report_names_overlap_and_a_grid_without_transform(tmp_path: Path) -> None:
    over = json.loads((FIXTURES / 'import' / 'overlap.json').read_text(encoding='utf-8'))['ships'][0]
    kept = ship('Kept', None, [grid('a', [2, 2, 1], [0, 0, 0], transform=False)], sid=2)
    r = run(tmp_path, catalog([over, kept]), ships={'overlap_ship': FIXTURES / 'import' / 'ships' / 'overlap_ship.json'})
    assert r.rc == 1
    assert r.by_id['overlap_ship']['status'] == 'handcheck'
    assert 'grids overlap' in r.by_id['overlap_ship']['detail']
    assert r.by_id['kept']['status'] == 'kept'


@needs_pwsh
def test_a_ship_file_not_in_the_catalog_is_reported_absent(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Known', 'TEST_Known', [grid('a', [2, 2, 1], [0, 0, 0])])]), {'TEST_Known': 'test-known'},
            ships={'overlap_ship': FIXTURES / 'import' / 'ships' / 'overlap_ship.json'})
    assert r.by_id['overlap_ship']['status'] == 'absent'


# Grid order (SD2): the import compares the catalog's grids with the last release's orderKeys (-PreviousOrder) and does not
# write a ship whose same grids come in another order - saved plans name racks by id (app V1).
TWO = [grid('a', [2, 2, 1], [0, 0, 0]), grid('b', [2, 2, 2], [3, 0, 0])]
KEYS = ['2x2x1@0.0,0.0,0.0', '2x2x2@3.0,0.0,0.0']


def order_run(tmp: Path, grids: list[dict], previous_order: dict | None) -> importer.ImportResult:
    folder = tmp / 'ships'
    folder.mkdir(exist_ok=True)
    order = write_json(tmp / 'order.json', previous_order) if previous_order is not None else None
    return importer.run_import(write_json(tmp / 'catalog.json', catalog([ship('Known', 'TEST_Known', grids)])), folder,
                               write_json(tmp / 'outlines.json', OUTLINES), tmp / 'map.csv', tmp / 'report.json',
                               {'TEST_Known': 'test-known'}, create=True, previous_order=order)


@needs_pwsh
def test_the_report_names_the_grid_order(tmp_path: Path) -> None:
    assert order_run(tmp_path, TWO, None).by_id['known']['orderKeys'] == KEYS


@needs_pwsh
def test_the_same_grids_in_another_order_stop_and_leave_the_file(tmp_path: Path) -> None:
    order_run(tmp_path, TWO, None)
    before = (tmp_path / 'ships' / 'known.json').read_bytes()
    r = order_run(tmp_path, TWO[::-1], {'known': KEYS})
    assert r.by_id['known']['status'] == 'order', r.output
    assert (tmp_path / 'ships' / 'known.json').read_bytes() == before
    assert [(f.rule, f.stop) for f in rules.import_findings(r.entries, {})] == [('order', True)]


@needs_pwsh
def test_the_same_order_passes_quietly(tmp_path: Path) -> None:
    order_run(tmp_path, TWO, None)
    r = order_run(tmp_path, TWO, {'known': KEYS})
    assert (r.rc, r.by_id['known']['status']) == (0, 'same'), r.output
    assert rules.import_findings(r.entries, {}) == []


# SD-B (SD15): the slug folds marks ("Hyūn" -> hyun), two catalog records of one ship become one file, the report names
# the catalog name of every entry (verify joins the id map by it).
@needs_pwsh
def test_a_name_with_marks_gives_the_folded_id_and_the_report_names_it(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Hyūn', 'TEST_Known', [grid('a', [2, 2, 1], [0, 0, 0])])]), {'TEST_Known': 'test-known'})
    assert sorted(q.name for q in (tmp_path / 'ships').iterdir()) == ['hyun.json'], r.output
    assert (r.by_id['hyun']['status'], r.by_id['hyun']['name']) == ('created', 'Hyūn')


ONE = [grid('a', [2, 2, 1], [0, 0, 0])]


@needs_pwsh
def test_two_records_of_one_ship_with_equal_racks_give_one_file_with_the_marked_name(tmp_path: Path) -> None:
    r = run(tmp_path, catalog([ship('Hyun', 'TEST_Known', ONE, sid=1), ship('Hyūn', 'TEST_Known', ONE, sid=2)]),
            {'TEST_Known': 'test-known'})
    assert sorted(q.name for q in (tmp_path / 'ships').iterdir()) == ['hyun.json'], r.output
    assert json.loads((tmp_path / 'ships' / 'hyun.json').read_text(encoding='utf-8'))['name'] == 'TEST Hyūn'
    assert sorted((e['id'], e['status'], e['name']) for e in r.entries) == [('hyun', 'created', 'Hyūn'), ('hyun', 'duplicate', 'Hyun')]
    assert [(f.rule, f.stop) for f in rules.import_findings(r.entries, {})] == [('duplicate', False)]


@pytest.mark.parametrize('other', [
    ship('Hyūn', 'TEST_Known', [grid('a', [2, 2, 2], [0, 0, 0])], sid=2),        # other racks
    ship('Hyūn', 'TEST_Other', ONE, sid=2),                                      # other className, so other modelKey
])
@needs_pwsh
def test_two_records_on_one_id_that_differ_stop_and_write_nothing(tmp_path: Path, other: dict) -> None:
    r = run(tmp_path, catalog([ship('Hyun', 'TEST_Known', ONE, sid=1), other]), {'TEST_Known': 'test-known', 'TEST_Other': 'test-fresh'})
    assert not (tmp_path / 'ships' / 'hyun.json').exists(), r.output
    assert [(e['id'], e['status']) for e in r.entries] == [('hyun', 'handcheck')]
    assert [(f.rule, f.stop) for f in rules.import_findings(r.entries, {})] == [('handcheck', True)]


@needs_pwsh
def test_the_slug_rule_against_the_pin_moves_hy_n_only(tmp_path: Path) -> None:
    """Every ship file of ships-2026.12 (110): the catalog name is the file's name without the maker's code (the old rule
    gives every file id from it). Exactly one id moves, hy_n -> hyun; hyun stays. Any other move turns this red, and the
    plan says: fix the slugs with an id map instead of a new rule (SD-B approval)."""
    pin = json.loads((FIXTURES / 'pin-ships-2026.12.json').read_text(encoding='utf-8'))['ships']
    assert len(pin) == 110
    names = {sid: name.split(' ', 1)[1] for sid, name in pin.items()}
    got = importer.ship_ids(write_json(tmp_path / 'catalog.json', catalog([ship(n, None, []) for n in names.values()])),
                            tmp_path / 'ids.json')
    assert {sid: got[names[sid]] for sid in pin if got[names[sid]] != sid} == {'hy_n': 'hyun'}
    assert got[names['hyun']] == 'hyun'
