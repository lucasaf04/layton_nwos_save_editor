"""
Professor Layton and the New World of Steam
============================================

Save file converter: .sav <-> .gvas

This module provides functionality to decrypt game save files (.sav)
into GVAS files and encrypt GVAS files back into the game's save format.

File format:
    - Encryption: AES-256-ECB
    - Header: 12 bytes (3 little-endian unsigned integers)
    - Compression: GZIP
    - Integrity check: CRC32
    - Padding: Zero padding to a 16-byte boundary

Usage:
    Decrypt a save file:
        uv run save-editor decrypt Slot0.sav Slot0.gvas

    Encrypt a GVAS file:
        uv run save-editor encrypt Slot0.gvas Slot0_rebuilt.sav

Requirements:
    pycryptodome
"""

import argparse
import gzip
import struct
import zlib
from collections.abc import Sequence
from pathlib import Path

from Crypto.Cipher import AES

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

AES_KEY_PATH = Path("aes_key.bin")

AES_BLOCK_SIZE = AES.block_size
HEADER_SIZE = 12
GVAS_SIGNATURE = b"GVAS"
GZIP_COMPRESSION_LEVEL = 6


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------


def get_cipher_key() -> bytes:
    """
    Load and validate the AES-256 key from the binary key file.

    Returns:
        bytes: The 32-byte AES-256 key.

    Raises:
        FileNotFoundError: If the key file does not exist.
        ValueError: If the key is not exactly 32 bytes.
    """
    if not AES_KEY_PATH.is_file():
        raise FileNotFoundError(
            f"AES key file not found: {AES_KEY_PATH}. Run 'uv run extract-key' first."
        )

    key = AES_KEY_PATH.read_bytes()

    if len(key) != 32:
        raise ValueError(f"Invalid AES key size: expected 32 bytes, got {len(key)}.")

    return key


def add_zero_padding(data: bytes) -> bytes:
    """
    Append zero bytes until the data length is a multiple of AES block size.

    Args:
        data: Input data to pad.

    Returns:
        bytes: Zero-padded data.
    """
    padding_size = (-len(data)) % AES_BLOCK_SIZE
    return data + (b"\x00" * padding_size)


def calculate_crc32(data: bytes) -> int:
    """
    Calculate the unsigned CRC32 checksum of the given data.

    Args:
        data: Input data.

    Returns:
        int: Unsigned 32-bit CRC32 checksum.
    """
    return zlib.crc32(data) & 0xFFFFFFFF


# ---------------------------------------------------------------------------
# Decryption
# ---------------------------------------------------------------------------


def decrypt_save(input_path: Path, output_path: Path) -> None:
    """
    Decrypt a .sav file and extract its original GVAS contents.

    The process consists of:
        1. Reading the encrypted file.
        2. Decrypting it using AES-256-ECB.
        3. Parsing the 12-byte header.
        4. Extracting the GZIP payload.
        5. Validating zero padding.
        6. Decompressing the GZIP data.
        7. Validating the decompressed size and CRC32.
        8. Checking the GVAS signature.
        9. Writing the resulting GVAS file.

    Args:
        input_path: Path to the encrypted .sav file.
        output_path: Destination path for the decrypted .gvas file.

    Raises:
        ValueError: If the file structure or validation checks fail.
        OSError: If reading or writing files fails.
    """
    print(f"[*] Reading encrypted save: {input_path}")

    encrypted_data = input_path.read_bytes()

    if not encrypted_data:
        raise ValueError("The encrypted file is empty.")

    if len(encrypted_data) % AES_BLOCK_SIZE != 0:
        raise ValueError(
            f"The encrypted file size must be a multiple of {AES_BLOCK_SIZE} bytes."
        )

    # 1. Decrypt using AES-256-ECB.
    cipher = AES.new(get_cipher_key(), AES.MODE_ECB)
    decrypted_data = cipher.decrypt(encrypted_data)

    if len(decrypted_data) < HEADER_SIZE:
        raise ValueError("The decrypted file is too small to contain a header.")

    # 2. Parse the 12-byte header.
    expected_size, compressed_size, expected_crc32 = struct.unpack(
        "<III", decrypted_data[:HEADER_SIZE]
    )

    print(f"[+] Expected GVAS size: {expected_size}")
    print(f"[+] GZIP size:          {compressed_size}")
    print(f"[+] Header CRC32:       0x{expected_crc32:08X}")

    # 3. Extract the exact GZIP payload.
    gzip_start = HEADER_SIZE
    gzip_end = gzip_start + compressed_size

    if gzip_end > len(decrypted_data):
        raise ValueError("The declared GZIP size exceeds the available decrypted data.")

    gzip_data = decrypted_data[gzip_start:gzip_end]
    padding = decrypted_data[gzip_end:]

    # 4. Validate trailing zero padding.
    if any(padding):
        raise ValueError(f"Unexpected non-zero padding detected: {padding.hex()}")

    print(f"[+] Final padding:      {len(padding)} bytes")

    # 5. Decompress the GZIP payload.
    gvas_data = gzip.decompress(gzip_data)

    # 6. Validate the decompressed size.
    if len(gvas_data) != expected_size:
        raise ValueError(
            f"Invalid GVAS size: got {len(gvas_data)} bytes, "
            f"expected {expected_size} bytes."
        )

    # 7. Validate CRC32.
    actual_crc32 = calculate_crc32(gvas_data)

    if actual_crc32 != expected_crc32:
        raise ValueError(
            f"CRC32 mismatch: expected 0x{expected_crc32:08X}, "
            f"got 0x{actual_crc32:08X}."
        )

    # 8. Validate the GVAS signature.
    if not gvas_data.startswith(GVAS_SIGNATURE):
        raise ValueError("Invalid GVAS signature.")

    print(f"[+] CRC32 validated:    0x{actual_crc32:08X}")

    # 9. Write the decrypted file.
    output_path.write_bytes(gvas_data)

    print(f"\n[OK] GVAS file saved: {output_path}")
    print(f"[OK] Output size:     {len(gvas_data)} bytes")


# ---------------------------------------------------------------------------
# Encryption
# ---------------------------------------------------------------------------


def encrypt_save(input_path: Path, output_path: Path) -> None:
    """
    Encrypt a GVAS file and reconstruct its original .sav format.

    The process consists of:
        1. Reading and validating the GVAS file.
        2. Compressing the data using GZIP.
        3. Generating the 12-byte header.
        4. Appending the GZIP payload.
        5. Adding zero padding to an AES block boundary.
        6. Encrypting the result using AES-256-ECB.
        7. Writing the encrypted .sav file.

    Args:
        input_path: Path to the source .gvas file.
        output_path: Destination path for the encrypted .sav file.

    Raises:
        ValueError: If the input file is not a valid GVAS file.
        OSError: If reading or writing files fails.
    """
    print(f"[*] Reading GVAS file: {input_path}")

    gvas_data = input_path.read_bytes()

    if not gvas_data.startswith(GVAS_SIGNATURE):
        raise ValueError("The input file does not have a valid GVAS signature.")

    # 1. Compress GVAS data using GZIP.
    gzip_data = gzip.compress(
        gvas_data,
        compresslevel=GZIP_COMPRESSION_LEVEL,
        mtime=0,
    )

    # 2. Generate the external header.
    expected_size = len(gvas_data)
    compressed_size = len(gzip_data)
    crc32_checksum = calculate_crc32(gvas_data)

    header = struct.pack(
        "<III",
        expected_size,
        compressed_size,
        crc32_checksum,
    )

    # 3. Combine the header and compressed payload.
    plaintext = header + gzip_data

    # 4. Add zero padding to match the AES block size.
    padded_plaintext = add_zero_padding(plaintext)
    padding_size = len(padded_plaintext) - len(plaintext)

    # 5. Encrypt using AES-256-ECB.
    cipher = AES.new(get_cipher_key(), AES.MODE_ECB)
    encrypted_data = cipher.encrypt(padded_plaintext)

    # 6. Write the encrypted save file.
    output_path.write_bytes(encrypted_data)

    print(f"[+] GVAS size:        {expected_size} bytes")
    print(f"[+] GZIP size:        {compressed_size} bytes")
    print(f"[+] CRC32:            0x{crc32_checksum:08X}")
    print(f"[+] Padding added:    {padding_size} bytes")

    print(f"\n[OK] SAV file saved: {output_path}")
    print(f"[OK] Output size:     {len(encrypted_data)} bytes")


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------


def create_argument_parser() -> argparse.ArgumentParser:
    """
    Create and configure the command-line argument parser.

    Returns:
        argparse.ArgumentParser: Configured argument parser.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Decrypt and encrypt Professor Layton and the New World "
            "of Steam save files."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        help="Available conversion commands.",
    )

    for command, description in (
        ("decrypt", "Convert an encrypted .sav file into a .gvas file."),
        ("encrypt", "Convert a .gvas file into an encrypted .sav file."),
    ):
        command_parser = subparsers.add_parser(
            command,
            help=description,
            description=description,
        )

        command_parser.add_argument(
            "input",
            type=Path,
            help="Path to the input file.",
        )

        command_parser.add_argument(
            "output",
            type=Path,
            help="Path to the output file.",
        )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """
    Execute the command-line application.

    Args:
        argv: Optional command-line arguments. Uses system arguments
            when omitted.

    Returns:
        int: Process exit code. Zero indicates success.
    """
    parser = create_argument_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "decrypt":
            decrypt_save(args.input, args.output)

        elif args.command == "encrypt":
            encrypt_save(args.input, args.output)

        return 0

    except (OSError, ValueError, EOFError, struct.error, zlib.error) as error:
        parser.exit(1, f"\n[ERROR] {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
