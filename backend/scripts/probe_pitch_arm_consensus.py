"""Offline throwing-arm candidates for a short centre-field broadcast segment.

Use the existing pose-tools environment and a local clip matching the given
play ID. Review candidates only. No release time, depth or identity inferred.
"""
import argparse
import hashlib
import json
from pathlib import Path

import duckdb

from extract_pitch_video_pose import MODEL, ROOT, cv2, mp, np
from pitch_motion_tracking import MoundTrack, shirt_histogram


# x, y and side in a 1280 x 720 reference frame. Each crop gets one vote per
# orientation, regardless of how many people the detector returns.
CROPS = [(235, 170, 500), (200, 120, 560), (272, 223, 420)]


def consensus(votes, width):
    if len(votes) < 4:
        return None
    arms = np.stack([arm for _, _, arm in votes])
    center = np.median(arms, axis=0)
    errors = np.linalg.norm(arms - center, axis=2).max(axis=1)
    keep = errors <= width * .013
    support = [v for v, ok in zip(votes, keep) if ok]
    if (len(support) < 4 or len({v[0] for v in support}) < 2
            or len({v[1] for v in support}) != 2):
        return None
    return dict(pixels=np.median(arms[keep], axis=0).round(1).tolist(),
                support=len(support), maxDeviationPx=round(float(errors[keep].max()), 1))


def select_person(track, candidates, time):
    selected = track.choose(candidates, time)
    if selected is not None:
        return candidates[selected[0]]
    # A turning torso can lose the shirt-colour match. Allow a single near
    # candidate to vote, but never update the identity anchor from that vote.
    if track.previous is None or time-track.last_time > .25:
        return None
    nearby = []
    for person in candidates:
        xy = person['image'] / track.size
        hip = xy[[23, 24]].mean(axis=0)
        length = np.linalg.norm(xy[[11, 12]].mean(axis=0)-hip)
        if (min(person['confidence'][23:25]) >= .7 and
                np.linalg.norm(hip-track.previous) < .045 and
                .7*track.torso < length < 1.3*track.torso):
            nearby.append(person)
    return nearby[0] if len(nearby) == 1 else None


def detect_frame(frame, detector, tracks, time, left):
    h, w = frame.shape[:2]
    votes = []
    for index, (x, y, size) in enumerate(CROPS):
        x0, x1 = int(x*w/1280), int((x+size)*w/1280)
        y0, y1 = int(y*h/720), int((y+size)*h/720)
        crop = frame[y0:y1, x0:x1]
        for flip in (False, True):
            rgb = cv2.cvtColor(cv2.flip(crop, 1) if flip else crop, cv2.COLOR_BGR2RGB)
            result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            candidates = []
            for body in result.pose_landmarks:
                xy = np.array([[x0+(1-p.x if flip else p.x)*(x1-x0),
                                y0+p.y*(y1-y0)] for p in body])
                confidence = np.array([min(p.visibility, p.presence) for p in body])
                candidates.append(dict(image=xy, confidence=confidence,
                                       histogram=shirt_histogram(frame, xy)))
            person = select_person(tracks[index, flip], candidates, time)
            if person is None:
                continue
            joints = [11, 13, 15] if left != flip else [12, 14, 16]
            if person['confidence'][joints].min() >= .55:
                votes.append((index, flip, person['image'][joints]))
    return consensus(votes, w)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('play_id')
    parser.add_argument('first', type=int)
    parser.add_argument('last', type=int)
    parser.add_argument('output', type=Path)
    parser.add_argument('--year', type=int, default=2026)
    args = parser.parse_args()
    if not 0 <= args.first <= args.last < args.first + 90:
        parser.error('Select a window of 1 to 90 frames')
    db = ROOT / f'data/MLB{args.year}/mlb_{args.year}.duckdb'
    with duckdb.connect(str(db), read_only=True) as conn:
        records = conn.execute("""
            select distinct game_pk, at_bat_number, pitch_number, p.pitcher, p.p_throws, v.video_url
            from pitches p join pitch_play_lookup v using(game_pk, at_bat_number, pitch_number)
            where v.play_id = ? and p.pitcher = v.pitcher
        """, [args.play_id]).fetchall()
    if len(records) != 1 or records[0][4] not in ('L', 'R'):
        parser.error('Expected one known pitch and throwing hand')
    game, pa, pitch, pitcher, hand, url = records[0]
    video = cv2.VideoCapture(str(args.video))
    frames = []
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not fps or args.last >= video.get(cv2.CAP_PROP_FRAME_COUNT):
            parser.error('Cannot decode requested range')
        w, h = int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
        tracks = {(i, flip): MoundTrack(w, h) for i in range(len(CROPS)) for flip in (False, True)}
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)), num_poses=2,
            min_pose_detection_confidence=.25, min_pose_presence_confidence=.25)
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as detector:
            if not video.set(cv2.CAP_PROP_POS_FRAMES, args.first):
                raise ValueError('Cannot seek to source frame')
            for i in range(args.first, args.last+1):
                ok, frame = video.read()
                if not ok:
                    raise ValueError(f'Missing source frame {i}')
                arm = detect_frame(frame, detector, tracks, i/fps, hand == 'L')
                frames.append(dict(frame=i, seconds=round(i/fps, 6), arm=arm))
    finally:
        video.release()
    report = dict(version='pitch_arm_consensus_v1', playId=args.play_id, source=url,
                  gamePk=game, atBat=pa, pitch=pitch, pitcher=pitcher, hand=hand,
                  videoSha256=hashlib.sha256(args.video.read_bytes()).hexdigest(),
                  modelSha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                  size=[w, h], fps=fps, joints=['shoulder', 'elbow', 'wrist'],
                  identityReviewed=False, releaseFrame=None, frames=frames)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, allow_nan=False)
        stream.write('\n')
    print(sum(f['arm'] is not None for f in frames), 'candidates /', len(frames), 'frames')


if __name__ == '__main__':
    main()
