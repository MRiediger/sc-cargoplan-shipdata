"""A raw contract (scunpacked-data contracts/<uuid>.json) -> a template of schema 1, or the reason it is left out
(H1, sc-cargoplan/docs/hauling-data-format.md with the addenda V1-V4, V6, V8, K2 of the approval)."""
import json

import pytest

from conftest import TOOLS, contract, order
from shipdata.hauling import templates as t


def test_a_covalex_template_takes_its_fields_from_name_title_and_orders() -> None:
    raw = contract(debug='HaulCargo_SingleToMulti2_Supply_PressurizedIce_Stanton1_SupplyGrade2',
                   title='Experienced Rank - Direct Medium Cargo Haul', reward=160250,
                   orders=[order('Pressurized Ice', 41, 72, 16), order('Pressurized Ice', 81, 144, 16)],
                   pickup=['Everus Harbor'], tokens={'Destination1|Address': ['HUR-L1 Green Glade Station'],
                                                     'Destination2|Address': ['HUR-L3 Thundering Express Station',
                                                                              'HUR-L1 Green Glade Station']})
    got, why = t.normalize(raw)
    assert why is None
    assert got == {'uuid': 'u1', 'debugName': 'HaulCargo_SingleToMulti2_Supply_PressurizedIce_Stanton1_SupplyGrade2',
                   'contractor': 'covalex', 'title': 'Experienced Rank - Direct Medium Cargo Haul', 'rank': 'experienced',
                   'size': 'medium', 'direct': True, 'shape': 'singleToMulti', 'stops': 2, 'system': 'stanton',
                   'areaKey': 'Stanton1', 'missionType': 'stellar', 'faction': None, 'reward': 160250,
                   'legs': [{'commodity': 'Pressurized Ice', 'minScu': 41, 'maxScu': 72, 'containerScu': 16},
                            {'commodity': 'Pressurized Ice', 'minScu': 81, 'maxScu': 144, 'containerScu': 16}],
                   'pickupPool': ['Everus Harbor'],
                   'dropoffPool': ['HUR-L1 Green Glade Station', 'HUR-L3 Thundering Express Station']}


def test_a_red_wind_template_has_a_faction_no_reward_and_the_lower_case_form() -> None:
    raw = contract(debug='RedWind_Pyro_BulkGrade_RegionA_HH_StationToStation_Waste_CargoHauling_AtoB',
                   title='Experienced Hauler Needed for Direct Large Shipment', giver='Red Wind Linehaul', reward=None,
                   orders=[order('Waste', 400, 600, 32)], pickup=['Checkmate at the L4 Lagrange of Pyro II'],
                   dropoff=['Patch City at the L3 Lagrange of Pyro III'])
    got, why = t.normalize(raw)
    assert why is None
    assert (got['contractor'], got['system'], got['areaKey'], got['faction'], got['shape'], got['stops'], got['reward'],
            got['rank'], got['size'], got['direct']) == ('redWind', 'pyro', 'RegionA', 'hh', 'aToB', 1, None,
                                                         'experienced', 'large', True)


def test_the_route_type_may_carry_a_region_and_the_commodity_an_underscore() -> None:
    a, _ = t.normalize(contract(debug='RedWind_Pyro_SmallGrade_RegionB_CFP_RuinToStation_RegionB_Slam_unprocessed_CargoHauling_Multi3ToSingle',
                                title='Member Hauler Needed for Small Shipment', giver='Red Wind Linehaul',
                                orders=[order(), order(), order()]))
    assert (a['areaKey'], a['faction'], a['shape'], a['stops']) == ('RegionB', 'cfp', 'multiToSingle', 3)
    b, _ = t.normalize(contract(debug='HaulCargo_AToB_Mixed_Aluminum_Titanium_Stanton_SupplyGrade1',
                                title='Senior Rank - Medium Cargo Haul'))
    assert (b['areaKey'], b['system'], b['direct']) == ('Stanton', 'stanton', False)


@pytest.mark.parametrize('geo, system', [('CrossStanton', 'stanton'), ('Stanton4', 'stanton'), ('Interstellar', None)])
def test_the_geo_part_gives_the_system(geo: str, system: str | None) -> None:
    got, _ = t.normalize(contract(debug=f'HaulCargo_AToB_Metal_Gold_{geo}_BulkGrade', mission='Hauling - Interstellar'))
    assert (got['areaKey'], got['system']) == (geo, system)


def test_red_wind_under_the_covalex_scheme_is_red_wind_by_its_giver() -> None:
    """V4: the contractor comes from MissionGiver; 7 HaulCargo_*_Interstellar are Red Wind's."""
    got, _ = t.normalize(contract(debug='HaulCargo_AToB_Metal_Gold_Interstellar_BulkGrade', giver='Red Wind Linehaul',
                                  title='Rookie Hauler Needed for Direct Bulk Shipment', mission='Hauling - Interstellar'))
    assert (got['contractor'], got['faction'], got['system'], got['size']) == ('redWind', None, None, 'bulk')


@pytest.mark.parametrize('word, rank', [('Trainee', 'trainee'), ('Master', 'master')])
def test_trainee_is_a_rank(word: str, rank: str) -> None:
    got, _ = t.normalize(contract(title=f'{word} Rank - Small Cargo Haul'))
    assert got['rank'] == rank


@pytest.mark.parametrize('raw, why', [
    (contract(released=False), 'not released'),
    (contract(debug='HaulCargo_AToB_RefinedOre_Quartz_TEMPLATE_SmallGrade'), 'abstract template (TEMPLATE)'),
    (contract(giver='Dead Saints'), 'other contractor (Dead Saints)'),
    (contract(debug='HaulCargo_AToB_Mtest'), 'no area in the name'),
    (contract(debug='HaulCargo_SingleToMulti_Metal_Gold_Interstellar'), 'form without a stop count (SingleToMulti)'),
    (contract(debug='RedWind_Pyro_SmallGrade_Solar_HH_StationToStation_Carbon_CargoHauling_AtoB_Intro',
              giver='Red Wind Linehaul', title='Red Wind Seeking New Haulers'), 'form without a stop count (Intro)'),
    (contract(title='Opportunity for Independent Cargo Hauler'), 'title not in the form of its contractor'),
    (contract(mission='Hauling'), 'mission type Hauling'),
    (contract(orders=[]), 'no hauling orders'),
    (contract(orders=[order(lo=6, hi=0)]), 'leg without an SCU band'),
    (contract(orders=[order(box=-1)]), 'container size -1'),
    (contract(orders=[order(kind='MissionItem')]), 'order kind MissionItem'),
])
def test_what_schema_1_cannot_express_is_left_out_with_its_reason(raw: dict, why: str) -> None:
    """V8 and the filter: nothing estimated, nothing filled in; the reason is counted in the summary."""
    assert t.normalize(raw) == (None, why)


def test_only_the_two_naming_schemes_are_candidates() -> None:
    assert [t.candidate(contract(debug=d)) for d in ('HaulCargo_AToB_X_Stanton', 'RedWind_Pyro_X', 'Redwind_Intro',
                                                      'RedWind_RecoverPackage_X', 'PU_Delivery')] == [True, True, False, False, False]


@pytest.mark.parametrize('title', ['Rookie Rank - Gigantic Cargo Haul', 'Captain Rank - Small Cargo Haul'])
def test_an_unknown_word_in_a_known_title_form_stops_the_hauling_job(title: str) -> None:
    """The contract: an unknown size (or rank) word stops the hauling job - a new game build gets looked at."""
    with pytest.raises(t.UnknownWord):
        t.normalize(contract(title=title))


def test_pools_come_from_every_numbered_key_deduplicated_and_sorted() -> None:
    raw = contract(pickup=['B', 'A'], tokens={'Location1|Address': ['C', 'A'], 'Location|address': ['D'],
                                              'Destination3|Address': ['E'], 'Destination|Target|Address': ['F'],
                                              'Contractor|HaulCargo_AtoB': ['text with [Location|Address]']})
    got, _ = t.normalize(raw)
    assert (got['pickupPool'], got['dropoffPool']) == (['A', 'B', 'C', 'D'], ['E'])


def test_the_title_falls_back_when_the_display_title_is_empty() -> None:
    raw = contract()
    raw['DisplayTitle'], raw['Title'] = '', 'Junior Rank - Small Cargo Haul'
    got, _ = t.normalize(raw)
    assert (got['title'], got['rank']) == ('Junior Rank - Small Cargo Haul', 'junior')


@pytest.mark.parametrize('shape, stops, legs, expected', [('aToB', 1, ['A'], True), ('singleToMulti', 2, ['A', 'A'], True),
                                                          ('singleToMulti', 2, ['A', 'A', 'B', 'B'], True),
                                                          ('singleToMulti', 3, ['A', 'A', 'B', 'B'], True),
                                                          ('aToB', 1, ['A', 'B'], True), ('aToB', 1, ['A', 'A'], False)])
def test_the_leg_count_hint_is_min_of_stops_times_commodities_and_4(shape: str, stops: int, legs: list[str], expected: bool) -> None:
    """K2: a hint in the changelog, not a loader rule."""
    tpl = {'shape': shape, 'stops': stops, 'legs': [{'commodity': c} for c in legs]}
    assert t.legs_as_expected(tpl) is expected


# ---------------------------------------------------------------- SD-E (SD17): pool overrides with their origin

P24 = ['Clio', 'MIC-L1 Shallow Frontier Station', 'New Babbage']
DROPS = {'Lobby': {'drop': 'placeholder'}, 'The cave can only be accessed on foot.': {'drop': 'a sentence'}}
TIN = 'HaulCargo_AToB_RefinedOre_Tin_Stanton4_SupplyGrade'


def tpl(uuid: str, pickup: list[str], dropoff: list[str], debug: str = TIN) -> dict:
    return {'uuid': uuid, 'debugName': debug, 'title': 'Junior Rank - Direct Medium Cargo Haul', 'reward': 56000,
            'pickupPool': pickup, 'dropoffPool': dropoff}


def row(uuid: str = 'tin', origin: str | None = 'Scan Martin 10.12.2026, scans.log line 783', **sides: object) -> dict:
    r = {'uuid': uuid, 'debugName': TIN, **(sides or {'pickupPool': ['Port Tressler']})}
    return r if origin is None else {**r, 'origin': origin}


def test_an_override_adds_its_place_to_the_side_and_leaves_every_other_template_as_it_was() -> None:
    kept = [tpl('tin', P24, ['New Babbage']), tpl('other', P24, ['New Babbage'])]
    before = json.loads(json.dumps(kept))
    got = t.override(kept, [row()], DROPS)
    assert got.problems == [] and got.hints == []
    assert got.templates[0]['pickupPool'] == ['Clio', 'MIC-L1 Shallow Frontier Station', 'New Babbage', 'Port Tressler']
    assert got.templates[0]['dropoffPool'] == ['New Babbage']
    assert got.templates[1] == before[1] and kept == before          # golden: the rest as it was, the input untouched
    assert got.applied == [{'uuid': 'tin', 'debugName': TIN, 'title': 'Junior Rank - Direct Medium Cargo Haul',
                            'reward': 56000, 'side': 'pickupPool', 'added': ['Port Tressler'],
                            'origin': 'Scan Martin 10.12.2026, scans.log line 783'}]


@pytest.mark.parametrize('pool', [[], ['The cave can only be accessed on foot.'],
                                  ['Lobby', 'The cave can only be accessed on foot.']],
                         ids=['empty', 'a cave sentence only', 'drops only'])
def test_an_override_on_a_side_that_is_empty_or_only_drops_would_empty_is_a_problem(pool: list[str]) -> None:
    """Rule 2 (sharpened, 12.12.2026): [] is the hub or any place in the app (D121). Pattern: the four cave templates
    on Calliope (8b9cf4a8 ...), whose side holds only 'The cave can only be accessed on foot.'."""
    kept = [tpl('cave', pool, [])]
    got = t.override(kept, [row('cave', pickupPool=['Calliope'])], DROPS)
    assert len(got.problems) == 1 and 'pickupPool' in got.problems[0] and 'D121' in got.problems[0]
    assert got.applied == [] and got.templates == kept


@pytest.mark.parametrize('bad', [row(origin=None), row(origin='  '), {'uuid': 'tin', 'origin': 'x'},
                                 row(pickupPool=[]), row(pickupPools=['Port Tressler']), row(pickupPool='Port Tressler')],
                         ids=['no origin', 'blank origin', 'no side', 'empty side', 'unknown field', 'not a list'])
def test_a_row_without_origin_or_side_or_with_an_unknown_field_is_a_problem(bad: dict) -> None:
    got = t.override([tpl('tin', P24, ['New Babbage'])], [bad], DROPS)
    assert len(got.problems) == 1 and got.applied == []


def test_a_gone_template_a_name_the_pool_has_and_another_debug_name_are_hints() -> None:
    kept = [tpl('tin', [*P24, 'Port Tressler'], ['New Babbage'], debug=TIN + '2')]
    got = t.override(kept, [row(), row('gone')], DROPS)
    assert got.problems == [] and got.applied == [] and got.templates == kept
    assert any('upstream has Port Tressler now' in h for h in got.hints)
    assert any(TIN + '2' in h for h in got.hints)
    assert any('gone' in h and 'remove the line' in h for h in got.hints)


def test_the_override_table_holds_the_three_rows_of_sd_e_each_with_its_origin() -> None:
    """Data test (SD-E): Port Tressler for Tin 56,000 and Tungsten 50,250, Calliope for Agricultural Supplies 59,750,
    pickup only, every row with its scans.log line and time; the four cave templates on Calliope stay out (backlog)."""
    doc = json.loads((TOOLS / 'hauling-overrides.json').read_text(encoding='utf-8'))
    assert doc['schemaVersion'] == 1
    got = {(r['uuid'][:8], k, tuple(r[k])) for r in doc['overrides'] for k in ('pickupPool', 'dropoffPool') if k in r}
    assert got == {('b54e97d4', 'pickupPool', ('Port Tressler',)), ('c538a943', 'pickupPool', ('Port Tressler',)),
                   ('7548fb6f', 'pickupPool', ('Calliope',))}
    assert all('scans.log line' in r['origin'] and '2026-12-10T' in r['origin'] for r in doc['overrides'])
    assert not {'8b9cf4a8', 'a5a8a3ce', 'ba8cf0ca', 'e4ada47c'} & {r['uuid'][:8] for r in doc['overrides']}
