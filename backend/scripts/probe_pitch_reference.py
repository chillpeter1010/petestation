"""Offline 2D reference only. Select a single shot and one pitcher's crop.

Use encoded frame numbers, never infer physical time from a slow-motion edit.
No player assignment, release detection, or writes to the motion lab.
"""
import argparse
import json
from pathlib import Path

from extract_pitch_video_pose import IMPORTANT, NAMES
from motion_lab_pose import MODEL_HASH, cv2, detector, mp, np, sha


def measure(args):
    cap = cv2.VideoCapture(str(args.clip))
    frames = []
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        w, h = int(cap.get(3)), int(cap.get(4))
        x, y, width, height = args.crop or (0, 0, w, h)
        if not cap.isOpened() or not fps > 0 or min(width, height) <= 0:
            raise ValueError("Invalid video or crop")
        if min(x, y) < 0 or x + width > w or y + height > h:
            raise ValueError("Crop outside video")
        if not 0 <= args.start < args.end <= int(cap.get(cv2.CAP_PROP_FRAME_COUNT)):
            raise ValueError("Expected a nonempty [start, end) frame window")
        cap.set(cv2.CAP_PROP_POS_FRAMES, args.start)
        with detector(True) as model:
            for i in range(args.start, args.end):
                ok, image = cap.read()
                if not ok:
                    raise ValueError(f"Short decode at {i}")
                rgb = cv2.cvtColor(image[y:y+height, x:x+width], cv2.COLOR_BGR2RGB)
                result = model.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), round(i*1000/fps))
                if len(result.pose_landmarks) != 1:
                    continue
                body = result.pose_landmarks[0]
                joints = np.array([[p.x*width, p.y*height, min(p.presence, p.visibility)] for p in body])
                frames.append((i, joints))
    finally:
        cap.release()

    # A clockwise camera roll is positive in image coordinates (Y down).
    angle = np.deg2rad(args.roll_deg)
    undo = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    shoulder = 12 if args.hand == "R" else 11
    arm = [shoulder, shoulder+2, shoulder+4]
    rows, spans = [], []
    previous = None
    for i, joints in frames:
        visible = ((joints[:, 2] >= .65) & (joints[:, 0] >= 0) & (joints[:, 0] < width)
                   & (joints[:, 1] >= 0) & (joints[:, 1] < height))
        if not visible[[11, 12, 23, 24, *arm]].all():
            continue
        xy = joints[:, :2]
        relative = (xy - xy[[23, 24]].mean(0)) @ undo
        span = np.linalg.norm(relative[[11, 12]].mean(0))
        if span < 20:
            continue
        spans.append(float(span))
        hand = relative[arm[-1]]
        # Reject discontinuities instead of treating a lost wrist as peak speed.
        step = None
        if previous is not None and previous[0] == i-1:
            delta = np.linalg.norm(hand-previous[1]) / ((span+previous[2])/2)
            if delta <= .6 and .8 <= span/previous[2] <= 1.25:
                step = round(float(delta), 4)
        previous = i, hand, span
        rows.append(dict(frame=i, torso_px=round(float(span), 2),
                         wrist_step_torsos=step,
                         hip_relative_px={NAMES[k]: [*relative[k].round(2).tolist(), round(float(joints[k, 2]), 3)]
                                          for k in IMPORTANT if visible[k]}))
    return dict(mode="offline_reference_2d_v1", view=args.view, hand=args.hand, fps=fps,
                source_sha256=sha(args.clip), model_sha256=MODEL_HASH, crop=[x, y, width, height],
                roll_deg=args.roll_deg, window=[args.start, args.end], detected=len(frames),
                candidates=len(rows), median_torso_px=round(float(np.median(spans)), 1) if spans else None,
                valid_steps=sum(row["wrist_step_torsos"] is not None for row in rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--view", choices=["catcher", "side", "oblique"], required=True)
    parser.add_argument("--hand", choices=["L", "R"], required=True)
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--roll-deg", type=float, default=0)
    args = parser.parse_args()
    report = measure(args)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, allow_nan=False)
    print({k: v for k, v in report.items() if k != "rows"})
