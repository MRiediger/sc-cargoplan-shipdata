"""Hauling data against the last release (H1, SD14): what the release's changelog says, and whether the content changed
at all - a change alone releases (SD14). Stamps (dataVersion, source.*) are never compared (rule C of T12.1)."""
import math

from shipdata.hauling.positions import MOVED_METRES


def by_uuid(doc: dict | None, key: str) -> dict[str, dict]:
    return {x['uuid']: x for x in (doc or {}).get(key) or []}


def compare(old_t: dict | None, new_t: dict, old_p: dict | None, new_p: dict) -> dict:
    a, b = by_uuid(old_t, 'templates'), by_uuid(new_t, 'templates')
    reward = [{'uuid': u, 'title': b[u]['title'], 'old': a[u]['reward'], 'new': b[u]['reward']}
              for u in sorted(a.keys() & b.keys()) if a[u]['reward'] != b[u]['reward']]
    other = [u for u in sorted(a.keys() & b.keys()) if a[u]['reward'] == b[u]['reward'] and a[u] != b[u]]
    pa, pb = by_uuid(old_p, 'positions'), by_uuid(new_p, 'positions')
    places = places_diff(pa, pb)
    places['contractNames'] = [pb[u]['name'] for u in sorted(pa.keys() & pb.keys(), key=lambda u: pb[u]['name'])
                               if pa[u].get('contractNames', []) != pb[u].get('contractNames', [])]
    places['same'] = places.pop('same')                       # key order as before SD-D
    d = {'templates': {'new': sorted(b.keys() - a.keys()), 'gone': sorted(a.keys() - b.keys()), 'reward': reward,
                       'otherwiseChanged': other, 'same': sum(1 for u in a.keys() & b.keys() if a[u] == b[u])},
         'positions': places,
         'surface': places_diff(by_uuid(old_p, 'surface'), by_uuid(new_p, 'surface'))}       # P4 of SD-D
    d['changed'] = ((old_t or {}).get('templates') != new_t.get('templates')
                    or (old_p or {}).get('positions') != new_p.get('positions')
                    or ((old_p or {}).get('surface') or []) != (new_p.get('surface') or []))
    return d


def places_diff(pa: dict[str, dict], pb: dict[str, dict]) -> dict:
    """New, gone, renamed and moved (> 1 km) places by uuid, and how many are the same - for positions[] and surface[]."""
    both = sorted(pa.keys() & pb.keys(), key=lambda u: pb[u]['name'])
    dist = {u: math.dist([pa[u][k] for k in 'xyz'], [pb[u][k] for k in 'xyz']) for u in both}
    return {'new': sorted(pb[u]['name'] for u in pb.keys() - pa.keys()),
            'gone': sorted(pa[u]['name'] for u in pa.keys() - pb.keys()),
            'renamed': [{'uuid': u, 'old': pa[u]['name'], 'new': pb[u]['name']} for u in both if pa[u]['name'] != pb[u]['name']],
            'moved': [{'name': pb[u]['name'], 'metres': round(dist[u], 1)} for u in both if dist[u] > MOVED_METRES],
            'same': sum(1 for u in both if pa[u] == pb[u])}


def surface_line(s: dict | None) -> list[str]:
    """The changelog's line for surface[] (SD16), with renames and moves named as for the places; none without it."""
    if not s:
        return []
    return [f"**Surface places:** {len(s['new'])} new, {len(s['gone'])} gone, {len(s['renamed'])} renamed, "
            f"{len(s['moved'])} moved (> 1 km), {s['same']} unchanged.",
            *[f"- renamed {r['old']} → {r['new']}" for r in s['renamed'][:20]],
            *[f"- moved {r['name']} by {r['metres']:.0f} m" for r in s['moved'][:20]]]


def override_lines(applied: list[dict]) -> list[str]:
    """The changelog's line for the pool overrides of tools/hauling-overrides.json (SD17), each with its origin; none
    without them."""
    if not applied:
        return []
    side = {'pickupPool': 'pickup', 'dropoffPool': 'drop-off'}

    def one(o: dict) -> str:
        reward = f" ({o['reward']:,} aUEC)" if o['reward'] else ''
        return f"- {o['title']}{reward}, {side[o['side']]}: + {', '.join(o['added'])} - {o['origin']}"
    return [f"**Pool overrides:** {len(applied)} applied (`tools/hauling-overrides.json`), places the game offers that "
            'the source lacks:', *map(one, applied)]


def changelog(d: dict | None, *, legs_off: int, excluded: dict[str, int], dropped: int,
              carried: tuple[str, str] | None, overrides: list[dict] | None = None) -> str:
    """The hauling paragraph of the release notes (Markdown). carried: (tag, reason) when this release carries the
    last release's files because the hauling job failed (K2). overrides: templates.override's applied rows (SD17)."""
    if carried is not None:
        tag, reason = carried
        return (f'**Hauling data:** carried forward unchanged from {tag} - this run\'s hauling job failed ({reason}); '
                'an issue or PR names the cause.\n')
    if d is None:
        return '**Hauling data:** none in this release.\n'
    t, p = d['templates'], d['positions']
    lines = [f"**Hauling templates:** {len(t['new'])} new, {len(t['gone'])} gone, {len(t['reward'])} reward changed, "
             f"{len(t['otherwiseChanged'])} otherwise changed, {t['same']} unchanged.",
             *[f"- {r['title']}: {r['old']} → {r['new']} aUEC" for r in t['reward'][:20]],
             f"**Places:** {len(p['new'])} new, {len(p['gone'])} gone, {len(p['renamed'])} renamed, "
             f"{len(p['moved'])} moved (> 1 km), {len(p['contractNames'])} with other contract names, {p['same']} unchanged.",
             *[f"- renamed {r['old']} → {r['new']}" for r in p['renamed'][:20]],
             *[f"- moved {r['name']} by {r['metres']:.0f} m" for r in p['moved'][:20]],
             *surface_line(d.get('surface')),
             *override_lines(overrides or []),
             f"Hints: {legs_off} templates whose leg count is not min(stops × commodities, 4) (K2); {dropped} pool names "
             'dropped by the alias table (V6); left out: '
             + (', '.join(f'{k} {v}' for k, v in sorted(excluded.items(), key=lambda kv: (-kv[1], kv[0]))) or 'none') + '.']
    return '\n'.join(lines) + '\n'
