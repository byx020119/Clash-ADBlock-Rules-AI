"""Minimal, zero-dependency ISO/IEC 18004 QR Code encoder and PNG renderer (Versions 1-10)."""

from __future__ import annotations

import struct
import zlib

# (ec_codewords_per_block, num_blocks) for Error Correction Level M (format bits 0b00)
_EC_M_SPECS: dict[int, tuple[int, int]] = {
    1: (10, 1),
    2: (16, 1),
    3: (26, 1),
    4: (18, 2),
    5: (24, 2),
    6: (16, 4),
    7: (18, 4),
    8: (22, 4),
    9: (22, 5),
    10: (26, 5),
}

_ALIGNMENT_POSITIONS: dict[int, tuple[int, ...]] = {
    1: (),
    2: (6, 18),
    3: (6, 22),
    4: (6, 26),
    5: (6, 30),
    6: (6, 34),
    7: (6, 22, 38),
    8: (6, 24, 42),
    9: (6, 26, 46),
    10: (6, 28, 50),
}

_REMAINDER_BITS: dict[int, int] = {
    1: 0,
    2: 7,
    3: 7,
    4: 7,
    5: 7,
    6: 7,
    7: 0,
    8: 0,
    9: 0,
    10: 0,
}

_EC_M_FORMAT_BITS = 0b00


def gf_mul(x: int, y: int) -> int:
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        if (y >> i) & 1:
            z ^= x
    return z


def rs_divisor(degree: int) -> list[int]:
    poly = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            poly[j] = gf_mul(poly[j], root)
            if j + 1 < degree:
                poly[j] ^= poly[j + 1]
        root = gf_mul(root, 0x02)
    return poly


def rs_remainder(data: list[int], divisor: list[int]) -> list[int]:
    rem = [0] * len(divisor)
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        if factor:
            for j, coeff in enumerate(divisor):
                rem[j] ^= gf_mul(coeff, factor)
    return rem


def format_bits(ec_bits: int, mask: int) -> int:
    data = (ec_bits << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def version_bits(version: int) -> int:
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return (version << 12) | rem


def _total_codewords(version: int) -> int:
    size = 17 + 4 * version
    align_count = len(_ALIGNMENT_POSITIONS[version])
    raw_modules = size * size - 192 - 31
    if align_count > 0:
        raw_modules -= (align_count * align_count - 3) * 25
        timing_overlap = (align_count - 2) * 10
    else:
        timing_overlap = 0
    raw_modules -= 2 * (size - 16) - timing_overlap
    if version >= 7:
        raw_modules -= 36
    rem = _REMAINDER_BITS[version]
    if (raw_modules - rem) % 8 != 0:
        raise ValueError(f"module math mismatch for version {version}")
    return (raw_modules - rem) // 8


def _select_version(payload_len: int) -> int:
    for version in range(1, 11):
        total_cw = _total_codewords(version)
        ec_per_block, num_blocks = _EC_M_SPECS[version]
        data_cw = total_cw - ec_per_block * num_blocks
        count_bits = 8 if version <= 9 else 16
        needed_bits = 4 + count_bits + payload_len * 8
        if needed_bits <= data_cw * 8:
            return version
    raise ValueError(f"payload too long for QR versions 1-10: {payload_len} bytes")


def _encode_data_codewords(payload: bytes, version: int) -> list[int]:
    total_cw = _total_codewords(version)
    ec_per_block, num_blocks = _EC_M_SPECS[version]
    data_cw = total_cw - ec_per_block * num_blocks
    cap_bits = data_cw * 8

    bits: list[int] = []

    def append_bits(val: int, length: int) -> None:
        for i in range(length - 1, -1, -1):
            bits.append((val >> i) & 1)

    append_bits(0b0100, 4)  # Byte mode
    append_bits(len(payload), 8 if version <= 9 else 16)
    for byte in payload:
        append_bits(byte, 8)

    terminator = min(4, cap_bits - len(bits))
    append_bits(0, terminator)
    while len(bits) % 8 != 0:
        bits.append(0)

    out = [
        sum(bits[i + j] << (7 - j) for j in range(8))
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = (0xEC, 0x11)
    idx = 0
    while len(out) < data_cw:
        out.append(pad_bytes[idx & 1])
        idx += 1
    return out


def _interleave_blocks(data: list[int], version: int) -> list[int]:
    total_cw = _total_codewords(version)
    ec_per_block, num_blocks = _EC_M_SPECS[version]
    num_short = num_blocks - (total_cw % num_blocks)
    short_total = total_cw // num_blocks
    short_data = short_total - ec_per_block

    divisor = rs_divisor(ec_per_block)
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    offset = 0
    for i in range(num_blocks):
        length = short_data + (0 if i < num_short else 1)
        block = data[offset : offset + length]
        offset += length
        data_blocks.append(block)
        ec_blocks.append(rs_remainder(block, divisor))

    if offset != len(data):
        raise ValueError("data block split mismatch")

    result: list[int] = []
    max_data = short_data + (1 if num_short < num_blocks else 0)
    for i in range(max_data):
        for block in data_blocks:
            if i < len(block):
                result.append(block[i])
    for i in range(ec_per_block):
        for ec in ec_blocks:
            result.append(ec[i])
    return result


def _draw_format(
    modules: list[list[bool]],
    is_func: list[list[bool]],
    ec_bits: int,
    mask: int,
) -> None:
    size = len(modules)
    bits = format_bits(ec_bits, mask)

    for i in range(6):
        modules[i][8] = bool((bits >> i) & 1)
        is_func[i][8] = True
    modules[7][8] = bool((bits >> 6) & 1)
    is_func[7][8] = True
    modules[8][8] = bool((bits >> 7) & 1)
    is_func[8][8] = True
    modules[8][7] = bool((bits >> 8) & 1)
    is_func[8][7] = True
    for i in range(9, 15):
        modules[8][14 - i] = bool((bits >> i) & 1)
        is_func[8][14 - i] = True

    for i in range(8):
        modules[8][size - 1 - i] = bool((bits >> i) & 1)
        is_func[8][size - 1 - i] = True
    for i in range(8, 15):
        modules[size - 15 + i][8] = bool((bits >> i) & 1)
        is_func[size - 15 + i][8] = True

    modules[size - 8][8] = True
    is_func[size - 8][8] = True


def _build_base_matrix(version: int) -> tuple[list[list[bool]], list[list[bool]]]:
    size = 17 + 4 * version
    modules = [[False] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    # Timing patterns
    for i in range(size):
        dark = i % 2 == 0
        modules[6][i] = dark
        is_func[6][i] = True
        modules[i][6] = dark
        is_func[i][6] = True

    # Finder patterns + separators
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    dist = max(abs(dx), abs(dy))
                    modules[y][x] = dist not in (2, 4)
                    is_func[y][x] = True

    # Alignment patterns
    pos = _ALIGNMENT_POSITIONS[version]
    for cy in pos:
        for cx in pos:
            if (cx == pos[0] and cy == pos[0]) or (cx == pos[0] and cy == pos[-1]) or (
                cx == pos[-1] and cy == pos[0]
            ):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    modules[cy + dy][cx + dx] = max(abs(dx), abs(dy)) != 1
                    is_func[cy + dy][cx + dx] = True

    # Reserve format info + dark module
    _draw_format(modules, is_func, _EC_M_FORMAT_BITS, 0)

    # Version info (Versions >= 7)
    if version >= 7:
        vbits = version_bits(version)
        for i in range(18):
            bit = bool((vbits >> i) & 1)
            a = size - 11 + (i % 3)
            b = i // 3
            modules[b][a] = bit
            is_func[b][a] = True
            modules[a][b] = bit
            is_func[a][b] = True

    return modules, is_func


def _mask_bit(mask: int, x: int, y: int) -> bool:
    if mask == 0:
        return (y + x) % 2 == 0
    if mask == 1:
        return y % 2 == 0
    if mask == 2:
        return x % 3 == 0
    if mask == 3:
        return (y + x) % 3 == 0
    if mask == 4:
        return (y // 2 + x // 3) % 2 == 0
    if mask == 5:
        return (y * x) % 2 + (y * x) % 3 == 0
    if mask == 6:
        return ((y * x) % 2 + (y * x) % 3) % 2 == 0
    if mask == 7:
        return ((y + x) % 2 + (y * x) % 3) % 2 == 0
    raise ValueError(f"invalid mask: {mask}")


def _penalty_score(modules: list[list[bool]]) -> int:
    size = len(modules)
    score = 0
    finder_a = (True, False, True, True, True, False, True, False, False, False, False)
    finder_b = (False, False, False, False, True, False, True, True, True, False, True)

    def line_penalty(line: list[bool]) -> int:
        pts = 0
        run_color = line[0]
        run_len = 1
        for cell in line[1:]:
            if cell == run_color:
                run_len += 1
            else:
                if run_len >= 5:
                    pts += 3 + (run_len - 5)
                run_color = cell
                run_len = 1
        if run_len >= 5:
            pts += 3 + (run_len - 5)
        for i in range(len(line) - 10):
            window = tuple(line[i : i + 11])
            if window == finder_a or window == finder_b:
                pts += 40
        return pts

    for y in range(size):
        score += line_penalty(modules[y])
    for x in range(size):
        score += line_penalty([modules[y][x] for y in range(size)])

    for y in range(size - 1):
        row0 = modules[y]
        row1 = modules[y + 1]
        for x in range(size - 1):
            c = row0[x]
            if c == row0[x + 1] == row1[x] == row1[x + 1]:
                score += 3

    dark = sum(cell for row in modules for cell in row)
    total = size * size
    score += (abs(dark * 20 - total * 10) // total) * 10
    return score


def encode_qr(text: str) -> tuple[int, list[list[bool]]]:
    """Encode UTF-8 text into an ISO/IEC 18004 QR Code (EC Level M)."""
    payload = text.encode("utf-8")
    version = _select_version(len(payload))
    data_cw = _encode_data_codewords(payload, version)
    all_cw = _interleave_blocks(data_cw, version)
    base, is_func = _build_base_matrix(version)

    size = len(base)
    free_cells = sum(not cell for row in is_func for cell in row)
    expected_cells = len(all_cw) * 8 + _REMAINDER_BITS[version]
    if free_cells != expected_cells:
        raise ValueError(f"free module count mismatch: {free_cells} != {expected_cells}")

    # Place codewords in zigzag columns right-to-left
    bit_idx = 0
    total_bits = len(all_cw) * 8
    upward = True
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        ys = range(size - 1, -1, -1) if upward else range(size)
        for y in ys:
            for dx in (0, 1):
                x = right - dx
                if not is_func[y][x]:
                    bit = False
                    if bit_idx < total_bits:
                        bit = bool((all_cw[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1)
                    base[y][x] = bit
                    bit_idx += 1
        upward = not upward
        right -= 2

    best_matrix: list[list[bool]] | None = None
    best_score: int | None = None
    for mask in range(8):
        cand = [
            [
                (base[y][x] ^ _mask_bit(mask, x, y)) if not is_func[y][x] else base[y][x]
                for x in range(size)
            ]
            for y in range(size)
        ]
        _draw_format(cand, is_func, _EC_M_FORMAT_BITS, mask)
        score = _penalty_score(cand)
        if best_score is None or score < best_score:
            best_score = score
            best_matrix = cand

    assert best_matrix is not None
    return version, best_matrix


def render_png(matrix: list[list[bool]], *, scale: int = 6, border: int = 4) -> bytes:
    """Render a QR module matrix as an 8-bit grayscale PNG without external libraries."""
    size = len(matrix)
    dim = (size + 2 * border) * scale
    white_row = bytes([0]) + bytes([255] * dim)

    scanlines = bytearray()
    for _ in range(border * scale):
        scanlines.extend(white_row)

    margin = bytes([255] * (border * scale))
    black_block = bytes([0] * scale)
    white_block = bytes([255] * scale)
    for row in matrix:
        line = bytearray([0])
        line.extend(margin)
        for cell in row:
            line.extend(black_block if cell else white_block)
        line.extend(margin)
        for _ in range(scale):
            scanlines.extend(line)

    for _ in range(border * scale):
        scanlines.extend(white_row)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", dim, dim, 8, 0, 0, 0, 0)
    idat = zlib.compress(bytes(scanlines), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
