"""Pool names -> starmap entries and the positions file (H1; K1: name = starmap name, contractNames = the contract forms
of the alias table, pools carry the starmap name; K3: names unique per system; V6: drop)."""
from conftest import entity, starmap
from shipdata.hauling import positions as ps

L1 = entity('HUR-L1 Green Glade Station', at=(11550400000.0, 0.0, 0.0))
EVERUS = entity('Everus Harbor', type_='Manmade', at=(12850400000.0, 0.0, 0.0))
CHECKMATE = entity('Checkmate', system='pyro', type_='Manmade')
LORVILLE = entity('Lorville', type_='LandingZone', parent='id-Hurston')
HURSTON = entity('Hurston', type_='Planet')


def tpl(uuid: str = 'u1', system: str | None = 'stanton', pickup: list[str] | None = None,
        dropoff: list[str] | None = None) -> dict:
    return {'uuid': uuid, 'system': system, 'pickupPool': pickup or [], 'dropoffPool': dropoff or []}


def test_an_exact_name_resolves_in_the_template_system() -> None:
    r = ps.resolve([tpl(pickup=['Everus Harbor'], dropoff=['HUR-L1 Green Glade Station'])],
                   ps.Starmap(starmap(EVERUS, L1)), {})
    assert r.gaps == [] and r.used == {'id-Everus Harbor', 'id-HUR-L1 Green Glade Station'}
    assert (r.templates[0]['pickupPool'], r.templates[0]['dropoffPool']) == (['Everus Harbor'], ['HUR-L1 Green Glade Station'])


def test_an_alias_resolves_by_uuid_and_the_pool_carries_the_starmap_name() -> None:
    aliases = {'Checkmate at the L4 Lagrange of Pyro II': {'uuid': 'id-Checkmate', 'starmap': 'Checkmate'},
               'L19 Admin Office in Lorville': {'uuid': 'id-Lorville', 'starmap': 'Lorville'},
               'L19 Habs in Lorville': {'uuid': 'id-Lorville', 'starmap': 'Lorville'}}
    r = ps.resolve([tpl('u1', 'pyro', pickup=['Checkmate at the L4 Lagrange of Pyro II']),
                    tpl('u2', dropoff=['L19 Habs in Lorville', 'L19 Admin Office in Lorville', 'Lorville'])],
                   ps.Starmap(starmap(CHECKMATE, LORVILLE)), aliases)
    assert r.gaps == []
    assert r.templates[0]['pickupPool'] == ['Checkmate'] and r.templates[1]['dropoffPool'] == ['Lorville']


def test_an_alias_whose_starmap_name_changed_still_resolves_with_a_hint() -> None:
    r = ps.resolve([tpl(pickup=['Old Name'])], ps.Starmap(starmap(entity('New Name', uuid='x1'))),
                   {'Old Name': {'uuid': 'x1', 'starmap': 'Renamed Before'}})
    assert r.gaps == [] and r.templates[0]['pickupPool'] == ['New Name']
    assert any('renamed' in h for h in r.hints)


def test_an_alias_to_a_uuid_the_starmap_lost_is_a_gap() -> None:
    r = ps.resolve([tpl(pickup=['Gone Place'])], ps.Starmap(starmap(EVERUS)), {'Gone Place': {'uuid': 'nope', 'starmap': 'X'}})
    assert [(g.name, g.why) for g in r.gaps] == [('Gone Place', 'the alias names a uuid the starmap does not have')]


def test_a_drop_alias_takes_the_name_out_of_the_pool_and_counts_it() -> None:
    r = ps.resolve([tpl(dropoff=['Lobby', 'Everus Harbor'])], ps.Starmap(starmap(EVERUS)), {'Lobby': {'drop': 'placeholder'}})
    assert r.gaps == [] and r.templates[0]['dropoffPool'] == ['Everus Harbor'] and r.dropped == {'Lobby': 1}


def test_an_unknown_name_is_a_gap_with_candidates_and_the_templates_that_name_it() -> None:
    r = ps.resolve([tpl('u1', 'pyro', pickup=['Checkmate at the L4 Lagrange of Pyro II']),
                    tpl('u2', 'pyro', dropoff=['Checkmate at the L4 Lagrange of Pyro II'])],
                   ps.Starmap(starmap(CHECKMATE, entity('Ruin Station', system='pyro'))), {})
    [g] = r.gaps
    assert (g.name, g.system, g.why, g.templates) == ('Checkmate at the L4 Lagrange of Pyro II', 'pyro',
                                                      'no starmap entry of that name', ['u1', 'u2'])
    assert [c['uuid'] for c in g.candidates] == ['id-Checkmate']


def test_a_name_twice_in_the_system_is_a_gap() -> None:
    sm = ps.Starmap(starmap(entity('Derelict Outpost', 'pyro', 'Outpost', 'd1', hidden=True),
                            entity('Derelict Outpost', 'pyro', 'Outpost', 'd2', hidden=True)))
    [g] = ps.resolve([tpl(system='pyro', pickup=['Derelict Outpost'])], sm, {}).gaps
    assert g.why == 'ambiguous: 2 starmap entries of that name' and len(g.candidates) == 2


def test_without_a_system_a_name_resolves_only_when_it_is_unique_in_all_three() -> None:
    sm = ps.Starmap(starmap(entity('Pyro Gateway', 'stanton', 'Manmade', 'g1'), entity('Pyro Gateway', 'nyx', 'Manmade', 'g2'),
                            EVERUS, entity('Elsewhere', 'hades', 'Manmade')))
    r = ps.resolve([tpl(system=None, pickup=['Everus Harbor'], dropoff=['Pyro Gateway', 'Elsewhere'])], sm, {})
    assert [(g.name, g.why) for g in r.gaps] == [('Elsewhere', 'no starmap entry of that name'),
                                                 ('Pyro Gateway', 'ambiguous: 2 starmap entries of that name')]


def test_the_file_holds_stations_planets_stars_of_three_systems_and_every_pool_place() -> None:
    sm = ps.Starmap(starmap(EVERUS, L1, HURSTON, LORVILLE, entity('Stanton', type_='Star'), CHECKMATE,
                            entity('Hidden Base', 'nyx', 'Manmade', hidden=True), entity('Levski', 'nyx', 'LandingZone'),
                            entity('Some Outpost', type_='Outpost'), entity('Far Away', 'hades', 'Manmade'),
                            entity('Odin', 'nyx', 'Planet')))
    got, hints = ps.build(sm, {'id-Lorville'}, {})
    assert hints == []
    assert [(x['system'], x['name']) for x in got] == [('nyx', 'Odin'), ('pyro', 'Checkmate'), ('stanton', 'Everus Harbor'),
                                                       ('stanton', 'HUR-L1 Green Glade Station'), ('stanton', 'Hurston'),
                                                       ('stanton', 'Lorville'), ('stanton', 'Stanton')]


def test_a_position_has_its_parent_name_and_the_contract_forms_of_the_alias_table() -> None:
    aliases = {'L19 Habs in Lorville': {'uuid': 'id-Lorville', 'starmap': 'Lorville'},
               'L19 Admin Office in Lorville': {'uuid': 'id-Lorville', 'starmap': 'Lorville'},
               'Lobby': {'drop': 'placeholder'}}
    got, _ = ps.build(ps.Starmap(starmap(HURSTON, LORVILLE, entity('Orphan', parent='id-unknown'))), {'id-Lorville'}, aliases)
    by = {x['name']: x for x in got}
    assert by['Lorville'] == {'uuid': 'id-Lorville', 'name': 'Lorville', 'system': 'stanton', 'type': 'LandingZone',
                              'parent': 'Hurston', 'x': 0.0, 'y': 0.0, 'z': 0.0,
                              'contractNames': ['L19 Admin Office in Lorville', 'L19 Habs in Lorville']}
    assert by['Orphan']['parent'] is None and by['Hurston']['contractNames'] == []


def test_a_name_twice_in_one_system_keeps_the_first_and_a_used_one_wins() -> None:
    """K3: unique per system; the gateways of the same name in two systems both stay."""
    sm = ps.Starmap(starmap(entity('Dup', type_='Manmade', uuid='a'), entity('Dup', type_='Manmade', uuid='b'),
                            entity('Twin', type_='Manmade', uuid='c'), entity('Twin', type_='Manmade', uuid='d'),
                            entity('Stanton Gateway', 'pyro', 'Manmade', 's1'), entity('Stanton Gateway', 'nyx', 'Manmade', 's2')))
    got, hints = ps.build(sm, {'d'}, {})
    assert sorted((x['system'], x['name'], x['uuid']) for x in got) == [
        ('nyx', 'Stanton Gateway', 's2'), ('pyro', 'Stanton Gateway', 's1'), ('stanton', 'Dup', 'a'), ('stanton', 'Twin', 'd')]
    assert len(hints) == 2 and all('twice in stanton' in h for h in hints)


def test_a_proposal_keeps_the_table_and_adds_each_gap() -> None:
    gaps = [ps.Gap('Checkmate at the L4', 'pyro', 'no starmap entry of that name', ['u1'],
                   [{'uuid': 'id-Checkmate', 'name': 'Checkmate', 'system': 'pyro', 'type': 'Manmade'}]),
            ps.Gap('Rayari', 'stanton', 'no starmap entry of that name', ['u2'],
                   [{'uuid': 'r1', 'name': 'Rayari A', 'system': 'stanton', 'type': 'Outpost'},
                    {'uuid': 'r2', 'name': 'Rayari B', 'system': 'stanton', 'type': 'Outpost'}])]
    out = ps.propose({'Lobby': {'drop': 'placeholder'}}, gaps)
    assert out['Lobby'] == {'drop': 'placeholder'}
    assert out['Checkmate at the L4'] == {'uuid': 'id-Checkmate', 'starmap': 'Checkmate'}
    assert out['Rayari']['drop'].startswith('no unique starmap entry')
    assert list(out) == sorted(out)


# ---------------------------------------------------------------- SD-D (SD16): moons in positions, outposts in surface

MICROTECH = entity('microTech', type_='Planet')
CLIO = entity('Clio', type_='Moon', parent='id-microTech')
CALLIOPE = entity('Calliope', type_='Moon', parent='id-microTech')
CANTWELL = entity('Rayari Cantwell Research Outpost', type_='Outpost', parent='id-Clio')
ANVIK = entity('Rayari Anvik Research Outpost', type_='Outpost', parent='id-Calliope')
S4DC05 = entity('Covalex Distribution Centre S4DC05', type_='Outpost', parent='id-microTech')
DELTANA = entity('Rayari Deltana Research Outpost', 'pyro', 'Outpost', parent='id-Pyro IV')
PYRO_IV = entity('Pyro IV', 'pyro', 'Planet')
SURFACE_MAP = (MICROTECH, CLIO, CALLIOPE, CANTWELL, ANVIK, S4DC05, PYRO_IV, DELTANA, EVERUS,
               entity('Hidden Outpost', type_='Outpost', parent='id-Clio', hidden=True),
               entity('Shared A', type_='Outpost', uuid='same', parent='id-Clio'),
               entity('Shared B', type_='Outpost', uuid='same', parent='id-Clio'))


def test_every_moon_is_a_position_with_its_planet_as_parent() -> None:
    """The cards name a moon ('… on Calliope'); no pool names Calliope, so before SD-D only the planets came in."""
    got, _ = ps.build(ps.Starmap(starmap(*SURFACE_MAP)), set(), {})
    by = {x['name']: x for x in got}
    assert (by['Clio']['type'], by['Clio']['parent']) == ('Moon', 'microTech')
    assert (by['Calliope']['type'], by['Calliope']['parent']) == ('Moon', 'microTech')


def test_outposts_outside_the_pools_go_to_surface_with_their_moon_or_planet() -> None:
    sm = ps.Starmap(starmap(*SURFACE_MAP))
    pos, _ = ps.build(sm, {'id-Covalex Distribution Centre S4DC05'}, {})
    got = ps.surface(sm, pos)
    assert [(x['system'], x['name'], x['parent']) for x in got] == [
        ('pyro', 'Rayari Deltana Research Outpost', 'Pyro IV'),
        ('stanton', 'Rayari Anvik Research Outpost', 'Calliope'),
        ('stanton', 'Rayari Cantwell Research Outpost', 'Clio')]
    assert got[2] == {'uuid': 'id-Rayari Cantwell Research Outpost', 'name': 'Rayari Cantwell Research Outpost',
                      'system': 'stanton', 'type': 'Outpost', 'parent': 'Clio', 'x': 0.0, 'y': 0.0, 'z': 0.0,
                      'contractNames': []}


def test_a_pool_outpost_stays_in_positions_only_and_hidden_or_shared_ones_stay_out() -> None:
    sm = ps.Starmap(starmap(*SURFACE_MAP))
    pos, _ = ps.build(sm, {'id-Covalex Distribution Centre S4DC05'}, {})
    names = [x['name'] for x in ps.surface(sm, pos)]
    assert 'Covalex Distribution Centre S4DC05' in [x['name'] for x in pos]
    assert 'Covalex Distribution Centre S4DC05' not in names
    assert not {'Hidden Outpost', 'Shared A', 'Shared B'} & set(names)


def test_surface_leaves_positions_as_they_were_apart_from_the_moons_and_their_children_parent() -> None:
    """Golden (P3, Martin 12 Dec 2026): outposts never leak into positions[]; new are only the moons, and an existing
    position on a moon gets the moon as parent (None before: the parent was not in the file). Nothing else changes."""
    array = entity('Comm Array ST4-31', type_='Manmade', parent='id-Calliope')
    with_moons = (*SURFACE_MAP, array)
    without = [e for e in with_moons if e['type'] not in ('Moon', 'Outpost') or e['name'] == S4DC05['name']]
    before, _ = ps.build(ps.Starmap(starmap(*without)), {'id-Covalex Distribution Centre S4DC05'}, {})
    after, _ = ps.build(ps.Starmap(starmap(*with_moons)), {'id-Covalex Distribution Centre S4DC05'}, {})
    assert [x['name'] for x in after if x['type'] == 'Moon'] == ['Calliope', 'Clio']
    old = {x['uuid']: x for x in before}
    kept = [x for x in after if x['type'] != 'Moon']
    assert [x['uuid'] for x in kept] == list(old)
    changed = {x['name']: (old[x['uuid']]['parent'], x['parent']) for x in kept if x != old[x['uuid']]}
    assert changed == {'Comm Array ST4-31': (None, 'Calliope')}
    assert all(dict(x, parent=None) == dict(old[x['uuid']], parent=None) for x in kept)


def test_entries_that_share_a_uuid_are_neither_resolved_nor_written() -> None:
    """The 4.10.3 starmap gives 12 uuids to 617 entries (asteroids, points of interest, 'unknown'): such an entry has no
    identity of its own, and one position per uuid (K1) would pull in all of them."""
    sm = ps.Starmap(starmap(entity('Rock A', type_='Outpost', uuid='same'), entity('Rock B', type_='Manmade', uuid='same'),
                            EVERUS))
    r = ps.resolve([tpl(pickup=['Rock A', 'Everus Harbor'])], sm, {})
    assert [(g.name, g.why) for g in r.gaps] == [('Rock A', 'no starmap entry of that name')]
    got, _ = ps.build(sm, {'same', 'id-Everus Harbor'}, {})
    assert [x['name'] for x in got] == ['Everus Harbor'] and sm.shared == 1
