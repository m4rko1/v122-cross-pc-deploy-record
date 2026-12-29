r"""P-09 修正：带断点续传与二进制头完整性校验的 3D 模型下载/本地校验脚本。
替代易挂起的 Python urllib 流式下载；替代未校验长度的直接落盘。
核心规则（全部来自实测）：
1. 先用 curl 下载到 `<name>.part`：`curl -L -sS --max-time 240 --retry 3 --retry-all-errors`，断点续传加 `-C -`。
2. GLB 校验：前 12 字节 `<4sII` -> magic==b'glTF'、version==2、declared_len == 实际文件字节数，才 os.replace 为正式文件。
3. 读 GLB 第 1 个 chunk（`<I4s`）解析 JSON，统计 mesh/vertex/triangle/image 数。
4. `.obj` 下载文件若以 `PK\x03\x04` 开头则是 ZIP 包（混元 3D 实测如此），须改后缀 .zip 并解压而非当 OBJ 文本。
也可仅做本地离线校验：`python download_and_verify_glb.py --verify-only <file>`。
"""
import argparse
import json
import os
import pathlib
import struct
import subprocess
import zipfile


def inspect_glb_bytes_head(path: pathlib.Path) -> dict:
    size = path.stat().st_size
    with open(path, "rb") as f:
        head = f.read(12)
        if len(head) < 12:
            raise ValueError(f"file too small ({size} bytes): {path}")
        magic, ver, declared_len = struct.unpack("<4sII", head)
        if magic != b"glTF":
            raise ValueError(f"bad GLB magic {magic!r}: {path}")
        if ver != 2:
            raise ValueError(f"unexpected GLB version {ver}: {path}")
        if declared_len != size:
            raise ValueError(f"truncated GLB: header declared {declared_len}, actual {size}")
        clen, ctype = struct.unpack("<I4s", f.read(8))
        if ctype != b"JSON":
            raise ValueError(f"first chunk type {ctype!r} is not JSON")
        gltf = json.loads(f.read(clen).decode("utf-8"))
    acc = gltf.get("accessors", [])
    prims = [pr for m in gltf.get("meshes", []) for pr in m.get("primitives", [])]
    verts = sum(acc[p["attributes"]["POSITION"]]["count"] for p in prims if "POSITION" in p.get("attributes", {}))
    tris = sum(acc[p["indices"]]["count"] // 3 for p in prims if "indices" in p)
    return {
        "file": str(path), "bytes": size, "version": ver,
        "meshes": len(gltf.get("meshes", [])), "vertices": verts, "triangles": tris,
        "images": len(gltf.get("images", [])), "extensionsUsed": gltf.get("extensionsUsed", []),
    }


def handle_obj_payload(path: pathlib.Path, extract_dir: pathlib.Path | None = None) -> dict:
    with open(path, "rb") as f:
        magic = f.read(4)
    if magic == b"PK\x03\x04":
        info = {"is_zip": True, "files": []}
        with zipfile.ZipFile(path) as z:
            info["files"] = [(i.filename, i.file_size) for i in z.infolist()]
            if extract_dir:
                extract_dir.mkdir(parents=True, exist_ok=True)
                z.extractall(extract_dir)
        return info
    return {"is_zip": False}


def download_verified(url: str, dest: pathlib.Path, kind: str = "glb") -> dict:
    part = dest.with_name(dest.name + ".part")
    for attempt in range(4):
        cmd = ["curl", "-L", "-sS", "--max-time", "240", "--retry", "3", "--retry-all-errors"]
        if part.exists() and part.stat().st_size > 0:
            cmd += ["-C", "-"]
        subprocess.run(cmd + ["-o", str(part), url], capture_output=True, text=True)
        try:
            if kind == "glb":
                stats = inspect_glb_bytes_head(part)
                os.replace(part, dest)
                stats["file"] = str(dest)
                return stats
            os.replace(part, dest)
            res = handle_obj_payload(dest)
            if res["is_zip"]:
                zdest = dest.with_suffix(".zip")
                os.replace(dest, zdest)
                res["saved_as"] = str(zdest)
            return res
        except ValueError as e:
            print(f"attempt {attempt} verify failed: {e}")
    raise RuntimeError(f"failed to download complete file to {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="签名下载 URL")
    ap.add_argument("--dest", help="目标保存路径")
    ap.add_argument("--kind", choices=["glb", "obj"], default="glb")
    ap.add_argument("--verify-only", help="仅离线校验已下载本地文件并打印结果")
    a = ap.parse_args()
    if a.verify_only:
        p = pathlib.Path(a.verify_only)
        if p.read_bytes()[:4] == b"glTF":
            print(json.dumps(inspect_glb_bytes_head(p), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(handle_obj_payload(p), ensure_ascii=False, indent=2))
    elif a.url and a.dest:
        print(json.dumps(download_verified(a.url, pathlib.Path(a.dest), a.kind), ensure_ascii=False, indent=2))
    else:
        ap.error("either --verify-only or (--url and --dest) is required")
