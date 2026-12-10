"""
AES Key Extractor
=================

Extract a 32-byte AES-256 key from the game's executable.

The key is read directly from a fixed file offset and saved as
a binary file named aes_key.bin.

Usage:
    uv run extract-key LaytonGame-Win64-Shipping.exe

Output:
    aes_key.bin
"""

import argparse
from pathlib import Path
from typing import Sequence

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

KEY_OFFSET = 0x0B84AF70
KEY_SIZE = 0x20
OUTPUT_FILENAME = "aes_key.bin"


# ---------------------------------------------------------------------------
# Key extraction
# ---------------------------------------------------------------------------


def extract_aes_key(executable_path: Path, output_path: Path) -> None:
    """
    Extract the AES-256 key from the game executable.

    Args:
        executable_path: Path to the game executable.
        output_path: Destination path for the extracted key.

    Raises:
        FileNotFoundError: If the executable does not exist.
        ValueError: If the executable is too small to contain the key.
        OSError: If reading or writing files fails.
    """
    if not executable_path.is_file():
        raise FileNotFoundError(f"Executable not found: {executable_path}")

    file_size = executable_path.stat().st_size

    if file_size < KEY_OFFSET + KEY_SIZE:
        raise ValueError(
            f"Executable is too small. "
            f"Expected at least 0x{KEY_OFFSET + KEY_SIZE:X} bytes, "
            f"got 0x{file_size:X} bytes."
        )

    with executable_path.open("rb") as executable:
        executable.seek(KEY_OFFSET)
        aes_key = executable.read(KEY_SIZE)

    if len(aes_key) != KEY_SIZE:
        raise ValueError(
            f"Failed to read the complete AES key: "
            f"expected {KEY_SIZE} bytes, got {len(aes_key)}."
        )

    output_path.write_bytes(aes_key)

    print(f"[+] Executable: {executable_path}")
    print(f"[+] Offset:     0x{KEY_OFFSET:08X}")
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
        description="Extract the AES-256 key from the game executable."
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
