"""Verify the frozen Ballpark art v1 inputs, or check its local recovery ZIP independently."""

import argparse
import hashlib
import json
import math
import struct
from itertools import combinations
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "data/sample/petehub_ballpark_art_assets_v1.json"
ARCHIVE = ROOT / "output/ballpark/art-baseline-v1/snapshot.zip"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(name, data):
    # Git may store LF and check out CRLF. Never normalize binary or builder inputs.
    if name.endswith((".ts", ".mjs", ".json", ".py", ".md", ".vue")):
        data = data.replace(b"\r\n", b"\n")
    return digest(data)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_person(blob, rig):
    """Read only the packed, non-interleaved v1 GLB. No renderer or image decoding."""
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", blob)
    require((magic, version, size, kind) == (b"glTF", 2, len(blob), b"JSON"), "GLB header")
    gltf = json.loads(blob[20:20 + length])
    binary = memoryview(blob)[28 + length:]
    nodes = gltf["nodes"]
    skin, = gltf["skins"]
    parents = {c: node["name"] for node in nodes for c in node.get("children", [])}
    hierarchy = [[nodes[n]["name"], parents[n]] for n in skin["joints"]]
    require(len(hierarchy) == 65 and hierarchy == rig["skeleton"], "joint order or parent changed")
    require(not gltf.get("animations"), "unexpected embedded motion")

    def stream(index, shape, component, fmt):
        a = gltf["accessors"][index]
        view = gltf["bufferViews"][a["bufferView"]]
        require((a["type"], a["componentType"]) == (shape, component), f"accessor {index}")
        require(not view.get("byteStride") and "sparse" not in a, "expected dense v1 layout")
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        stop = start + a["count"] * struct.calcsize("<" + fmt)
        require(stop <= view.get("byteOffset", 0) + view["byteLength"], "accessor bounds")
        return list(struct.iter_unpack("<" + fmt, binary[start:stop]))

    matrices = stream(skin["inverseBindMatrices"], "MAT4", 5126, "16f")
    require(len(matrices) == 65 and all(math.isfinite(v) for m in matrices for v in m), "bind")
    transforms = [{k: nodes[n][k] for k in ("translation", "rotation", "scale", "matrix")
                   if k in nodes[n]} for n in skin["joints"]]
    materials = [m["name"] for m in gltf["materials"]]
    shared = {"skin", "uniform_jersey", "uniform_cuff", "uniform_pants", "socks"}
    surfaces, layouts, vertices = {}, set(), set()
    triangles = 0
    for node in nodes:
        if "mesh" not in node:
            continue
        require(node["skin"] == 0, node["name"])
        for part in gltf["meshes"][node["mesh"]]["primitives"]:
            name = materials[part["material"]]
            attr = part["attributes"]
            layout = tuple(attr[key] for key in ("POSITION", "NORMAL", "JOINTS_0", "WEIGHTS_0"))
            indices = stream(part["indices"], "SCALAR", 5123, "H")
            count = gltf["accessors"][layout[0]]["count"]
            require(len(indices) % 3 == 0 and max(indices)[0] < count, name)
            triangles += len(indices) // 3
            if name in shared:
                layouts.add(layout)
                surfaces[name] = {i for i, in indices}
            if layout in vertices:
                continue
            vertices.add(layout)
            joints = stream(attr["JOINTS_0"], "VEC4", 5121, "4B")
            weights = stream(attr["WEIGHTS_0"], "VEC4", 5126, "4f")
            require(len(joints) == len(weights) == count and max(map(max, joints)) < 65, name)
            require(all(min(w) >= 0 and abs(sum(w) - 1) < 1e-5 for w in weights), name)
    require(len(layouts) == 1 and shared == surfaces.keys(), "garment attributes split")
    seams = {a + "/" + b: len(common) for a, b in combinations(sorted(shared), 2)
             if (common := surfaces[a] & surfaces[b])}
    require(len(seams) == 5 and sum(seams.values()) == 391, "seam topology")
    return {
        "jointOrder": rig["id"], "localTrsSha256": digest(json.dumps(transforms, sort_keys=True).encode()),
        "inverseBindSha256": digest(b"".join(struct.pack("<16f", *m) for m in matrices)),
        "materials": materials, "triangles": triangles, "sharedAccessors": list(next(iter(layouts))),
        "seamVertices": seams, "influences": 4, "weightSumTolerance": 1e-5,
    }


def verify(read, contract):
    for name, expected in contract["files"].items():
        require(fingerprint(name, read(name)) == expected, f"v1 content differs: {name}")
    person = json.loads(read("data/sample/petehub_ballpark_person_v1.json"))
    rig = json.loads(read("data/sample/petehub_ballpark_person_rig_v1.json"))
    blob = read(person["runtime"])
    require(digest(blob) == person["sha256"] == rig["glb_sha256"], "person asset version")
    require(inspect_person(blob, rig) == contract["model"], "bind or topology mismatch")
    require(fingerprint(rig["recipe"], read(rig["recipe"])) == rig["recipe_sha256_lf"], "rig recipe")
    for name, expected in person["source_hashes"].items():
        require(digest(read(person["editable_source"].rsplit("/", 1)[0] + "/" + name)) == expected, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--pack", action="store_true", help="Create once, never replace.")
    modes.add_argument("--archive", action="store_true", help="Check ZIP against the pinned manifest.")
    args = parser.parse_args()
    manifest = (ROOT / MANIFEST).read_bytes()
    contract = json.loads(manifest)
    paths = [*contract["files"], MANIFEST]
    if not args.archive:
        verify(lambda name: (ROOT / name).read_bytes(), contract)
    if args.pack:
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(ARCHIVE, "x", compression=ZIP_DEFLATED) as archive:
            for name in paths:
                source = (ROOT / name).resolve()
                require(source.is_relative_to(ROOT) and source.is_file(), name)
                archive.write(source, name)
    if args.archive or args.pack:
        with ZipFile(ARCHIVE) as archive:
            require(sorted(archive.namelist()) == sorted(paths), "unexpected archive members")
            require(fingerprint(MANIFEST, archive.read(MANIFEST)) == fingerprint(MANIFEST, manifest), MANIFEST)
            verify(archive.read, contract)
    print(f"Ballpark art v1: {len(paths)} files, 65 joints, 5 seams. Source data only.")


if __name__ == "__main__":
    main()
