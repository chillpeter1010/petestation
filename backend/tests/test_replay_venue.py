import math

import pytest

from app.services import replay_venue as venues


def test_estimated_venue_preserves_source_and_switches_to_generic(monkeypatch):
    # A rectangular test outfield with three independently specified anchors.
    path = 'M-350 0L-350 300L350 300L350 0Z'
    dims = dict(distance_lf_line=415, distance_cf=302, distance_rf_line=420,
                distance_deepest=425)
    row = dict(venue_id=7, geometry_year=2026, state='source_anchor_mismatch',
               source_family='official_svg_aZ_transform', outline_path=None,
               reference_outline_path=path, dimensions=dims, name='Test field')
    games = {'10': {'venue_id': 7}, '11': {'venue_id': 8}}
    manifest = dict(version='venue-unit-test', years={'2026': {'games':games}},
                    geometries={'2026':[row,dict(venue_id=8,geometry_year=2026,state='outline_source_missing')]})
    monkeypatch.setattr(venues, 'load_sources', lambda: manifest)
    venue = venues.replay_venue(2026, 10)
    assert venue['state'] == 'estimated'
    assert len(venue['radii_ft']) == 361
    assert venue['radii_ft'][::180] == [415,302,420]
    assert all(math.isfinite(r) for r in venue['radii_ft'])
    assert row['outline_path'] is None and row['reference_outline_path'] == path
    for year, game in [(2026,11),(2026,12),(2025,10)]:
        assert venues.replay_venue(year, game) == venues.FALLBACK


@pytest.mark.parametrize('path', ['M0 0L1 2Z','M-400 500L400 500L0 0Z'])
def test_broken_or_incompatible_artwork_is_not_fitted(path):
    with pytest.raises(ValueError):
        venues.calibrate(path,dict(distance_lf_line=320,distance_cf=400,distance_rf_line=320,distance_deepest=415))


def test_embedded_samples_can_supply_a_missing_svg_only_in_matching_year(monkeypatch, tmp_path):
    header = "venue_id,venue_name_short,park,angle,fence_height,fence_distance,fence_x"
    rows = [f"7,test,test,{a},{37 if a < -8 else 8},400,0" for a in range(-45, 46)]
    raw = ("const csv=`" + "\n".join([header, *rows]) + "`").encode()
    digest = venues.sha256(raw).hexdigest()
    folder = tmp_path / "venues" / "raw"
    folder.mkdir(parents=True)
    (folder / (digest + ".js")).write_bytes(raw)
    dims = dict(venue_id=7, season_id=2026, distance_deepest=400, height_highest=37)
    for side in ['lf_line', 'lf_gap', 'cf', 'rf_gap', 'rf_line']:
        dims['distance_'+side] = 400
        dims['height_'+side] = 37 if side.startswith('lf_') else 8
    row = dict(venue_id=7, name="test", geometry_year=2026, state="outline_source_missing",
               dimensions=dims, source=dict(sha256=digest))
    manifest = dict(version='unit-survey', geometries={'2026':[row], '2025':[row]})
    monkeypatch.setattr(venues, 'load_sources', lambda: manifest)
    args = (7, str(tmp_path))
    result = venues._profile('unit-survey', 2026, *args)
    assert result['state'] == 'sampled'
    assert result['radii_ft'][::4] == [400]*91
    assert result['heights_ft'] == [37]*37 + [8]*54
    assert venues._profile('unit-survey', 2025, *args)['fallback_reason'] == 'unverified_year'
    points = venues._wall_rows(str(tmp_path), digest)[7]
    for broken in (points[:-1], points[:-1]+[points[0]], [dict(points[0], fence_height='nan'), *points[1:]]):
        with pytest.raises(ValueError):
            venues._sampled(broken, dims)
    with pytest.raises(ValueError):
        venues._sampled(points, dict(dims, distance_rf_gap=390))
