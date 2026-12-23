"""Bounded, resumable MLB source retrieval. No UI or browser."""
import hashlib
import re
from time import monotonic
from urllib.parse import urlsplit
from uuid import UUID

import requests

from app.services.motion_lab import folder, load, save


def download(pid, row):
    key = str(UUID(row['id']))
    page = 'https://baseballsavant.mlb.com/sporty-videos?playId=' + key
    if page != row['url']:
        raise ValueError('Unexpected source identity')
    directory = folder(pid)/'clips'
    directory.mkdir(exist_ok=True)
    video = directory/(key+'.mp4')
    meta = video.with_suffix('.json')
    cached = load(meta)
    if cached and cached['source'] == page and video.is_file():
        if hashlib.sha256(video.read_bytes()).hexdigest() == cached['sha256']:
            return video, cached
    response = requests.get(page, timeout=(5, 12), allow_redirects=False)
    response.raise_for_status()
    urls = {u for u in re.findall(r'https://[^\s"<>]+\.mp4', response.text)
            if (urlsplit(u).hostname or '').endswith('.mlb.com')}
    if len(urls) != 1:
        raise ValueError('Missing or ambiguous source video')
    url = urls.pop()
    partial = video.with_suffix('.part')
    start = monotonic()
    digest = hashlib.sha256()
    with requests.get(url, timeout=(5, 12), stream=True, allow_redirects=False) as stream:
        stream.raise_for_status()
        with partial.open('wb') as handle:
            for chunk in stream.iter_content(262144):
                if handle.tell() == 0 and chunk[4:8] != b'ftyp':
                    raise ValueError('Expected MP4')
                if handle.tell()+len(chunk) > 40*1024*1024 or monotonic()-start > 35:
                    raise ValueError('Clip exceeds download budget')
                digest.update(chunk)
                handle.write(chunk)
    if not partial.stat().st_size:
        raise ValueError('Empty video')
    partial.replace(video)
    source = dict(source=page, url=url, sha256=digest.hexdigest(), bytes=video.stat().st_size)
    save(meta, source)
    return video, source
