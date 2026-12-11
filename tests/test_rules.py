"""The rules of CLAUDE.md as code (verify). Each one was red once before rules.py had it (TASKS.md, T12.1 findings)."""
from shipdata import rules

TODAY = '2026-11-17'


def entry(key: str, racks: str, missing: str | None = None) -> dict:
    return {'source': 's', 'modelKey': key, 'racksSha256': racks, 'missingSince': missing}


PREV = {'mole': entry('argo-mole', 'r1'), 'mole_carbon_edition': entry('argo-mole', 'r1'),
        'carrack': entry('anvl-carrack', 'r2'), 'carrack_w_c8x': entry('anvl-carrack', 'r9'),
        'cyclone': entry('tmbl-cyclone', 'r3', '2026-11-16'), 'lonely': entry('test-lonely', 'r4')}


def test_a_gone_variant_with_hash_equal_racks_follows_its_base() -> None:
    out = rules.missing(['mole_carbon_edition'], PREV, present={'mole', 'carrack'}, today=TODAY)
    assert out.follows == {'mole_carbon_edition': 'mole'}
    assert out.missing_since == {}


def test_a_gone_variant_with_other_racks_gets_missing_since() -> None:
    out = rules.missing(['carrack_w_c8x'], PREV, present={'mole', 'carrack'}, today=TODAY)
    assert out.follows == {}
    assert out.missing_since == {'carrack_w_c8x': TODAY}
    assert out.newly_without_base == ['carrack_w_c8x']


def test_a_variant_whose_base_is_gone_too_gets_missing_since() -> None:
    out = rules.missing(['mole_carbon_edition', 'mole'], PREV, present={'carrack'}, today=TODAY)
    assert out.missing_since == {'mole_carbon_edition': TODAY, 'mole': TODAY}


def test_missing_since_stays_from_the_run_that_first_missed_the_ship() -> None:
    out = rules.missing(['cyclone'], PREV, present=set(), today=TODAY)
    assert out.missing_since == {'cyclone': '2026-11-16'}
    assert out.newly_without_base == []


def test_every_ship_newly_gone_without_base_stops_the_run() -> None:
    """SD15 (replaces the threshold > 3 of SD6): one ship gone without a base is enough for the PR path; no silent
    publish of a rename as one new and one gone ship (SD-A finding 5)."""
    assert rules.gone_without_base([]) == []
    found = rules.gone_without_base(['lonely'])
    assert [(f.rule, f.id, f.stop) for f in found] == [('gone', 'lonely', True)]


# SD15: key across runs = modelKey + name key (NFD without Mn, no white space, upper case, as app D137).
def test_the_name_key_folds_marks_white_space_and_case_but_no_punctuation() -> None:
    assert rules.name_key('GAMA Hyūn') == rules.name_key('gama  hyun') == 'GAMAHYUN'
    assert rules.name_key('MISC Hull-A') != rules.name_key('MISC Hull A')       # known edge (H3): punctuation stays


def files(**ships: tuple[str, str]) -> dict[str, dict]:
    """id -> modelKey and name of the ship files in the stage."""
    return {sid: {'modelKey': key, 'name': name} for sid, (key, name) in ships.items()}


STAGE = files(hyun=('gama-hyun', 'GAMA Hyun'), hy_n=('gama-hyun', 'GAMA Hyūn'), carrack=('anvl-carrack', 'ANVL Carrack'),
              carrack_w_c8x=('anvl-carrack', 'ANVL Carrack w/C8X'), carrack_expedition=('anvl-carrack', 'ANVL Carrack Expedition'),
              carrack_expedition_w_c8x=('anvl-carrack', 'ANVL Carrack Expedition w/C8X'), lonely=('test-lonely', 'TEST Lonely'))


def test_a_slug_that_now_falls_on_an_existing_file_is_merged_not_missing_nor_a_variant() -> None:
    """K3 (SD-A): Hyūn now gives hyun; hy_n is newly gone, same modelKey and name key as hyun -> merged, its file goes."""
    out = rules.merges(['hy_n'], STAGE, created=set())
    assert (out.merged, out.renamed) == ({'hy_n': 'hyun'}, {})


def test_variants_of_one_model_are_never_merged() -> None:
    out = rules.merges(['carrack_w_c8x'], STAGE, created=set())
    assert (out.merged, out.renamed) == ({}, {})


def test_a_new_ship_of_the_model_of_a_gone_one_with_another_name_is_a_rename() -> None:
    stage = dict(STAGE, lonely_mk_ii={'modelKey': 'test-lonely', 'name': 'TEST Lonely Mk II'})
    out = rules.merges(['lonely'], stage, created={'lonely_mk_ii'})
    assert (out.merged, out.renamed) == ({}, {'lonely': 'lonely_mk_ii'})
    assert [(f.rule, f.id, f.stop) for f in rules.rename_findings(out.renamed)] == [('rename', 'lonely', True)]


def ids(guid: str | None, name: str = 'Alpha', rsi: int | None = 1) -> dict:
    return {'guid': guid, 'rsiId': rsi, 'name': name}


G = ['00000000-0000-4000-8000-00000000000' + str(i) for i in range(4)]


def test_the_same_slug_with_another_name_than_the_last_release_is_a_rename() -> None:
    prev = {'idris_m': dict(entry('aegs-idris', 'r1'), ids=ids(G[0], 'Idris-M'))}
    assert rules.name_changes(prev, {'idris_m': 'Idris M'}) == {'idris_m': ('Idris-M', 'Idris M')}
    assert [(f.rule, f.stop) for f in rules.name_change_findings({'idris_m': ('Idris-M', 'Idris M')})] == [('rename', True)]


def test_no_name_in_the_last_release_is_no_name_change() -> None:
    """The first run after SD-B: the last release has no ids, so no name is compared (condition C for ids)."""
    assert rules.name_changes({'alpha': entry('test-alpha', 'r1')}, {'alpha': 'Alpha'}) == {}
    assert rules.name_changes({'alpha': dict(entry('test-alpha', 'r1'), ids=None)}, {'alpha': 'Alpha'}) == {}


def test_every_id_changed_passes_with_one_notice_per_ship() -> None:
    prev = {'a': dict(entry('k-a', 'r1'), ids=ids(G[0])), 'b': dict(entry('k-b', 'r2'), ids=ids(G[1], 'Beta'))}
    found = rules.id_findings(prev, {'a': ids(G[2]), 'b': ids(G[3], 'Beta')})
    assert [(f.rule, f.id, f.stop) for f in found] == [('ids', 'a', False), ('ids', 'b', False)]
    assert 'changed' in found[0].detail


def test_the_first_run_records_every_id_with_a_notice() -> None:
    prev = {'a': entry('k-a', 'r1'), 'b': dict(entry('k-b', 'r2'), ids=None)}
    found = rules.id_findings(prev, {'a': ids(G[0]), 'b': ids(G[1], 'Beta')})
    assert [(f.id, f.stop) for f in found] == [('a', False), ('b', False)]
    assert all('recorded' in f.detail for f in found)


def test_the_same_id_says_nothing_and_a_ship_without_guid_stops() -> None:
    prev = {'a': dict(entry('k-a', 'r1'), ids=ids(G[0]))}
    assert rules.id_findings(prev, {'a': ids(G[0])}) == []
    assert [(f.rule, f.id, f.stop) for f in rules.id_findings(prev, {'a': ids(None)})] == [('ids', 'a', True)]


def test_a_missing_rsi_id_is_no_stop() -> None:
    """Two ships of the live catalog have rsiId null (run 48818099320): left empty, not guessed."""
    prev = {'a': dict(entry('k-a', 'r1'), ids=ids(G[0]))}
    assert rules.id_findings(prev, {'a': ids(G[0], rsi=None)}) == []


def test_a_ship_back_in_the_catalog_is_named_with_what_it_was() -> None:
    """SD6 "back": missingSince or follows in the last manifest, in the catalog again -> both are cleared."""
    prev = {'f7c': dict(entry('anvl-f7c', 'r5', '2026-11-16'), follows=None),
            'mole_carbon_edition': dict(entry('argo-mole', 'r1'), follows='mole'),
            'mole': dict(entry('argo-mole', 'r1'), follows=None), 'cyclone': dict(PREV['cyclone'], follows=None)}
    assert rules.back(prev, present={'f7c', 'mole_carbon_edition', 'mole'}) == {
        'f7c': 'missing since 2026-11-16', 'mole_carbon_edition': 'followed mole'}


def import_entry(sid: str, status: str, detail: str = '', anchors_kept: bool = False) -> dict:
    return {'id': sid, 'status': status, 'detail': detail, 'className': 'X', 'modelKey': 'x', 'anchorsKept': anchors_kept}


def test_overlapping_grids_stop_the_run() -> None:
    found = rules.import_findings([import_entry('overlap_ship', 'handcheck', 'grids overlap: rack-0/rack-1')], overrides={})
    assert [(f.rule, f.stop) for f in found] == [('overlap', True)]


def test_another_hand_check_stops_too() -> None:
    found = rules.import_findings([import_entry('x', 'handcheck', 'rack set differs: 2 racks, 3 grids of 1x2x2 cells')], {})
    assert [(f.rule, f.stop) for f in found] == [('handcheck', True)]


def test_grids_in_another_order_stop() -> None:
    assert [f.stop for f in rules.import_findings([import_entry('x', 'order')], {})] == [True]


def test_a_grid_without_transform_with_an_override_is_a_hint() -> None:
    found = rules.import_findings([import_entry('135c', 'kept')], {'135c': {'id': '135c', 'reason': 'r', 'date': 'd'}})
    assert [(f.rule, f.stop) for f in found] == [('no-transform', False)]


def test_a_grid_without_transform_without_an_override_stops_and_proposes_the_entry() -> None:
    found = rules.import_findings([import_entry('135c', 'kept', 'a grid without transform')], {})
    assert [(f.rule, f.stop) for f in found] == [('no-transform', True)]
    assert found[0].proposal == {'id': '135c', 'reason': 'a grid without transform in the catalog: the ship stays as it is',
                                 'date': None}


def test_anchors_left_unset_stop() -> None:
    assert [f.stop for f in rules.import_findings([import_entry('x', 'same', anchors_kept=True)], {})] == [True]


def test_a_catalog_duplicate_merged_into_one_file_is_a_notice() -> None:
    found = rules.import_findings([import_entry('hyun', 'duplicate', "same ship as 'Hyūn'")], {})
    assert [(f.rule, f.id, f.stop) for f in found] == [('duplicate', 'hyun', False)]


# Judge (SD5, replaces P9): a turn for the worse is a metric, not a flag. Each fixture lets exactly one case fire (lesson
# of T12.1: a second check catching the same case keeps a broken rule green). The tests read the finding's fields (E1).
A, B = 'TEST_A', 'TEST_B'


def built(passed: bool, h: float, fails: list[str], triangles: int = 30000, budget: int = 40000) -> dict:
    """PP.json of a newly built hologram: the judge's numbers at the top level."""
    return {'passed': passed, 'fails': fails, 'triangles': triangles, 'budget': budget,
            'topHausdorff': h, 'sideHausdorff': 0.001, 'frontHausdorff': 0.001}


def published(model: str, passed: bool, h: float, fails: list[str]) -> dict:
    """holo.ships.<slug> of the last manifest."""
    return {'model': model, 'passed': passed, 'fails': fails, 'triangles': 30000, 'budget': 40000,
            'metrics': {'topHausdorff': h, 'sideHausdorff': 0.001, 'frontHausdorff': 0.001}}


def test_judge_case_1_passed_turns_false() -> None:
    f = rules.judge('test-a', built(False, 0.0055, ['hausdorff']), published(A, True, 0.0040, []), A)
    assert f is not None and f.stop and f.data['cases'] == [1]
    assert f.data['passed'] == {'old': True, 'new': False}


def test_judge_case_2_above_110_percent_of_the_budget() -> None:
    f = rules.judge('test-a', built(True, 0.001, [], triangles=22001, budget=20000), published(A, True, 0.001, []), A)
    assert f is not None and f.stop and f.data['cases'] == [2]


def test_judge_case_3_hausdorff_worse_by_more_than_the_tolerance() -> None:
    f = rules.judge('test-a', built(False, 0.0150, ['hausdorff']), published(A, False, 0.0124, ['hausdorff']), A)
    assert f is not None and f.stop and f.data['cases'] == [3]
    assert f.data['hausdorff'] == {'old': 0.0124, 'new': 0.0150, 'delta': 0.0026, 'tolerance': rules.HAUSDORFF_TOLERANCE}


def test_judge_case_3_within_the_tolerance_is_a_note() -> None:
    f = rules.judge('test-a', built(False, 0.0148, ['hausdorff']), published(A, False, 0.0124, ['hausdorff']), A)
    assert f is not None and not f.stop and f.data['cases'] == []


def test_judge_case_4_a_new_ship_stops_even_when_it_passes() -> None:
    f = rules.judge('test-a', built(True, 0.001, []), None, A)
    assert f is not None and f.stop and f.data['cases'] == [4]


def test_judge_case_4_a_change_of_source_stops_even_when_it_passes() -> None:
    f = rules.judge('anvl-f7c', built(True, 0.001, []), published('fleetyards (holo-v1)', True, 0.0, []), A)
    assert f is not None and f.stop and f.data['cases'] == [4]
    assert f.data['model'] == {'old': 'fleetyards (holo-v1)', 'new': A}


def test_judge_case_5_one_more_metric_failed() -> None:
    f = rules.judge('test-a', built(False, 0.0129, ['hausdorff', 'iou']), published(A, False, 0.0124, ['hausdorff']), A)
    assert f is not None and f.stop and f.data['cases'] == [5]
    assert f.data['fails'] == {'old': ['hausdorff'], 'new': ['hausdorff', 'iou']}


def test_judge_otherwise_a_note_also_for_a_reexported_failed_ship() -> None:
    """A re-export (same className, new model hash) of a ship published with passed=false: comparable, a note."""
    f = rules.judge('test-a', built(False, 0.0134, ['hausdorff']), published(A, False, 0.0124, ['hausdorff']), A)
    assert f is not None and not f.stop and f.data['cases'] == []
    assert rules.judge('test-b', built(True, 0.001, []), published(B, True, 0.001, []), B) is None
