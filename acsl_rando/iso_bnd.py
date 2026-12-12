"""ISO9660 and FromSoftware BND (AC3DATA.BIN) reader and surgical ISO patcher."""

from __future__ import annotations

from dataclasses import dataclass
import os
import shutil
import struct
from typing import BinaryIO, Callable, Dict, List, Tuple


EXPECTED_ELF_NAME = "SLUS_206.44"
PATCHED_ELF_NAME = "ACSL_RND.01"
VALID_ELF_NAMES = (EXPECTED_ELF_NAME, PATCHED_ELF_NAME)
EXPECTED_ELF_SIZE = 4_865_548
EXPECTED_ACDATA_NAME = "AC3DATA.BIN"
SECTOR_SIZE = 2048
ELF_VA_TO_FOFF_DELTA = 0x0FF000


@dataclass(frozen=True)
class IsoFileEntry:
    name: str
    lba: int
    size: int

    @property
    def iso_offset(self) -> int:
        return self.lba * SECTOR_SIZE


@dataclass(frozen=True)
class BndEntry:
    entry_id: int
    offset: int
    size: int
    unk: int


class SilentLineIso:
    """Read-only inspector for a Silent Line: Armored Core (USA, SLUS-20644) ISO."""

    def __init__(self, iso_path: str):
        self.iso_path = os.path.abspath(iso_path)
        self._fp: BinaryIO = open(self.iso_path, "rb")
        self.iso_size = os.path.getsize(self.iso_path)
        self._root_lba = 0
        self._root_size = 0
        self.files: Dict[str, IsoFileEntry] = self._parse_iso9660_root()

        elf_name = next((nm for nm in VALID_ELF_NAMES if nm in self.files), None)
        if elf_name is None or EXPECTED_ACDATA_NAME not in self.files:
            raise ValueError(
                f"ISO does not look like Silent Line (USA): missing {EXPECTED_ELF_NAME} or {EXPECTED_ACDATA_NAME}"
            )
        self.elf_name = elf_name
        self.elf_entry = self.files[elf_name]
        if self.elf_entry.size != EXPECTED_ELF_SIZE:
            raise ValueError(
                f"Unexpected {EXPECTED_ELF_NAME} size {self.elf_entry.size} (expected {EXPECTED_ELF_SIZE})"
            )
        self.acdata_entry = self.files[EXPECTED_ACDATA_NAME]
        self.bnd: Dict[int, BndEntry] = self._parse_acdata_bnd()

    def close(self) -> None:
        if not self._fp.closed:
            self._fp.close()

    def __enter__(self) -> "SilentLineIso":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _parse_iso9660_root(self) -> Dict[str, IsoFileEntry]:
        self._fp.seek(16 * SECTOR_SIZE)
        pvd = self._fp.read(SECTOR_SIZE)
        if len(pvd) < SECTOR_SIZE or pvd[1:6] != b"CD001":
            raise ValueError("Invalid ISO9660 Primary Volume Descriptor (CD001 not found).")
        root_lba = struct.unpack_from("<I", pvd, 158)[0]
        root_sz = struct.unpack_from("<I", pvd, 166)[0]
        self._root_lba = root_lba
        self._root_size = root_sz

        self._fp.seek(root_lba * SECTOR_SIZE)
        buf = self._fp.read(root_sz)
        entries: Dict[str, IsoFileEntry] = {}
        pos = 0
        while pos < root_sz:
            rec_len = buf[pos]
            if rec_len == 0:
                next_sector = ((pos // SECTOR_SIZE) + 1) * SECTOR_SIZE
                if next_sector >= root_sz:
                    break
                pos = next_sector
                continue
            e_lba = struct.unpack_from("<I", buf, pos + 2)[0]
            e_sz = struct.unpack_from("<I", buf, pos + 10)[0]
            flags = buf[pos + 25]
            n_len = buf[pos + 32]
            raw_name = buf[pos + 33: pos + 33 + n_len]
            if not (n_len == 1 and raw_name[0] in (0, 1)) and (flags & 2) == 0:
                name = raw_name.decode("ascii", errors="replace").split(";")[0]
                entries[name] = IsoFileEntry(name=name, lba=e_lba, size=e_sz)
            pos += rec_len
        return entries

    def _parse_acdata_bnd(self) -> Dict[int, BndEntry]:
        base = self.acdata_entry.iso_offset
        self._fp.seek(base)
        hdr = self._fp.read(32)
        if hdr[:8] != b"BND\x00LTL\x00":
            raise ValueError(f"Unexpected {EXPECTED_ACDATA_NAME} header magic: {hdr[:8]!r}")
        count = struct.unpack_from("<I", hdr, 16)[0]
        tbl_raw = self._fp.read(count * 16)
        bnd: Dict[int, BndEntry] = {}
        for i in range(count):
            eid, esz, eoff, eunk = struct.unpack_from("<4I", tbl_raw, i * 16)
            bnd[eid] = BndEntry(entry_id=eid, offset=eoff, size=esz, unk=eunk)
        return bnd

    def pcsx2_id_patch_offsets(self) -> Tuple[int, int, int]:
        """Locate SYSTEM.CNF ELF ref, ISO9660 root dir ELF filename, and PVD Volume ID offsets."""
        if "SYSTEM.CNF" not in self.files:
            raise ValueError("Missing SYSTEM.CNF in ISO")
        sc = self.files["SYSTEM.CNF"]
        self._fp.seek(sc.iso_offset)
        sc_buf = self._fp.read(sc.size)
        old_elf = EXPECTED_ELF_NAME.encode("ascii")
        sc_rel = sc_buf.find(old_elf)
        if sc_rel < 0:
            raise ValueError("Could not locate SLUS_206.44 inside SYSTEM.CNF")

        root_off = self._root_lba * SECTOR_SIZE
        self._fp.seek(root_off)
        root_buf = self._fp.read(self._root_size)
        old_iso_entry = f"{EXPECTED_ELF_NAME};1".encode("ascii")
        rt_rel = root_buf.find(old_iso_entry)
        if rt_rel < 0 or root_buf.find(old_iso_entry, rt_rel + 1) >= 0:
            raise ValueError("Could not uniquely locate SLUS_206.44;1 in ISO9660 root directory")

        pvd_vol_off = 16 * SECTOR_SIZE + 40
        return sc.iso_offset + sc_rel, root_off + rt_rel, pvd_vol_off

    def read_elf(self) -> bytearray:
        self._fp.seek(self.elf_entry.iso_offset)
        return bytearray(self._fp.read(self.elf_entry.size))

    def read_bnd(self, entry_id: int) -> bytearray:
        if entry_id not in self.bnd:
            raise KeyError(f"BND entry {entry_id} not found in {EXPECTED_ACDATA_NAME}")
        e = self.bnd[entry_id]
        self._fp.seek(self.acdata_entry.iso_offset + e.offset)
        return bytearray(self._fp.read(e.size))

    def read_bnd_slice(self, entry_id: int, rel_offset: int, length: int) -> bytes:
        if entry_id not in self.bnd:
            raise KeyError(f"BND entry {entry_id} not found in {EXPECTED_ACDATA_NAME}")
        e = self.bnd[entry_id]
        if rel_offset < 0 or length < 0 or rel_offset + length > e.size:
            raise ValueError(
                f"BND entry {entry_id} slice out of range: off=0x{rel_offset:X}, len={length}, size={e.size}"
            )
        self._fp.seek(self.acdata_entry.iso_offset + e.offset + rel_offset)
        return self._fp.read(length)


def copy_and_patch_iso(
    input_iso_path: str,
    output_iso_path: str,
    elf_patches: Dict[int, bytes],
    bnd_patches: Dict[int, bytes],
    bnd_sub_patches: Dict[int, List[Tuple[int, bytes]]] | None = None,
    progress_cb: Callable[[str, float], None] | None = None,
    volume_label: str = "",
    rename_pcsx2_id: bool = True,
) -> Tuple[int, int]:
    """Copy clean ISO to output_iso_path and apply surgical ELF and BND patches.

    Args:
        input_iso_path: Path to clean input ISO (never modified).
        output_iso_path: Path for patched output ISO (must differ from input_iso_path).
        elf_patches: Mapping of ELF file_offset -> replacement bytes.
        bnd_patches: Mapping of AC3DATA.BIN BND entry_id -> full replacement entry bytes (must match size).
        bnd_sub_patches: Optional mapping of BND entry_id -> list of (rel_offset, patch_bytes).
        progress_cb: Optional callback receiving (status_message, fraction_0_to_1).

    Returns:
        Tuple of (output_file_size, total_bytes_patched).
    """
    src = os.path.abspath(input_iso_path)
    dst = os.path.abspath(output_iso_path)
    if os.path.normcase(src) == os.path.normcase(dst):
        raise ValueError("Output ISO path must be different from the clean input ISO path.")

    sub_map = bnd_sub_patches or {}
    with SilentLineIso(src) as iso:
        elf_base = iso.elf_entry.iso_offset
        elf_size = iso.elf_entry.size
        ac_base = iso.acdata_entry.iso_offset

        for foff, data in elf_patches.items():
            if foff < 0 or foff + len(data) > elf_size:
                raise ValueError(f"ELF patch out of range: off=0x{foff:X}, len={len(data)}")
        for eid, data in bnd_patches.items():
            if eid not in iso.bnd:
                raise KeyError(f"BND entry {eid} missing for patch")
            expected_sz = iso.bnd[eid].size
            if len(data) != expected_sz:
                raise ValueError(
                    f"BND entry {eid} patch size mismatch: got {len(data)}, expected {expected_sz}"
                )
        for eid, sub_list in sub_map.items():
            if eid not in iso.bnd:
                raise KeyError(f"BND entry {eid} missing for sub-patch")
            if eid in bnd_patches:
                raise ValueError(f"Conflicting full and sub-patch for BND entry {eid}")
            expected_sz = iso.bnd[eid].size
            for rel_off, data in sub_list:
                if rel_off < 0 or rel_off + len(data) > expected_sz:
                    raise ValueError(
                        f"BND entry {eid} sub-patch out of range: off=0x{rel_off:X}, len={len(data)}, size={expected_sz}"
                    )

        id_offsets = iso.pcsx2_id_patch_offsets() if rename_pcsx2_id else None
        lbl_raw = "".join(
            ch if (ch.isalnum() or ch in "_-") else "_"
            for ch in (volume_label or "BIGWHITE").upper()
        )
        vol_bytes = lbl_raw[:32].ljust(32).encode("ascii")

        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        total_bytes = iso.iso_size
        copied = 0
        chunk_size = 4 * 1024 * 1024  # 4 MiB chunks for responsive progress

        if progress_cb:
            progress_cb("Copying ISO image...", 0.0)

        with open(src, "rb") as fin, open(dst, "wb") as fout:
            while True:
                buf = fin.read(chunk_size)
                if not buf:
                    break
                fout.write(buf)
                copied += len(buf)
                if progress_cb and total_bytes > 0:
                    progress_cb(
                        f"Copying ISO ({copied // (1024 * 1024)} / {total_bytes // (1024 * 1024)} MiB)...",
                        min(0.90, 0.90 * copied / total_bytes),
                    )

        if progress_cb:
            progress_cb("Applying randomizer patches...", 0.92)

        patched_bytes = 0
        with open(dst, "r+b") as fout:
            for foff, data in elf_patches.items():
                fout.seek(elf_base + foff)
                fout.write(data)
                patched_bytes += len(data)
            for eid, data in bnd_patches.items():
                e = iso.bnd[eid]
                fout.seek(ac_base + e.offset)
                fout.write(data)
                patched_bytes += len(data)
            for eid, sub_list in sub_map.items():
                e = iso.bnd[eid]
                for rel_off, data in sub_list:
                    fout.seek(ac_base + e.offset + rel_off)
                    fout.write(data)
                    patched_bytes += len(data)
            if id_offsets is not None:
                sc_off, rt_off, pvd_off = id_offsets
                new_elf_bytes = PATCHED_ELF_NAME.encode("ascii")
                fout.seek(sc_off)
                fout.write(new_elf_bytes)
                fout.seek(rt_off)
                fout.write(new_elf_bytes)
                fout.seek(pvd_off)
                fout.write(vol_bytes)
                patched_bytes += len(new_elf_bytes) * 2 + len(vol_bytes)
            fout.flush()

        if progress_cb:
            progress_cb("Done!", 1.0)

        return os.path.getsize(dst), patched_bytes
