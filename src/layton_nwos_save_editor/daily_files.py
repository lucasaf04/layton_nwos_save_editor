"""
Professor Layton and the New World of Steam
============================================

DailyNazo DAT file converter: .dat <-> JSON/binary

This module provides functionality to decode DailyNazo DAT files into
their original contents and encode files back into the game's DAT format.

File format:
    - Header: 8 bytes (little-endian unsigned integer containing output size)
    - Compression: zlib
    - Obfuscation: XOR transformation using xorshift32
    - XOR seed: Payload size XORed with 0x9E3779B9
    - Integrity metadata: MD5 hash stored in manifest.json

Usage:
    Decode a DAT file:
        uv run daily-editor decode daily20261217.dat daily20261217.json

    Encode a file into DAT format:
        uv run daily-editor encode daily20261217.json daily20261217.dat

    Specify a custom manifest path:
        uv run daily-editor encode daily20261217.json daily20261217.dat --manifest custom_manifest.json

Output:
    - Encoded DAT file
    - manifest.json
"""

import argparse
import hashlib
import json
import zlib
from collections.abc import Sequence
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAGIC_XOR = 0x9E3779B9
MASK32 = 0xFFFFFFFF
MAX_OUTPUT_SIZE = 0x200000
HEADER_SIZE = 8

MANIFEST_FILENAME = "manifest.json"


# ---------------------------------------------------------------------------
# XOR Transformation
# ---------------------------------------------------------------------------


def xorshift32(state: int) -> int:
    """
    Apply the xorshift32 algorithm using 32-bit arithmetic.
    """
    state ^= (state << 13) & MASK32
    state ^= state >> 17
    state ^= (state << 5) & MASK32

    return state & MASK32


def xor_transform(data: bytes, seed: int) -> bytes:
    """
    Apply the XOR transformation to the input data.

    The operation is symmetric and can be used for both encoding
    and decoding.
    """
    state = seed & MASK32
    result = bytearray(data)

    for index in range(len(result)):
        state = xorshift32(state)
        result[index] ^= state & 0xFF

    return bytes(result)


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------


def generate_manifest(dat_path: Path, dat_data: bytes, manifest_path: Path) -> None:
    """
    Generate a manifest.json file for an encoded DAT file.

    The size and MD5 hash are calculated from the complete DAT file,
    including its header.
    """
    manifest_data = {
        "filename": dat_path.name,
        "size": len(dat_data),
        "hash": hashlib.md5(dat_data).hexdigest(),
    }

    with manifest_path.open("w", encoding="utf-8", newline="\n") as manifest_file:
        json.dump(manifest_data, manifest_file, indent=4)

        manifest_file.write("\n")


# ---------------------------------------------------------------------------
# DAT Decoding
# ---------------------------------------------------------------------------


def decode_dat(input_path: Path, output_path: Path) -> bytes:
    """
    Decode a DailyNazo DAT file.

    Processing pipeline:
        DAT -> Header -> XOR -> zlib -> Output
    """
    print(f"[*] Reading DAT file: {input_path.name}")

    data = input_path.read_bytes()

    if len(data) < HEADER_SIZE + 1:
        raise ValueError("The DAT file is too small")

    # Read the expected output size from the header.
    output_size = int.from_bytes(data[:HEADER_SIZE], "little")

    if output_size == 0 or output_size > MAX_OUTPUT_SIZE:
        raise ValueError(f"Invalid output size: {output_size}")

    # Extract the encrypted payload.
    payload = data[HEADER_SIZE:]
    payload_size = len(payload)

    # Calculate the XOR seed.
    seed = (payload_size ^ MAGIC_XOR) & MASK32

    # Apply the XOR transformation.
    transformed = xor_transform(payload, seed)

    # Decompress the zlib payload with an output size limit.
    try:
        decompressor = zlib.decompressobj()
        decoded = decompressor.decompress(transformed, output_size + 1)
    except zlib.error as exc:
        raise ValueError(f"Failed to decompress zlib payload: {exc}") from exc

    if len(decoded) > output_size:
        raise ValueError("Decompressed data exceeds the expected output size")

    if not decompressor.eof:
        raise ValueError("Incomplete or oversized zlib stream")

    if decompressor.unconsumed_tail:
        raise ValueError("Unexpected remaining data in zlib stream")

    if decompressor.unused_data:
        raise ValueError("Unexpected trailing data after zlib stream")

    if len(decoded) != output_size:
        raise ValueError(
            f"Output size mismatch: expected {output_size}, got {len(decoded)}"
        )

    # Write the decoded data.
    output_path.write_bytes(decoded)

    # Display decoding information.
    print(f"[+] DAT size:             {len(data)} bytes")
    print(f"[+] Payload size:         {payload_size} bytes")
    print(f"[+] Expected output size: {output_size} bytes")
    print(f"[+] XOR seed:             0x{seed:08X}")
    print(f"[+] First bytes:          {decoded[:16].hex(' ')}")
    print(f"[OK] Output written to: {output_path}")

    return decoded


# ---------------------------------------------------------------------------
# DAT Encoding
# ---------------------------------------------------------------------------


def encode_dat(
    input_path: Path,
    output_path: Path,
    manifest_path: Path | None = None,
) -> None:
    """
    Encode a file into the DailyNazo DAT format.

    Processing pipeline:
        Input -> zlib -> XOR -> Header -> DAT -> manifest.json
    """
    print(f"[*] Reading input file: {input_path.name}")

    original = input_path.read_bytes()

    if not original:
        raise ValueError("The input file is empty")

    output_size = len(original)

    if output_size > MAX_OUTPUT_SIZE:
        raise ValueError(
            f"Input exceeds the maximum allowed size of {MAX_OUTPUT_SIZE} bytes"
        )

    # Compress the original data.
    compressed = zlib.compress(original)
    compressed_size = len(compressed)

    # Calculate the XOR seed from the compressed payload size.
    seed = (compressed_size ^ MAGIC_XOR) & MASK32

    # Apply the XOR transformation.
    transformed = xor_transform(compressed, seed)

    # Build the 8-byte header.
    header = output_size.to_bytes(HEADER_SIZE, "little")

    # Build the complete DAT file.
    dat_data = header + transformed

    # Write the DAT file.
    output_path.write_bytes(dat_data)

    # Generate the associated manifest.
    if manifest_path is None:
        manifest_path = output_path.parent / MANIFEST_FILENAME

    generate_manifest(output_path, dat_data, manifest_path)

    # Display encoding information.
    print(f"[+] Original size:        {output_size} bytes")
    print(f"[+] Compressed size:      {compressed_size} bytes")
    print(f"[+] XOR seed:             0x{seed:08X}")
    print(f"[+] DAT size:             {len(dat_data)} bytes")
    print(f"[OK] DAT written to: {output_path}")
    print(f"[OK] Manifest written to: {manifest_path}")


# ---------------------------------------------------------------------------
# Command-Line Interface
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse command-line arguments and execute the requested operation.
    """
    parser = argparse.ArgumentParser(
        description="Decode and encode DailyNazo DAT files."
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    # Decode command.
    decode_parser = subparsers.add_parser(
        "decode",
        help="Decode a DAT file into its original contents.",
    )

    decode_parser.add_argument(
        "input",
        type=Path,
        help="Input DAT file.",
    )

    decode_parser.add_argument(
        "output",
        type=Path,
        help="Output file.",
    )

    # Encode command.
    encode_parser = subparsers.add_parser(
        "encode",
        help="Encode a file into the DAT format.",
    )

    encode_parser.add_argument(
        "input",
        type=Path,
        help="Input file.",
    )

    encode_parser.add_argument(
        "output",
        type=Path,
        help="Output DAT file.",
    )

    encode_parser.add_argument(
        "-m",
        "--manifest",
        type=Path,
        help=f"Manifest output path (default: {MANIFEST_FILENAME} next to the DAT file).",
    )

    args = parser.parse_args(argv)

    try:
        if args.command == "decode":
            decode_dat(args.input, args.output)

        elif args.command == "encode":
            encode_dat(args.input, args.output, args.manifest)

    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
