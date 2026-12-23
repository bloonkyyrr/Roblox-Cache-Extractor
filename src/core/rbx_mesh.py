"""Decode Roblox FileMesh (``.mesh``) payloads and write readable OBJ files.

Supported layouts:

* ``1.00`` / ``1.01`` - ASCII text, 1.00 doubles positions.
* ``2.00`` - fixed 12 byte header, 36 or 40 byte vertices.
* ``3.00`` / ``3.01`` - adds the LOD offset table.
* ``4.00`` / ``4.01`` / ``5.00`` / ``5.01`` - 40 byte vertices, skinning
  envelopes and accessory tables.
* ``6.00`` / ``7.00`` - chunked container. Raw ``COREMESH`` version 1 and
  Draco compressed ``COREMESH`` version 2 are decoded (version 2 needs DracoPy).

Only the first (highest detail) LOD is exported. Original mesh bytes are never
modified; callers may keep them as a fallback when decoding fails.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from typing import List, Tuple

try:
    import DracoPy as _DracoPy
except Exception:  # The Draco module is optional at runtime.
    _DracoPy = None

__all__ = [
    "MeshError",
    "MeshVertex",
    "MeshData",
    "read_mesh",
    "export_mesh_obj",
]

VERSION_HEADER_LENGTH = 12
VERTEX_STRIDE_NO_COLOR = 36
VERTEX_STRIDE_COLOR = 40
FACE_SIZE = 12


class MeshError(Exception):
    """Raised when a mesh payload cannot be decoded."""


@dataclass
class MeshVertex:
    """One mesh vertex in Roblox space, with OBJ-ready UV coordinates."""

    x: float
    y: float
    z: float
    nx: float = 0.0
    ny: float = 0.0
    nz: float = 0.0
    u: float = 0.0
    v: float = 0.0


@dataclass
class MeshData:
    """Decoded triangle mesh."""

    version: str
    vertices: List[MeshVertex] = field(default_factory=list)
    faces: List[Tuple[int, int, int]] = field(default_factory=list)


def _split_header(data: bytes) -> Tuple[str, bytes]:
    if len(data) < VERSION_HEADER_LENGTH:
        raise MeshError("mesh data is too short")
    newline = data.find(b"\n")
    if newline < 0:
        raise MeshError("mesh has no version line")
    version = data[:newline].rstrip(b"\r").decode("ascii", "replace").strip()
    if not version.startswith("version "):
        raise MeshError("not a Roblox mesh payload")
    return version, data[newline + 1:]


def _read_text_mesh(body: bytes, version: str) -> MeshData:
    """Decode version 1 ASCII meshes."""
    lines = body.splitlines()
    if not lines:
        raise MeshError("mesh has no face count")
    try:
        face_count = int(lines[0].strip())
    except ValueError as exc:
        raise MeshError("invalid mesh face count") from exc
    if face_count < 0:
        raise MeshError("invalid mesh face count")

    tokens = re.findall(rb"\[([^\]]*)\]", body)
    required = face_count * 9
    if len(tokens) < required:
        raise MeshError("mesh text data is incomplete")

    scale = 0.5 if version == "version 1.00" else 1.0
    vertices: List[MeshVertex] = []
    faces: List[Tuple[int, int, int]] = []
    token_index = 0

    def next_triple() -> Tuple[float, float, float]:
        nonlocal token_index
        if token_index >= len(tokens):
            raise MeshError("mesh text data is incomplete")
        parts = [part.strip() for part in tokens[token_index].split(b",")]
        token_index += 1
        if len(parts) < 3:
            raise MeshError("invalid mesh triple")
        try:
            return float(parts[0]), float(parts[1]), float(parts[2])
        except ValueError as exc:
            raise MeshError("invalid mesh number") from exc

    for _ in range(face_count):
        base = len(vertices)
        for _corner in range(3):
            px, py, pz = next_triple()
            nx, ny, nz = next_triple()
            u, v, _w = next_triple()
            vertices.append(MeshVertex(
                px * scale, py * scale, pz * scale,
                nx, ny, nz, u, 1.0 - v,
            ))
        faces.append((base, base + 1, base + 2))

    return MeshData(version=version, vertices=vertices, faces=faces)


def _read_vertices(
    data: bytes,
    offset: int,
    count: int,
    stride: int,
) -> Tuple[List[MeshVertex], int]:
    if stride not in (VERTEX_STRIDE_NO_COLOR, VERTEX_STRIDE_COLOR):
        raise MeshError(f"invalid mesh vertex stride: {stride}")
    end = offset + count * stride
    if count < 0 or end > len(data):
        raise MeshError("mesh vertex data is truncated")

    fmt = "<3f3f2f4b" + ("4B" if stride == VERTEX_STRIDE_COLOR else "")
    vertices: List[MeshVertex] = []
    for index in range(count):
        start = offset + index * stride
        values = struct.unpack_from(fmt, data, start)
        px, py, pz, nx, ny, nz, u, v = values[:8]
        vertices.append(MeshVertex(px, py, pz, nx, ny, nz, u, 1.0 - v))
    return vertices, end


def _read_faces(
    data: bytes,
    offset: int,
    count: int,
    vertex_count: int,
) -> Tuple[List[Tuple[int, int, int]], int]:
    end = offset + count * FACE_SIZE
    if count < 0 or end > len(data):
        raise MeshError("mesh face data is truncated")
    faces: List[Tuple[int, int, int]] = []
    for index in range(count):
        a, b, c = struct.unpack_from("<III", data, offset + index * FACE_SIZE)
        if a >= vertex_count or b >= vertex_count or c >= vertex_count:
            raise MeshError("mesh face index is out of range")
        faces.append((a, b, c))
    return faces, end


def _apply_lods(
    faces: List[Tuple[int, int, int]],
    offsets: Tuple[int, ...],
) -> List[Tuple[int, int, int]]:
    if len(offsets) >= 2:
        start, end = offsets[0], offsets[1]
        if 0 <= start < end <= len(faces):
            return faces[start:end]
    return faces


def _read_lod_offsets(body: bytes, offset: int, count: int) -> Tuple[Tuple[int, ...], int]:
    if count <= 0:
        return (), offset
    end = offset + count * 4
    if end > len(body):
        raise MeshError("mesh LOD table is truncated")
    offsets = struct.unpack_from(f"<{count}I", body, offset)
    return offsets, end


def _read_fixed_mesh(version: str, body: bytes) -> MeshData:
    """Decode versions 2 through 5."""
    if len(body) < 2:
        raise MeshError("mesh header is truncated")
    header_size = struct.unpack_from("<H", body, 0)[0]
    if header_size < 12 or header_size > len(body):
        raise MeshError(f"invalid mesh header size: {header_size}")
    header = body[2:header_size]
    offset = header_size

    if version.startswith("version 2."):
        if len(header) < 10:
            raise MeshError("mesh v2 header is truncated")
        stride, face_stride, vertex_count, face_count = struct.unpack_from("<BBII", header, 0)
        if face_stride != FACE_SIZE:
            raise MeshError(f"invalid mesh face stride: {face_stride}")
        vertices, offset = _read_vertices(body, offset, vertex_count, stride)
        faces, _offset = _read_faces(body, offset, face_count, len(vertices))
        return MeshData(version=version, vertices=vertices, faces=faces)

    if version.startswith("version 3."):
        if len(header) < 14:
            raise MeshError("mesh v3 header is truncated")
        stride, face_stride, _lod_size, lod_count, vertex_count, face_count = struct.unpack_from(
            "<BBHHII", header, 0
        )
        if face_stride != FACE_SIZE:
            raise MeshError(f"invalid mesh face stride: {face_stride}")
        vertices, offset = _read_vertices(body, offset, vertex_count, stride)
        faces, offset = _read_faces(body, offset, face_count, len(vertices))
        offsets, _offset = _read_lod_offsets(body, offset, lod_count)
        return MeshData(version=version, vertices=vertices, faces=_apply_lods(faces, offsets))

    if version.startswith("version 4.") or version.startswith("version 5."):
        if len(header) < 18:
            raise MeshError("mesh v4/v5 header is truncated")
        _lod_type, vertex_count, face_count, lod_count, bone_count, _bone_names_size = (
            struct.unpack_from("<HIIHHI", header, 0)
        )
        vertices, offset = _read_vertices(body, offset, vertex_count, VERTEX_STRIDE_COLOR)
        if bone_count > 0:
            envelope_bytes = vertex_count * 8
            if offset + envelope_bytes > len(body):
                raise MeshError("mesh skinning data is truncated")
            offset += envelope_bytes
        faces, offset = _read_faces(body, offset, face_count, len(vertices))
        offsets, _offset = _read_lod_offsets(body, offset, lod_count)
        return MeshData(version=version, vertices=vertices, faces=_apply_lods(faces, offsets))

    raise MeshError(f"unsupported fixed mesh version: {version}")


def _draco_attribute(decoded, unique_id: int, count: int):
    """Return one Draco attribute array when it has one value per point."""
    getter = getattr(decoded, "get_attribute_by_unique_id", None)
    if getter is None:
        return None
    try:
        entry = getter(unique_id)
    except Exception:
        return None
    if not isinstance(entry, dict):
        return None
    data = entry.get("data")
    if data is None or len(data) != count:
        return None
    return data


def _decode_draco_coremesh(core_data: bytes) -> Tuple[List[MeshVertex], List[Tuple[int, int, int]]]:
    """Decode the Draco compressed COREMESH v2 payload used by version 7.00."""
    if _DracoPy is None:
        raise MeshError(
            "mesh COREMESH version 2 uses Draco compression, "
            "but the DracoPy module is not available"
        )
    if len(core_data) < 4:
        raise MeshError("mesh COREMESH data is truncated")
    stream_size = struct.unpack_from("<I", core_data, 0)[0]
    if stream_size == 0 or 4 + stream_size > len(core_data):
        raise MeshError("mesh COREMESH Draco data is truncated")
    try:
        decoded = _DracoPy.decode(core_data[4:4 + stream_size])
    except Exception as exc:
        raise MeshError(f"Draco decoding failed: {exc}") from exc

    points = getattr(decoded, "points", None)
    if points is None or len(points) == 0:
        raise MeshError("Draco mesh has no vertices")
    vertex_count = len(points)
    vertices: List[MeshVertex] = []
    for point in points:
        vertices.append(MeshVertex(float(point[0]), float(point[1]), float(point[2])))

    normals = _draco_attribute(decoded, 1, vertex_count)
    if normals is None and getattr(decoded, "normals", None) is not None:
        candidate = decoded.normals
        if len(candidate) == vertex_count:
            normals = candidate
    if normals is not None:
        for vertex, row in zip(vertices, normals):
            if len(row) >= 3:
                vertex.nx = float(row[0])
                vertex.ny = float(row[1])
                vertex.nz = float(row[2])

    uvs = _draco_attribute(decoded, 2, vertex_count)
    if uvs is None and getattr(decoded, "tex_coord", None) is not None:
        candidate = decoded.tex_coord
        if len(candidate) == vertex_count:
            uvs = candidate
    if uvs is not None:
        for vertex, row in zip(vertices, uvs):
            if len(row) >= 2:
                vertex.u = float(row[0])
                vertex.v = 1.0 - float(row[1])

    raw_faces = getattr(decoded, "faces", None)
    if raw_faces is None or len(raw_faces) == 0:
        raise MeshError("Draco mesh has no faces")
    faces: List[Tuple[int, int, int]] = []
    for triangle in raw_faces:
        if len(triangle) < 3:
            raise MeshError("Draco mesh has an invalid face")
        a, b, c = int(triangle[0]), int(triangle[1]), int(triangle[2])
        if a < 0 or b < 0 or c < 0 or a >= vertex_count or b >= vertex_count or c >= vertex_count:
            raise MeshError("Draco face index is out of range")
        faces.append((a, b, c))
    return vertices, faces


def _read_chunked_mesh(version: str, body: bytes) -> MeshData:
    """Decode version 6 and 7 chunked meshes."""
    offset = 0
    core = None
    lods_data = None
    while offset < len(body):
        if offset + 16 > len(body):
            raise MeshError("mesh chunk header is truncated")
        name = body[offset:offset + 8]
        chunk_version, size = struct.unpack_from("<II", body, offset + 8)
        offset += 16
        if offset + size > len(body):
            raise MeshError("mesh chunk is truncated")
        data = body[offset:offset + size]
        offset += size
        clean_name = name.rstrip(b"\x00")
        if clean_name == b"COREMESH":
            core = (chunk_version, data)
        elif clean_name == b"LODS" and chunk_version == 1:
            lods_data = data

    if core is None:
        raise MeshError("mesh has no COREMESH chunk")
    core_version, core_data = core
    if core_version == 1:
        if len(core_data) < 4:
            raise MeshError("mesh COREMESH data is truncated")
        vertex_count = struct.unpack_from("<I", core_data, 0)[0]
        vertices, offset = _read_vertices(core_data, 4, vertex_count, VERTEX_STRIDE_COLOR)
        if offset + 4 > len(core_data):
            raise MeshError("mesh COREMESH face count is missing")
        face_count = struct.unpack_from("<I", core_data, offset)[0]
        faces, _offset = _read_faces(core_data, offset + 4, face_count, len(vertices))
    elif core_version == 2:
        vertices, faces = _decode_draco_coremesh(core_data)
    else:
        raise MeshError(f"unsupported mesh COREMESH version: {core_version}")

    if lods_data and len(lods_data) >= 7:
        try:
            lod_count = struct.unpack_from("<I", lods_data, 3)[0]
            offsets, _ = _read_lod_offsets(lods_data, 7, lod_count)
            faces = _apply_lods(faces, offsets)
        except (MeshError, struct.error):
            pass
    return MeshData(version=version, vertices=vertices, faces=faces)


def read_mesh(data: bytes) -> MeshData:
    """Decode one Roblox mesh payload."""
    if not data:
        raise MeshError("mesh data is empty")
    version, body = _split_header(data)
    if version in ("version 1.00", "version 1.01"):
        return _read_text_mesh(body, version)
    if (
        version.startswith("version 2.")
        or version.startswith("version 3.")
        or version.startswith("version 4.")
        or version.startswith("version 5.")
    ):
        return _read_fixed_mesh(version, body)
    if version.startswith("version 6.") or version.startswith("version 7."):
        return _read_chunked_mesh(version, body)
    raise MeshError(f"unsupported Roblox mesh version: {version}")


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.\- \[\]]+", "_", name).strip()
    return cleaned or "mesh"


def export_mesh_obj(mesh: MeshData, path: str, name: str = "mesh") -> int:
    """Write a decoded mesh as an OBJ file with normals and UVs."""
    has_uv = any(vertex.u or vertex.v for vertex in mesh.vertices)
    has_normal = any(vertex.nx or vertex.ny or vertex.nz for vertex in mesh.vertices)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# Exported by Roblox Cache Extractor\n")
        handle.write(f"# Source mesh version: {mesh.version}\n")
        handle.write(f"o {_safe_name(name)}\n")
        for vertex in mesh.vertices:
            handle.write(f"v {vertex.x:.6f} {vertex.y:.6f} {vertex.z:.6f}\n")
        if has_uv:
            for vertex in mesh.vertices:
                handle.write(f"vt {vertex.u:.6f} {vertex.v:.6f}\n")
        if has_normal:
            for vertex in mesh.vertices:
                handle.write(f"vn {vertex.nx:.6f} {vertex.ny:.6f} {vertex.nz:.6f}\n")
        for a, b, c in mesh.faces:
            ia, ib, ic = a + 1, b + 1, c + 1
            if has_uv and has_normal:
                handle.write(f"f {ia}/{ia}/{ia} {ib}/{ib}/{ib} {ic}/{ic}/{ic}\n")
            elif has_uv:
                handle.write(f"f {ia}/{ia} {ib}/{ib} {ic}/{ic}\n")
            elif has_normal:
                handle.write(f"f {ia}//{ia} {ib}//{ib} {ic}//{ic}\n")
            else:
                handle.write(f"f {ia} {ib} {ic}\n")
    return len(mesh.faces)
