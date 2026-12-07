"""The icon of a Windows program, as an .ico file. tools/mac-build uses it for
games that have no icon file of their own (Linux builds use icoutils)."""
from __future__ import annotations

import struct
from pathlib import Path

RT_ICON, RT_GROUP_ICON = 3, 14


def ico_from_exe(path: Path) -> bytes | None:
    """The first icon group of a PE file, or None if it has none."""
    with open(path, "rb") as f:
        head = f.read(4096)
        if head[:2] != b"MZ" or len(head) < 64:
            return None
        pe = struct.unpack_from("<I", head, 60)[0]
        f.seek(pe)
        head = f.read(24)
        if head[:4] != b"PE\0\0":
            return None
        n_sections, opt_size = struct.unpack_from("<H", head, 6)[0], struct.unpack_from("<H", head, 20)[0]
        opt = f.read(opt_size)
        magic = struct.unpack_from("<H", opt)[0]
        dirs = 112 if magic == 0x20B else 96        # PE32+ or PE32
        if len(opt) < dirs + 24:
            return None
        rsrc_rva, rsrc_size = struct.unpack_from("<II", opt, dirs + 16)
        sections = [struct.unpack_from("<8sIIII", f.read(40)) for _ in range(n_sections)]

        def read(rva: int, size: int) -> bytes | None:
            for _, vsize, vaddr, rawsize, raw in sections:
                if vaddr <= rva < vaddr + max(vsize, rawsize):
                    f.seek(raw + rva - vaddr)
                    return f.read(size)
            return None

        rsrc = read(rsrc_rva, rsrc_size) if rsrc_rva else None
        if not rsrc:
            return None

        def entries(off: int) -> list[tuple[int, int]]:
            named, ids = struct.unpack_from("<HH", rsrc, off + 12)
            return [struct.unpack_from("<II", rsrc, off + 16 + 8 * i) for i in range(named + ids)]

        def leaf(off: int) -> bytes | None:
            """The data under a directory entry, in its first language."""
            while off & 0x80000000:
                off = entries(off & 0x7FFFFFFF)[0][1]
            rva, size = struct.unpack_from("<II", rsrc, off)
            return read(rva, size)

        try:
            types = {t: off & 0x7FFFFFFF for t, off in entries(0)}
            if RT_ICON not in types or RT_GROUP_ICON not in types:
                return None
            images = dict(entries(types[RT_ICON]))
            group = leaf(entries(types[RT_GROUP_ICON])[0][1])
            count = struct.unpack_from("<H", group, 4)[0]
            out, data = [], b""
            for i in range(count):
                entry = group[6 + 14 * i:6 + 14 * i + 14]
                image = leaf(images[struct.unpack_from("<H", entry, 12)[0]])
                out.append((entry[:8], image))
        except (struct.error, KeyError, IndexError, TypeError):
            return None
    offset = 6 + 16 * len(out)
    ico = struct.pack("<HHH", 0, 1, len(out))
    for entry, image in out:
        ico += entry + struct.pack("<II", len(image), offset)
        data += image
        offset += len(image)
    return ico + data
