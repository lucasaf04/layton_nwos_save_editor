"""
AES Key Extractor
=================

Extract a 32-byte AES-256 key from the game's executable.

The executable is identified by its SHA-256 hash. Each known executable
is associated with its Steam Build ID and the file offset containing
the AES key.

The extracted key is saved as a binary file named aes_key.bin.

Usage:
    uv run extract-key LaytonGame-Win64-Shipping.exe

Output:
    aes_key.bin
"""

import argparse
import hashlib
from collections.abc import Sequence
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

KEY_SIZE = 0x20
OUTPUT_FILENAME = "aes_key.bin"
HASH_CHUNK_SIZE = 1024 * 1024

KNOWN_BUILDS = {
    "4a857db70384f6c83f8f86b76d59fec9419addd86ab618e46af1261494c62cd6": {
        "build_id": "27252488",
        "key_offset": 0x0B84AF70,
    },
    "f94b17a3b44c7bb0ec4e9bb0d295f047f81460371417fda0eb3f2f8f6f245c99": {
        "build_id": "27285336",
        "key_offset": 0x0B84B7A0,
    },
}


# ---------------------------------------------------------------------------
# Executable verification
# ---------------------------------------------------------------------------


def calculate_sha256(file_path: Path) -> str:
    """
    Calculate the SHA-256 hash of a file.

    Args:
        file_path: Path to the file.

    Returns:
        str: SHA-256 hexadecimal digest.
    """
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(HASH_CHUNK_SIZE):
            sha256.update(chunk)

    return sha256.hexdigest()


def identify_executable(executable_path: Path) -> tuple[str, int]:
    """
    Identify a known game executable using its SHA-256 hash.

    Args:
        executable_path: Path to the game executable.

    Returns:
        tuple[str, int]: Steam Build ID and AES key offset.

    Raises:
        FileNotFoundError: If the executable does not exist.
        ValueError: If the executable is not registered.
    """
    if not executable_path.is_file():
        raise FileNotFoundError(f"Executable not found: {executable_path}")

    print(f"[*] Analyzing executable: {executable_path.name}")

    executable_hash = calculate_sha256(executable_path)

    print(f"[+] SHA-256: {executable_hash}")

    build = KNOWN_BUILDS.get(executable_hash)

    if build is None:
        raise ValueError(
            "Unknown executable version. "
            "Its SHA-256 hash is not registered in the known builds database."
        )

    build_id = build["build_id"]
    key_offset = build["key_offset"]

    print(f"[+] Steam Build ID: {build_id}")
    print("[OK] Recognized executable.")

    return build_id, key_offset


# ---------------------------------------------------------------------------
# Key extraction
# ---------------------------------------------------------------------------


def extract_aes_key(executable_path: Path, output_path: Path) -> None:
    """
    Extract the AES-256 key from a recognized game executable.

    Args:
        executable_path: Path to the game executable.
        output_path: Destination path for the extracted key.

    Raises:
        FileNotFoundError: If the executable does not exist.
        ValueError: If the executable is unknown or too small to contain
            the key.
        OSError: If reading or writing files fails.
    """
    build_id, key_offset = identify_executable(executable_path)

    file_size = executable_path.stat().st_size

    if file_size < key_offset + KEY_SIZE:
        raise ValueError(
            f"Executable is too small. "
            f"Expected at least 0x{key_offset + KEY_SIZE:X} bytes, "
            f"got 0x{file_size:X} bytes."
        )

    with executable_path.open("rb") as executable:
        executable.seek(key_offset)
        aes_key = executable.read(KEY_SIZE)

    if len(aes_key) != KEY_SIZE:
        raise ValueError(
            f"Failed to read the complete AES key: "
            f"expected {KEY_SIZE} bytes, got {len(aes_key)}."
        )

    output_path.write_bytes(aes_key)

    print(f"[+] Key offset: 0x{key_offset:08X}")
    print(f"[+] Key size:   {len(aes_key)} bytes")
    print(f"[OK] AES key saved: {output_path}")


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse command-line arguments and extract the AES key.

    Args:
        argv: Optional command-line arguments.

    Returns:
        int: Process exit code.
    """
    parser = argparse.ArgumentParser(
        description="Extract the AES-256 key from a recognized game executable."
    )

    parser.add_argument(
        "executable",
        type=Path,
        help="Path to LaytonGame-Win64-Shipping.exe.",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(OUTPUT_FILENAME),
        help=f"Output key file (default: {OUTPUT_FILENAME}).",
    )

    args = parser.parse_args(argv)

    try:
        extract_aes_key(args.executable, args.output)
        return 0

    except (OSError, ValueError) as error:
        parser.exit(1, f"\n[ERROR] {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
