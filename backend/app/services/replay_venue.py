"""Replay-only outfield profiles. Do not change the published spray outline."""
import csv
from functools import lru_cache
from hashlib import sha256
import io
import math
from pathlib import Path
import re

from app.core.config import settings
from app.services.ballpark_svg_geometry import path_polylines
from app.services.batter_spray_service import load_sources

FALLBACK = {"name": "DaPeter PARK", "state": "generic", "radii_ft": [],
            "fallback_reason": "missing_outline"}


@lru_cache(maxsize=2)
def _source_text(root, digest):
    if not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ValueError("Invalid source identity")
    raw = (Path(root) / "venues" / "raw" / (digest + ".js")).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Venue source changed")
    return raw.decode()


@lru_cache(maxsize=2)
def _native_paths(root, digest):
    return {int(i): path for i, path in re.findall(r'e===(\d+)\?\x60(M[^\x60]+)\x60', _source_text(root, digest))
            if re.fullmatch(r'[MmLlHhVvCcSsQqTtAaZz0-9., eE+\-]+', path)}


@lru_cache(maxsize=2)
def _wall_rows(root, digest):
    # Read only the Savant CSV literal. Never execute the archived script.
    raw = _source_text(root, digest)
    header = 'venue_id,venue_name_short,park,angle,fence_height,fence_distance,'
    start = raw.index(header)
    table = raw[start:raw.index(chr(96), start)]
    parks = {}
    for row in csv.DictReader(io.StringIO(table)):
        parks.setdefault(int(row['venue_id']), []).append(row)
    return parks


def _sampled(rows, dims):
    points = sorted((int(r['angle']), float(r['fence_distance']), float(r['fence_height'])) for r in rows)
    if [a for a, _, _ in points] != list(range(-45, 46)):
        raise ValueError("Incomplete or duplicate fence bearings")
    if not all(200 < d < 550 and 0 < h < 70 for _, d, h in points):
        raise ValueError("Invalid fence samples")
    # The embedded table has no year column. Require agreement with the
    # season-specific summary, including both alleys and the extrema.
    for field, index, maximum in [('distance_', 1, 'deepest'), ('height_', 2, 'highest')]:
        refs = dict(lf_line=0, lf_gap=27, cf=45, rf_gap=63, rf_line=90)
        values = {k: points[i][index] for k, i in refs.items()}
        values[maximum] = max(p[index] for p in points)
        if not all(math.isclose(v, float(dims[field+k]), abs_tol=.01) for k, v in values.items()):
            raise ValueError("Incompatible seasonal dimensions")
    # Quarter-degree rays intersect the chord between adjacent source points.
    step = math.radians(1)
    radii = []
    for (_, a, _), (_, b, _) in zip(points, points[1:]):
        for j in range(4):
            t = step*j/4
            radii.append(round(a*b*math.sin(step)/(b*math.sin(step-t)+a*math.sin(t)), 4))
    radii.append(round(points[-1][1], 4))
    return dict(radii_ft=radii, heights_ft=[h for _, _, h in points],
                deepest_error_ft=round(max(radii)-float(dims['distance_deepest']), 4))


def calibrate(path, dims):
    """Outer fair boundary from LF to RF, sampled every quarter degree."""
    edges = []
    for line in path_polylines(path):
        for (x, y), (xx, yy) in zip(line, line[1:] + line[:1]):
            if not all(map(math.isfinite, (x, y, xx, yy))):
                raise ValueError("Invalid outline")
            if max(y, yy) > 140:
                edges.append((x, y, xx-x, yy-y))
    radii = []
    for i in range(-180, 181):
        a = math.radians(i/4)
        sx, sy = math.sin(a), math.cos(a)
        radius = 0
        for x, y, dx, dy in edges:
            det = sx*dy - sy*dx
            if abs(det) < 1e-9:
                continue
            t = (x*sy - y*sx)/det
            if -1e-8 <= t <= 1+1e-8:
                radius = max(radius, (x*dy-y*dx)/det)
        if not 200 < radius < 550:
            raise ValueError("Missing or implausible outfield intersection")
        radii.append(radius)
    anchors = [float(dims['distance_'+key]) for key in ('lf_line', 'cf', 'rf_line')]
    deepest = float(dims['distance_deepest'])
    if not max(anchors) <= deepest < 550:
        raise ValueError("Invalid maximum distance")
    errors = [radii[i*180]-target for i, target in enumerate(anchors)]
    if not all(math.isfinite(e) and abs(e) < 15 for e in errors):
        raise ValueError("Source mismatch too large for interpolation")
    # Interpolate the bias, not the fence. Preserve the source's local corners.
    # Gap bearings are unknown, so do not invent anchors at +/-22.5 degrees.
    knots = [(0, errors[0]), (180, errors[1]), (360, errors[2])]
    # Preserve a distinct alley at the *existing* peak. Its bearing is an
    # estimate from the source, never an independently measured angle.
    peak = radii.index(max(radii))
    if min(abs(peak-j) for j, _ in knots) >= 12:
        knots.append((peak, radii[peak]-deepest))
        knots.sort()
    fitted = []
    k = 0
    for i, radius in enumerate(radii):
        if i > knots[k+1][0]:
            k += 1
        left, a = knots[k]
        right, b = knots[k+1]
        t = (i-left)/(right-left)
        w = t*t*(3-2*t)
        fitted.append(round(min(deepest, radius-a*(1-w)-b*w), 3))
    if any(abs(a-b) > 10 for a, b in zip(fitted, fitted[1:])):
        raise ValueError("Discontinuous field boundary")
    return dict(radii_ft=fitted, source_errors_ft=[round(e, 4) for e in errors],
                deepest_error_ft=round(max(fitted)-deepest, 3))


@lru_cache(maxsize=64)
def _profile(version, year, venue_id, root):
    manifest = load_sources()
    if manifest['version'] != version:
        return FALLBACK
    row = next((g for g in manifest['geometries'][str(year)] if g['venue_id'] == venue_id), None)
    if not row:
        return FALLBACK
    if row['geometry_year'] != year or row['state'] == 'historical_geometry_unverified':
        return dict(FALLBACK, fallback_reason='unverified_year')
    dims = row.get('dimensions')
    digest = (row.get('source') or {}).get('sha256')
    if digest and dims and dims.get('season_id') == year and dims.get('venue_id') == venue_id:
        try:
            fit = _sampled(_wall_rows(root, digest)[venue_id], dims)
            return dict(name=row['name'], venue_id=venue_id, year=year, state='sampled',
                        source_sha256=digest, **fit)
        except (OSError, KeyError, TypeError, ValueError, OverflowError, csv.Error):
            # The independently checked SVG fit remains available without heights.
            pass
    if row['state'] not in (
            'source_checked_pending_user_alignment', 'source_anchor_mismatch'):
        return FALLBACK
    shape = row['outline_path']
    if not shape and row['state'] == 'source_anchor_mismatch':
        if row['source_family'] == 'native_feet_helper':
            shape = _native_paths(root, row['source']['sha256']).get(venue_id)
        elif row['source_family'] == 'official_svg_aZ_transform':
            shape = row['reference_outline_path']
    if not shape:
        return FALLBACK
    fit = calibrate(shape, row['dimensions'])
    return dict(name=row['name'], venue_id=venue_id, year=year, state='estimated',
                fallback_reason='unverified_samples', **fit)


def replay_venue(year, game_pk):
    try:
        manifest = load_sources()
        game = manifest['years'][str(year)]['games'][str(game_pk)]
        return _profile(manifest['version'], year, int(game['venue_id']), str(settings.data_dir))
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        return FALLBACK
