"""Official event-level direction membership; never download during a page request.

Savant does not export direction in its standard pitch CSV. Export each hfPull
partition and join its membership by event identity plus batter, not by hc bins.
"""
from functools import lru_cache
from pathlib import Path
import pandas as pd

from app.core.config import settings

EVENT_KEYS = ['game_pk', 'at_bat_number', 'pitch_number', 'batter']
DIRECTIONS = {'Pull': 'Pull', 'Straight': 'Straightaway', 'Oppo': 'Opposite'}
TYPE_FILTERS = {'GB': {'ground_ball'}, 'AIR': {'fly_ball', 'line_drive', 'popup'},
                'FB': {'fly_ball'}, 'LD': {'line_drive'}, 'PU': {'popup'}}
BATTED_FILTERS = {'All', *TYPE_FILTERS, *DIRECTIONS,
                  *(f'{direction} {kind}' for direction in DIRECTIONS for kind in ['GB', 'AIR'])}


def direction_path(year, data_dir=None):
    return Path(data_dir or settings.data_dir) / 'Batter/direction' / str(year) / 'events.csv.gz'


@lru_cache(maxsize=6)
def _read_labels(path, modified, size):
    labels = pd.read_csv(path)
    if labels.duplicated(EVENT_KEYS).any() or not labels.direction.isin(DIRECTIONS).all():
        raise ValueError('Invalid official direction event identity/label')
    return labels.set_index(EVENT_KEYS).direction


def attach_directions(rows, year, data_dir=None):
    frame = rows.copy()
    frame['batted_direction'] = None
    path = direction_path(year, data_dir)
    if frame.empty or not path.exists():
        return frame
    stat = path.stat()
    labels = _read_labels(str(path), stat.st_mtime_ns, stat.st_size)
    # Reindex instead of merge to preserve input row order/count, even with duplicates.
    frame['batted_direction'] = labels.reindex(pd.MultiIndex.from_frame(frame[EVENT_KEYS])).to_numpy()
    return frame


def batted_ball_mask(rows, selections):
    """OR within each checkbox group; AND across Type, Direction and Cross groups."""
    mask = rows.is_in_play.copy()
    types = set(selections) & TYPE_FILTERS.keys()
    if types:
        mask &= rows.bb_type.isin(set().union(*(TYPE_FILTERS[key] for key in types)))
    directions = set(selections) & DIRECTIONS.keys()
    crosses = [key.split(' ') for key in selections if ' ' in key]
    if directions or crosses:
        values = rows.get('batted_direction', pd.Series(None, index=rows.index, dtype=object))
        if directions:
            mask &= values.isin(directions)
        if crosses:
            cross_mask = pd.Series(False, index=rows.index)
            for direction, kind in crosses:
                cross_mask |= values.eq(direction) & rows.bb_type.isin(TYPE_FILTERS[kind])
            mask &= cross_mask
    return mask
