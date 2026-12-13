"""Read-only GLB material audit for the Linux Casa 48 workflow."""
import argparse
import json
import struct
from pathlib import Path

def audit(path):
    path = Path(path)
    with path.open("rb") as f:
        magic, version, total = struct.unpack("<4sII", f.read(12))
        size, kind = struct.unpack("<I4s", f.read(8))
        if magic != b"glTF" or version != 2 or total != path.stat().st_size or kind != b"JSON" or size > min(total-20, 32*1024*1024):
            raise ValueError("Invalid GLB header")
        d = json.loads(f.read(size))
    textures = d.get("textures", [])
    images = d.get("images", [])
    materials = []
    for i, m in enumerate(d.get("materials", [])):
        p = m.get("pbrMetallicRoughness", {})
        slots = {k: v for k,v in {**p, **m}.items() if k.endswith("Texture") and isinstance(v,dict)}
        refs = []
        for k,v in slots.items():
            idx = v.get("index")
            valid = type(idx) is int and 0 <= idx < len(textures)
            src = textures[idx].get("source") if valid else None
            embedded = type(src) is int and 0 <= src < len(images) and "bufferView" in images[src]
            refs.append({"slot":k,"texture":idx,"valid_texture_index":valid,"embedded_core_image":embedded})
        materials.append({"index":i,"name":m.get("name",""),"slots":refs})
    primitives = [p for mesh in d.get("meshes",[]) for p in mesh.get("primitives",[])]
    return {"file":path.name,"meshes":len(d.get("meshes",[])),"materials":materials,"textures":len(textures),"images":len(images),"primitives":len(primitives),"primitives_with_uv0":sum("TEXCOORD_0" in p.get("attributes",{}) for p in primitives),"limits":"Core glTF material references only; not a full validator or visual quality assessment."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.glb), indent=2, ensure_ascii=False))
