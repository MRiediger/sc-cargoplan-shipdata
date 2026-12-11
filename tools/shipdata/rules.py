"""The rules of CLAUDE.md as code, used by verify. A finding with stop=True sends the run to the PR path (exit 2); the
others are hints in the summary. Pure functions on data, no files."""
import unicodedata
from dataclasses import dataclass

BUDGET_SLACK = 1.1          # above 110 % of its budget step a hologram fails (judge in holo_mesh.py, run-all.ps1)
HAUSDORFF_TOLERANCE = 0.0025    # SD5 case 3: one judge pixel at 512 px (~0.002) passes, two stop; T12.1b: re-export noise 0 px
HAUSDORFF_KEYS = ('topHausdorff', 'sideHausdorff', 'frontHausdorff')


@dataclass
class Finding:
    rule: str
    id: str
    detail: str
    stop: bool
    proposal: dict | None = None
    data: dict | None = None        # the finding as fields for verify.json and the PR text (E1); detail is for the log


@dataclass
class Missing:
    follows: dict[str, str]                 # gone variant -> base ship whose data it takes
    missing_since: dict[str, str]           # gone ship -> date it was first missed
    newly_without_base: list[str]           # gone in this run for the first time, no base


def missing(gone: list[str], previous: dict[str, dict], present: set[str], today: str) -> Missing:
    """Rule "gone from the catalog": never delete. A gone ship whose racks were hash-equal to a present ship's of the same
    modelKey in the last manifest is a variant of it and takes its data (S12.0: the six variants of 17 Nov); any other gone
    ship keeps its last state with missingSince, the date stays from the run that first missed it."""
    follows, since, newly = {}, {}, []
    for sid in sorted(gone):
        p = previous.get(sid, {})
        base = next((b for b in sorted(present) if b in previous and b != sid and previous[b].get('modelKey') == p.get('modelKey')
                     and previous[b].get('racksSha256') == p.get('racksSha256')), None) if p.get('modelKey') else None
        if base:
            follows[sid] = base
            continue
        since[sid] = p.get('missingSince') or today
        if not p.get('missingSince'):
            newly.append(sid)
    return Missing(follows, since, newly)


def back(previous: dict[str, dict], present: set[str]) -> dict[str, str]:
    """Rule "back" (SD6, E1): a ship the last manifest had as gone (missingSince) or as a variant following its base
    (follows), in the catalog again. Both fields are cleared; the ship goes through diff, build and judge like any other
    (a change of source is judge case 4). Returns id -> what it was."""
    out = {}
    for sid in sorted(present & set(previous)):
        p = previous[sid]
        if p.get('missingSince'):
            out[sid] = f"missing since {p['missingSince']}"
        elif p.get('follows'):
            out[sid] = f"followed {p['follows']}"
    return out


def gone_without_base(newly_without_base: list[str]) -> list[Finding]:
    """SD15 (replaces the threshold > 3 of SD6): every ship gone for the first time without a base stops. The draft keeps
    it with missingSince (SD6); a rename or a catalog error needs a look before anything is published."""
    return [Finding('gone', sid, 'gone from the catalog without a base ship: kept with missingSince (SD6); a rename or a '
                    'catalog error needs a look (SD15)', True) for sid in sorted(newly_without_base)]


def name_key(name: str) -> str:
    """The name key of SD15, as the app's ShipDuplicate.NameKey (D137): decomposed per NFD, marks (Mn) dropped, no white
    space, upper case. Punctuation stays ("Hull-A" and "Hull A" differ, known edge H3). str.upper turns a sharp s into SS
    where .NET keeps it; no ship name has one."""
    return ''.join(c.upper() for c in unicodedata.normalize('NFD', name) if unicodedata.category(c) != 'Mn' and not c.isspace())


@dataclass
class Merges:
    merged: dict[str, str]          # newly gone id -> present id: same modelKey and name key, the file goes (K3)
    renamed: dict[str, str]         # newly gone id -> id created in this run: same modelKey, another name key (stop)


def merges(newly_gone: list[str], files: dict[str, dict], created: set[str], absent: list[str] = ()) -> Merges:
    """Before the rules "gone" and "variant" (SD15): a ship newly gone whose modelKey and name key a ship present in the
    catalog has is that ship under a new slug (Hyun with u-macron: hy_n -> hyun) - merged, its file is removed, no
    missingSince, no follows. Otherwise a ship created in this run with its modelKey and another name key is a rename.
    files: id -> {modelKey, name} of the ship files after the import; absent: ids gone before (not present)."""
    present = sorted(set(files) - set(newly_gone) - set(absent))
    merged, renamed = {}, {}
    for g in sorted(newly_gone):
        f = files.get(g) or {}
        if not f.get('modelKey'):
            continue
        model = [s for s in present if files[s].get('modelKey') == f['modelKey']]
        twin = next((s for s in model if name_key(files[s]['name']) == name_key(f['name'])), None)
        if twin:
            merged[g] = twin
            continue
        new = next((s for s in model if s in created and name_key(files[s]['name']) != name_key(f['name'])), None)
        if new:
            renamed[g] = new
    return Merges(merged, renamed)


def rename_findings(renamed: dict[str, str]) -> list[Finding]:
    return [Finding('rename', g, f'gone, and {n} is new with the same modelKey and another name: a rename upstream? '
                    f'{g} stays by SD6, {n} is written (SD15)', True) for g, n in sorted(renamed.items())]


def name_changes(previous: dict[str, dict], names: dict[str, str]) -> dict[str, tuple[str, str]]:
    """Ships whose catalog name has another name key than the one in the last release's id map (ids.name), with the
    same file id. A release without ids (every one before SD-B) has no name to compare: nothing (condition C)."""
    out = {}
    for sid, name in sorted(names.items()):
        old = ((previous.get(sid) or {}).get('ids') or {}).get('name')
        if old is not None and name_key(old) != name_key(name):
            out[sid] = (old, name)
    return out


def name_change_findings(changes: dict[str, tuple[str, str]]) -> list[Finding]:
    return [Finding('rename', sid, f"catalog name '{old}' -> '{new}' with the same file id: a rename upstream? (SD15)", True)
            for sid, (old, new) in sorted(changes.items())]


def id_findings(previous: dict[str, dict], now: dict[str, dict]) -> list[Finding]:
    """The id map (SD15): now = id -> {guid, rsiId, name} of every ship of the catalog with a file. A ship without GUID
    stops (the API names it since 10 Dec, run 48818099320). A ship of the last release: its first id is recorded, a new
    GUID is a notice - never a stop, the key across runs is modelKey + name. A missing rsiId stays empty."""
    out = []
    for sid, ids in sorted(now.items()):
        guid = ids.get('guid')
        if not guid:
            out.append(Finding('ids', sid, 'no GUID in the catalog: the source lost its ids?', True))
            continue
        if sid not in previous:
            continue
        old = ((previous[sid] or {}).get('ids') or {}).get('guid')
        if old is None:
            out.append(Finding('ids', sid, f'id recorded: {guid[:8]}', False))
        elif old != guid:
            out.append(Finding('ids', sid, f'id changed: {old[:8]} -> {guid[:8]}', False))
    return out


def import_findings(entries: list[dict], overrides: dict[str, dict]) -> list[Finding]:
    """The import's report: overlapping grids (K1) and any other hand check stop, so do grids in another order and a
    modeled ship without anchors. A grid without transform keeps the ship as it is: a hint with its entry in
    overrides.json, a stop with a proposed entry without one (A15: the PR carries the entry, nobody types it)."""
    out = []
    for e in entries:
        sid, status, detail = e['id'], e['status'], e.get('detail') or ''
        if status == 'handcheck':
            out.append(Finding('overlap' if detail.startswith('grids overlap') else 'handcheck', sid, detail, True))
        elif status == 'order':
            out.append(Finding('order', sid, detail, True))
        elif status == 'duplicate':
            out.append(Finding('duplicate', sid, f"catalog record '{e.get('name')}': {detail}", False))
        elif status == 'kept':
            if sid in overrides:
                out.append(Finding('no-transform', sid, f"stays as it is (overrides.json: {overrides[sid].get('reason', '')})", False))
            else:
                out.append(Finding('no-transform', sid, f'{detail}; no entry in overrides.json', True,
                                   {'id': sid, 'reason': 'a grid without transform in the catalog: the ship stays as it is',
                                    'date': None}))
        elif e.get('anchorsKept') and status in ('same', 'updated', 'created'):
            out.append(Finding('anchors', sid, f"no floorM for {e.get('modelKey')}: no anchors from the model", True))
    return out


def hausdorff(numbers: dict) -> float | None:
    """The judge's Hausdorff distance: the worst of the three views, as holo_mesh.judge measures it (plan P4)."""
    if not all(k in numbers for k in HAUSDORFF_KEYS):
        return None
    return max(numbers[k] for k in HAUSDORFF_KEYS)


def judge(slug: str, pp: dict, previous: dict | None, class_name: str) -> Finding | None:
    """A newly built hologram (PP.json) against its entry in the last manifest (SD5, replaces P9): a turn for the worse
    is a metric, not a flag. The last hologram is comparable when it was built from the same className - a re-export is;
    a new ship or a change of source (fleetyards (holo-v1) -> a Motherlode model) is not. Cases that stop:
      1 passed turns false; 2 above 110 % of the budget; 3 both failed and Hausdorff worse by more than the tolerance;
      4 no comparable hologram; 5 failed and a metric fails that did not before.
    Otherwise a failed hologram is a note and a passed one nothing."""
    comparable = previous is not None and previous.get('model') == class_name
    old = previous or {}
    new_h, old_h = hausdorff(pp), hausdorff(old.get('metrics') or {})
    delta = round(new_h - old_h, 4) if new_h is not None and old_h is not None else None
    fails, old_fails = list(pp.get('fails', [])), old.get('fails')
    cases = []
    if pp['triangles'] > BUDGET_SLACK * pp['budget']:
        cases.append(2)
    if not comparable:
        cases.append(4)
    elif old['passed'] and not pp['passed']:
        cases.append(1)
    elif not old['passed'] and not pp['passed']:
        if set(fails) - set(old_fails):
            cases.append(5)
        if delta is not None and delta > HAUSDORFF_TOLERANCE:
            cases.append(3)
    if not cases and pp['passed']:
        return None
    cases.sort()
    data = {'cases': cases, 'model': {'old': old.get('model'), 'new': class_name},
            'passed': {'old': old.get('passed'), 'new': pp['passed']}, 'fails': {'old': old_fails, 'new': fails},
            'hausdorff': {'old': old_h, 'new': new_h, 'delta': delta, 'tolerance': HAUSDORFF_TOLERANCE},
            'triangles': {'old': old.get('triangles'), 'new': pp['triangles']},
            'budget': {'old': old.get('budget'), 'new': pp['budget']}}
    why = {1: 'passed turns false', 2: f"{pp['triangles']} triangles, above 110 % of its budget {pp['budget']}",
           3: f'hausdorff worse by more than {HAUSDORFF_TOLERANCE}', 5: f"fails {', '.join(sorted(set(fails) - set(old_fails or [])))} now too",
           4: 'new ship' if previous is None else f"no comparable hologram ({old.get('model')} -> {class_name})"}
    detail = (('; '.join(f'SD5 case {c}: {why[c]}' for c in cases) or f"fails {', '.join(fails)}, comparable to the last release")
              + (f'; hausdorff {old_h} -> {new_h} ({delta:+})' if delta is not None else ''))
    return Finding('judge', slug, detail, bool(cases), data=data)
