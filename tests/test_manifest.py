"""manifest.json of a data release (draft format, docs/manifest-format.md): written from a staged release folder, read
back with its boundary checks, every file hash checked."""
import json
from pathlib import Path

import pytest

from shipdata import manifest

SHIP = {'schemaVersion': 6, 'id': 'alpha', 'modelKey': 'test-alpha', 'source': 'cryon.rocks (Motherlode) 4.10.3-LIVE.1, 2026-11-12',
        'totalScu': 4, 'racks': [{'id': 'rack-0', 'capacityScu': 4}]}
HOLO = {'test-alpha': {'model': 'TEST_A', 'rawSha256': 'a' * 64, 'budget': 20000, 'triangles': 100, 'edges': [1, 2, 3],
                       'passed': True, 'fails': [], 'metrics': {}}}


def stage(tmp: Path, with_holo: bool = True) -> Path:
    s = tmp / 'stage'
    (s / 'ships').mkdir(parents=True)
    (s / 'ships' / 'alpha.json').write_text(json.dumps(SHIP), encoding='utf-8')
    (s / 'outlines.json').write_text('{"schemaVersion":1,"ships":[]}', encoding='utf-8')
    if with_holo:
        (s / 'test-alpha.holo').write_bytes(b'SCH2 bytes')        # flat, as the asset (SD4)
    return s


def build(s: Path, holo: dict | None) -> dict:
    return manifest.build(s, data_version='ships-2026.11', generated_at='2026-11-17T00:00:00Z',
                          motherlode={'gameBuild': '4.10.3-LIVE.1', 'updatedAt': '2026-11-12'}, app_tag='v0.5.1',
                          pipeline_commit='abc1234', tools={'python': '3.14.5'}, holo_ships=holo,
                          ships={'alpha': {'missingSince': None, 'follows': None, 'orderKeys': ['2x2x1@0.0,0.0,0.0']}})


def test_the_manifest_hashes_every_file_and_checks_clean(tmp_path: Path) -> None:
    s = stage(tmp_path)
    m = build(s, HOLO)
    assert sorted(m['files']) == ['outlines.json', 'ships/alpha.json']
    assert m['holo']['ships']['test-alpha']['bytes'] == len(b'SCH2 bytes')
    assert m['holo']['ships']['test-alpha']['file'] == 'test-alpha.holo'
    assert m['assets'] == {'ships': 'ships.zip'}
    assert m['ships']['alpha']['modelKey'] == 'test-alpha' and len(m['ships']['alpha']['racksSha256']) == 64
    assert manifest.check(s, m) == []


IDS = {'guid': '153f546b-0000-4000-8000-000000000001', 'rsiId': 330, 'name': 'Alpha'}


def test_the_id_map_goes_into_the_ships_section_and_reads_back(tmp_path: Path) -> None:
    """SD15, addendum to SD2: ships.<id>.ids = {guid, rsiId, name} | null - never in the ship files (the app's ShipDto
    disallows unknown fields; its manifest reader skips them and reads no ships section)."""
    s = stage(tmp_path)
    m = manifest.build(s, data_version='ships-2026.12.1', generated_at='2026-12-11T00:00:00Z',
                       motherlode={'gameBuild': '4.10.3-LIVE.1', 'updatedAt': '2026-11-12'}, app_tag='v0.5.1',
                       pipeline_commit='abc1234', tools={}, holo_ships=HOLO,
                       ships={'alpha': {'missingSince': None, 'follows': None, 'orderKeys': None, 'ids': IDS}})
    assert m['ships']['alpha']['ids'] == IDS
    assert 'guid' not in (s / 'ships' / 'alpha.json').read_text(encoding='utf-8')
    manifest.write(tmp_path / 'manifest.json', m)
    assert manifest.read(tmp_path / 'manifest.json')['ships']['alpha']['ids'] == IDS


def test_a_manifest_without_ids_stays_readable_and_builds_null(tmp_path: Path) -> None:
    s = stage(tmp_path)
    m = build(s, HOLO)
    assert m['ships']['alpha']['ids'] is None
    del m['ships']['alpha']['ids']                     # every release before SD-B
    manifest.write(tmp_path / 'manifest.json', m)
    assert 'ids' not in manifest.read(tmp_path / 'manifest.json')['ships']['alpha']


@pytest.mark.parametrize('bad', [dict(IDS, guid=153), dict(IDS, rsiId='330'), dict(IDS, rsiId=True), 'x', dict(IDS, name=1)])
def test_ids_out_of_format_are_refused(tmp_path: Path, bad: object) -> None:
    m = build(stage(tmp_path), HOLO)
    m['ships']['alpha']['ids'] = bad
    manifest.write(tmp_path / 'manifest.json', m)
    with pytest.raises(manifest.ManifestError, match='ids'):
        manifest.read(tmp_path / 'manifest.json')


def test_a_changed_file_is_a_problem(tmp_path: Path) -> None:
    s = stage(tmp_path)
    m = build(s, HOLO)
    (s / 'ships' / 'alpha.json').write_text('{}', encoding='utf-8')
    assert manifest.check(s, m) == ['ships/alpha.json: SHA-256 differs from the manifest']


def test_holo_null_is_the_kill_switch(tmp_path: Path) -> None:
    s = stage(tmp_path, with_holo=False)
    m = build(s, None)
    assert m['holo'] is None and manifest.check(s, m) == []


def test_a_holo_file_without_entry_is_a_problem(tmp_path: Path) -> None:
    s = stage(tmp_path)
    with pytest.raises(manifest.ManifestError, match='test-alpha'):
        build(s, {})


def test_reading_checks_the_required_fields(tmp_path: Path) -> None:
    s = stage(tmp_path)
    m = build(s, HOLO)
    manifest.write(s / 'manifest.json', m)
    assert manifest.read(s / 'manifest.json') == m
    del m['ships']
    (s / 'manifest.json').write_text(json.dumps(m), encoding='utf-8')
    with pytest.raises(manifest.ManifestError, match='ships'):
        manifest.read(s / 'manifest.json')
    m = build(s, HOLO)
    del m['assets']
    (s / 'manifest.json').write_text(json.dumps(m), encoding='utf-8')
    with pytest.raises(manifest.ManifestError, match='assets'):
        manifest.read(s / 'manifest.json')


def test_a_hologram_entry_without_fails_is_turned_down(tmp_path: Path) -> None:
    """F1: the judge's case 5 compares with the last release's fails; an entry without them cannot be judged."""
    s = stage(tmp_path)
    m = build(s, HOLO)
    del m['holo']['ships']['test-alpha']['fails']
    manifest.write(s / 'manifest.json', m)
    with pytest.raises(manifest.ManifestError, match='without fails: test-alpha'):
        manifest.read(s / 'manifest.json')


def test_order_keys_are_written_and_checked_on_reading(tmp_path: Path) -> None:
    s = stage(tmp_path)
    m = build(s, HOLO)
    assert m['ships']['alpha']['orderKeys'] == ['2x2x1@0.0,0.0,0.0']
    m['ships']['alpha']['orderKeys'] = None                     # null: order not compared
    manifest.write(s / 'manifest.json', m)
    assert manifest.read(s / 'manifest.json')['ships']['alpha']['orderKeys'] is None
    m['ships']['alpha']['orderKeys'] = '2x2x1@0.0,0.0,0.0'      # a string, not a list
    manifest.write(s / 'manifest.json', m)
    with pytest.raises(manifest.ManifestError, match='orderKeys: alpha'):
        manifest.read(s / 'manifest.json')
