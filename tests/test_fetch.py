"""fetch: catalog from saved or live answers (one API call), model URLs from the page, models by SHA into the cache.
No network here: the model GET is injected."""
import hashlib
import json
from pathlib import Path

import pytest

from conftest import catalog, grid, ship, write_json
from shipdata import fetch

BODY = b'glTF model bytes'
H12 = hashlib.sha256(BODY).hexdigest()[:12]
BASE = 'https://example.supabase.co/storage/v1/object/public/ship-models/'
PAGE = ('0:junk\n1:{"props":{"ships":[{"id":1,"name":"Alpha [A]","modelUrl":"' + BASE + 'TEST_A-' + H12 + '.glb",'
        '"note":"a ] bracket and a \\" quote"},{"id":7,"name":"Gamma","modelUrl":"' + BASE + 'TEST_G-ba9876543210.glb"}]}}\n')
API = catalog([ship('Alpha', 'TEST_A', [grid('a', [2, 2, 1], [0, 0, 0])]),
               ship('Beta', None, [grid('b', [2, 2, 1], [0, 0, 0])], sid=2)])
# The answer before 10 Dec 2026: id a number, no rsiId (saved answers of older runs).
OLD_API = dict(API, ships=[dict({k: v for k, v in s.items() if k != 'rsiId'}, id=n) for n, s in enumerate(API['ships'], 1)])


def test_the_ships_array_is_cut_by_counting_brackets_outside_strings() -> None:
    ships = json.loads(fetch.ships_array_text(PAGE))
    assert [s['id'] for s in ships] == [1, 7]
    assert ships[0]['note'] == 'a ] bracket and a " quote'


def test_a_page_without_ships_array_is_a_clear_error() -> None:
    with pytest.raises(fetch.SourceError, match='page format changed'):
        fetch.ships_array_text('0:{"props":{}}')


def test_the_catalog_joins_model_urls_by_class_name() -> None:
    cat, notes = fetch.join(API, json.loads(fetch.ships_array_text(PAGE)))
    alpha, beta = cat['ships']
    assert alpha['modelUrl'] == f'{BASE}TEST_A-{H12}.glb'
    assert 'modelUrl' not in beta
    assert (cat['gameBuild'], cat['updatedAt']) == (API['gameBuild'], API['updatedAt'])
    assert any('TEST_G' in n for n in notes)            # a model on the page without an API ship is named


@pytest.mark.parametrize('broken, message', [
    ({'gameBuild': 'latest'}, 'gameBuild'),
    ({'updatedAt': ''}, 'updatedAt'),
    ({'ships': []}, 'no ships'),
])
def test_an_api_answer_out_of_format_stops_before_anything_is_written(broken: dict, message: str) -> None:
    with pytest.raises(fetch.SourceError, match=message):
        fetch.check_api(dict(API, **broken))


def test_a_transform_without_twelve_values_stops() -> None:
    bad = catalog([ship('Alpha', 'TEST_A', [dict(grid('a', [2, 2, 1], [0, 0, 0]), transform=[1, 0, 0])])])
    with pytest.raises(fetch.SourceError, match='12 values'):
        fetch.check_api(bad)


def test_saved_answers_read_the_page_as_stream_or_as_array(tmp_path: Path) -> None:
    write_json(tmp_path / 'a' / 'api.json', API)
    (tmp_path / 'a' / 'page.txt').write_text(PAGE, encoding='utf-8')
    write_json(tmp_path / 'b' / 'api.json', API)
    (tmp_path / 'b' / 'page-ships.json').write_text(fetch.ships_array_text(PAGE), encoding='utf-8')
    assert fetch.load_saved(tmp_path / 'a')[1] == fetch.load_saved(tmp_path / 'b')[1]


def test_no_api_key_is_a_clear_error_without_a_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('MOTHERLODE_API_KEY', raising=False)
    with pytest.raises(fetch.SourceError, match='MOTHERLODE_API_KEY'):
        fetch.api_key()


def models(tmp_path: Path, answers: dict[str, tuple[int, bytes]]) -> tuple[dict, list[str]]:
    asked: list[str] = []

    def get(url: str) -> tuple[int, bytes]:
        asked.append(url)
        return answers[url.rsplit('/', 1)[-1]]

    cat, _ = fetch.join(catalog([ship('Alpha', 'TEST_A', [grid('a', [2, 2, 1], [0, 0, 0])]),
                                 ship('Gone', 'TEST_G', [grid('b', [2, 2, 1], [0, 0, 0])], sid=7)]),
                        json.loads(fetch.ships_array_text(PAGE)))
    return fetch.fetch_models(cat, tmp_path / 'models', get, pause=0), asked


def test_a_model_answering_404_is_unavailable_and_the_others_still_load(tmp_path: Path) -> None:
    got, asked = models(tmp_path, {f'TEST_A-{H12}.glb': (200, BODY), 'TEST_G-ba9876543210.glb': (404, b'')})
    assert got['TEST_A']['status'] == 'fetched'
    assert (got['TEST_G']['status'], got['TEST_G']['http'], got['TEST_G']['reason']) == ('unavailable', 404, 'HTTP 404')
    assert len(asked) == 2
    assert (tmp_path / 'models' / f'TEST_A-{H12}.glb').read_bytes() == BODY


def test_a_model_whose_bytes_do_not_match_its_hash_is_unavailable(tmp_path: Path) -> None:
    got, _ = models(tmp_path, {f'TEST_A-{H12}.glb': (200, b'something else'), 'TEST_G-ba9876543210.glb': (404, b'')})
    assert got['TEST_A']['status'] == 'unavailable'
    assert not (tmp_path / 'models' / f'TEST_A-{H12}.glb').exists()


def test_a_cached_model_is_not_asked_again(tmp_path: Path) -> None:
    (tmp_path / 'models').mkdir()
    (tmp_path / 'models' / f'TEST_A-{H12}.glb').write_bytes(BODY)
    got, asked = models(tmp_path, {'TEST_G-ba9876543210.glb': (404, b'')})
    assert got['TEST_A']['status'] == 'cached'
    assert [a.rsplit('/', 1)[-1] for a in asked] == ['TEST_G-ba9876543210.glb']


def test_fetch_never_deletes_an_older_model_of_the_same_class(tmp_path: Path) -> None:
    """Rule 'double model' (condition B): the old hash stays until release has published the new hologram."""
    (tmp_path / 'models').mkdir()
    old = tmp_path / 'models' / 'TEST_A-000000000000.glb'
    old.write_bytes(b'old')
    models(tmp_path, {f'TEST_A-{H12}.glb': (200, BODY), 'TEST_G-ba9876543210.glb': (404, b'')})
    assert old.exists()


def test_prune_keeps_the_current_hash_and_removes_older_ones_of_that_class(tmp_path: Path) -> None:
    d = tmp_path / 'models'
    d.mkdir()
    for name in ('TEST_A-000000000000.glb', f'TEST_A-{H12}.glb', 'TEST_B-111111111111.glb'):
        (d / name).write_bytes(b'x')
    removed = fetch.prune_models(d, {f'TEST_A-{H12}.glb', 'TEST_B-111111111111.glb'})
    assert removed == ['TEST_A-000000000000.glb']
    assert sorted(p.name for p in d.iterdir()) == sorted([f'TEST_A-{H12}.glb', 'TEST_B-111111111111.glb'])


# SD-B step 2: the API's id fields are named by a report from the runner (no local key, SD-A K2) - names, JSON types and
# counts only, never a value (A17), and how the API's ids agree with the page's `id` and `guid` (joined by className).
G1, G2 = '153f546b-0000-4000-8000-000000000001', '99000000-1234-4321-8765-000000000002'


def page_ship(cls: str, rsi: int, guid: str) -> dict:
    return {'id': rsi, 'guid': guid, 'className': cls, 'name': cls, 'modelUrl': f'{BASE}{cls}-{H12}.glb'}


def test_the_id_report_names_fields_types_and_guid_counts_without_values() -> None:
    api = catalog([dict(ship('Alpha', 'TEST_A', []), id=G1, rsiId=330), dict(ship('Beta', 'TEST_B', []), id=G2, rsiId=7)])
    page = [page_ship('TEST_A', 330, G1), page_ship('TEST_B', 8, G2)]
    r = fetch.id_report(api, page)
    assert r['ships'] == 2 and r['joined'] == 2
    assert r['fields']['id'] == {'str': 2} and r['fields']['rsiId'] == {'int': 2} and r['fields']['className'] == {'str': 2}
    assert r['guidFormat'] == {'id': 2}
    assert r['agree'] == {'apiIdIsPageGuid': 2, 'apiRsiIdIsPageId': 1}
    text = json.dumps(r)
    assert G1 not in text and G2 not in text and 'Alpha' not in text and '330' not in text


def test_the_id_report_of_the_old_answer_has_no_rsi_id_and_no_guid() -> None:
    """Before 10 Dec the API's id was a number; the report says so instead of guessing (fields left out, counts 0)."""
    r = fetch.id_report(OLD_API, [page_ship('TEST_A', 1, G1)])
    assert r['fields']['id'] == {'int': 2} and 'rsiId' not in r['fields']
    assert r['fields']['className'] == {'str': 1, 'null': 1}
    assert r['guidFormat'] == {} and r['joined'] == 1
    assert r['agree'] == {'apiIdIsPageGuid': 0, 'apiRsiIdIsPageId': 0}


def test_a_guid_of_digits_only_counts_as_a_guid_and_a_number_never_does() -> None:
    digits = '12345678-1234-1234-1234-123456789012'
    api = catalog([dict(ship('Alpha', 'TEST_A', []), id=digits), dict(ship('Beta', 'TEST_B', []), id=12345678)])
    r = fetch.id_report(api, [])
    assert r['fields']['id'] == {'str': 1, 'int': 1} and r['guidFormat'] == {'id': 1}


def test_the_catalog_carries_the_ids_of_the_api() -> None:
    """Run 48818099320: id is the GUID, rsiId the RSI id; the catalog name goes with them (SD15, id map)."""
    api = catalog([dict(ship('Alpha', 'TEST_A', []), id=G1, rsiId=330), dict(ship('Beta', 'TEST_B', []), id=G2, rsiId=None)])
    cat, _ = fetch.join(api, [])
    assert [s['ids'] for s in cat['ships']] == [{'guid': G1, 'rsiId': 330, 'name': 'Alpha'},
                                                {'guid': G2, 'rsiId': None, 'name': 'Beta'}]


def test_an_old_answer_takes_the_guid_of_the_page_and_leaves_rsi_id_empty() -> None:
    """Saved answers from before 10 Dec: id is a number. The page's guid is taken, its id never as rsiId (not guessed)."""
    cat, _ = fetch.join(OLD_API, [page_ship('TEST_A', 330, G1)])
    assert [s['ids'] for s in cat['ships']] == [{'guid': G1, 'rsiId': None, 'name': 'Alpha'},
                                                {'guid': None, 'rsiId': None, 'name': 'Beta'}]


def test_a_guid_stays_a_string_and_a_number_is_never_a_guid() -> None:
    digits = '12345678-1234-1234-1234-123456789012'
    cat, _ = fetch.join(catalog([dict(ship('Alpha', 'TEST_A', []), id=digits), dict(ship('Beta', 'TEST_B', []), id=12345678)]), [])
    assert [s['ids']['guid'] for s in cat['ships']] == [digits, None]
    assert isinstance(cat['ships'][0]['ids']['guid'], str)


def test_fetch_writes_the_id_report_into_fetch_json(tmp_path: Path) -> None:
    from shipdata import stages
    from shipdata.log import Reporter
    saved = tmp_path / 'saved'
    write_json(saved / 'api.json', catalog([dict(ship('Alpha', 'TEST_A', [grid('a', [2, 2, 1], [0, 0, 0])]), id=G1, rsiId=330)]))
    write_json(saved / 'page-ships.json', [page_ship('TEST_A', 330, G1)])
    p = stages.Paths(tmp_path / 'root')
    assert stages.fetch_stage(p, Reporter(p.out), saved, catalog_only=True) == 0
    info = json.loads((p.work / 'fetch.json').read_text(encoding='utf-8'))
    assert info['apiFields']['guidFormat'] == {'id': 1}
    assert info['apiFields']['agree'] == {'apiIdIsPageGuid': 1, 'apiRsiIdIsPageId': 1}
