"""Two-pass, centre-field-only 2D measurement. Never labels a release from a clock."""
from time import monotonic

from extract_pitch_video_pose import MODEL, cv2, mp, np, sha
from pitch_motion_tracking import MoundTrack, shirt_histogram
from probe_pitch_arm_consensus import CROPS, detect_frame

MODEL_HASH = sha(MODEL)
VERSION = 'mound-arm-v2'
cv2.setNumThreads(1)


def detector(video):
    return mp.tasks.vision.PoseLandmarker.create_from_options(
        mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO if video else mp.tasks.vision.RunningMode.IMAGE,
            num_poses=2, min_pose_detection_confidence=.35 if video else .25,
            min_pose_presence_confidence=.35 if video else .25))


def scan(cap, w, h, fps, count):
    step = max(1, round(fps / 15))
    x0, y0, x1 = int(.13*w), int(.23*h), int(.59*w)
    lock = MoundTrack(w, h)
    shots, prev, shot = [], None, 0
    start = monotonic()
    with detector(True) as model:
        for i in range(0, count, step):
            if monotonic()-start > 43:
                raise TimeoutError('Coarse pass exceeded budget')
            ok, frame = cap.read()
            if not ok:
                raise ValueError('Short decode')
            for _ in range(step-1):
                cap.grab()
            # Break at scene changes. A new segment must acquire a new mound seed.
            tiny = cv2.resize(frame, (40, 24))
            if prev is not None and cv2.absdiff(tiny, prev).mean() > 32:
                lock, shot = MoundTrack(w, h), shot+1
            prev = tiny
            rgb = cv2.cvtColor(frame[y0:, x0:x1], cv2.COLOR_BGR2RGB)
            result = model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                            round(i*1000/fps))
            candidates = []
            for body in result.pose_landmarks:
                xy = np.array([[x0+p.x*(x1-x0), y0+p.y*(h-y0)] for p in body])
                conf = [min(p.presence, p.visibility) for p in body]
                candidates.append(dict(image=xy, confidence=conf, histogram=shirt_histogram(frame, xy)))
            match = lock.choose(candidates, i/fps)
            if match is None:
                continue
            c = candidates[match[0]]
            shots.append(dict(frame=i, shot=shot, t=round(i/fps, 5),
                              xy=c['image'].round(1).tolist(), conf=np.round(c['confidence'], 3).tolist()))
    return shots


def windows(frames, hand):
    # Only accept a sustained lift followed by a return toward the standing
    # ankle height within one shot. Never join across long tracking gaps.
    lead, rear = (28, 27) if hand == 'L' else (27, 28)
    runs = []
    for f in frames:
        if not runs or f['shot'] != runs[-1][-1]['shot'] or f['t']-runs[-1][-1]['t'] > .21:
            runs.append([])
        runs[-1].append(f)
    events = []
    for run in runs:
        values = []
        for f in run:
            p = np.asarray(f['xy'])
            scale = np.linalg.norm(p[[11,12]].mean(0)-p[[23,24]].mean(0))
            if min(f['conf'][j] for j in (lead, rear, 11, 12, 23, 24)) < .45 or scale < 1:
                continue
            values.append((f, float((p[rear,1]-p[lead,1])/scale)))
        for j, (peak, lift) in enumerate(values):
            if lift < .60:
                continue
            near = [(f,v) for f,v in values if abs(f['t']-peak['t']) < .32]
            if max(near, key=lambda pair:pair[1])[0] is not peak:
                continue
            if sum(v > .22 for _,v in near) < 2:
                continue
            prior = [f for f,v in values[:j] if peak['t']-f['t'] < 1.25 and abs(v) < .20]
            landed = [f for f,v in values[j+1:] if .10 < f['t']-peak['t'] < 1.05 and v < .17]
            if not prior or not landed:
                continue
            plant = landed[0]
            if plant['t']-peak['t'] < .20 or run[-1]['t']-plant['t'] < .16:
                continue
            events.append(dict(start=prior[-1]['t'], lift=peak['t'], ankleReturn=plant['t'],
                               end=min(run[-1]['t'], plant['t']+.70), shot=peak['shot'],
                               ankleRiseTorso=round(lift, 3)))
    return events


def refine(cap, w, h, fps, event, hand):
    # Search the movement after the landing proxy. No alignment to video start.
    first = round((event['ankleReturn']+.11)*fps)
    last = round(event['end']*fps)
    if not cap.set(cv2.CAP_PROP_POS_FRAMES, first):
        raise ValueError('Seek failed')
    tracks = {(i, flip): MoundTrack(w,h) for i in range(len(CROPS)) for flip in (False,True)}
    arms = []
    start = monotonic()
    with detector(False) as model:
        for i in range(first, last+1):
            if monotonic()-start > 40:
                raise TimeoutError('Arm pass exceeded budget')
            ok, frame = cap.read()
            if not ok:
                break
            result = detect_frame(frame, model, tracks, i/fps, hand == 'L')
            arms.append(dict(frame=i, t=round(i/fps, 5), arm=result))
    return arms


def measure(video, hand):
    cap = cv2.VideoCapture(str(video))
    try:
        w,h = [int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)]
        fps, count = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if not (15 <= fps <= 125 and 0 < count <= 20*fps and w > h):
            raise ValueError('Unsupported clip')
        frames = scan(cap, w, h, fps, count)
        events = windows(frames, hand)
        result = dict(version=VERSION, model=MODEL_HASH, fps=fps, size=[w,h], frames=frames, events=events,
                      release=None, reviewed=False, arms=[], measures={})
        if len(events) != 1:
            result['reason'] = 'ambiguous' if events else 'no-continuous-lift'
            return result
        event = events[0]
        arms = refine(cap,w,h,fps,event,hand)
        result['arms'] = arms
        result['measures'] = dict(liftToReturn=round(event['ankleReturn']-event['lift'], 4),
                                  ankleRiseTorso=event['ankleRiseTorso'])
        return arm_metrics(result, hand)
    finally:
        cap.release()


def arm_metrics(result, hand):
    # Rear broadcast only. Reject the downswing, wrong side and bent
    # forearm. These observations cannot establish a release timestamp.
    w = result['size'][0]
    arms = result['arms']
    direction = -1 if hand == 'L' else 1
    candidates = []
    for a in arms:
        if not a['arm']:
            continue
        shoulder, elbow, wrist = np.array(a['arm']['pixels'])
        u,v = elbow-shoulder, wrist-elbow
        if (direction*u[0] < .018*w or direction*v[0] < 0 or wrist[1] > shoulder[1]
                or min(np.linalg.norm(u), np.linalg.norm(v)) < w*.014 or u@v < 0):
            continue
        angle = float(np.degrees(np.arctan2(-u[1], abs(u[0]))))
        candidates.append((a['frame'], float(np.linalg.norm(wrist-shoulder)), angle, a['t']))
    supported = [p for p in candidates if any(abs(q[0]-p[0])==1 and abs(q[2]-p[2])<20 for q in candidates)]
    if supported:
        frame, _, angle, time = max(supported,key=lambda item:item[1])
        result['armFrame'] = frame
        result['measures']['upperArm2D'] = round(angle,2)
        result['measures']['liftToArm'] = round(time-result['events'][0]['lift'],4)
    result['reason'] = 'candidate' if supported else 'partial'
    return result
