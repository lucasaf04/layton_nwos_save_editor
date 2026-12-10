# Professor Layton and the New World of Steam Save Editor

A small Python toolkit to decrypt, encrypt, decode, and encode save files and DailyNazo data from *Professor Layton and the New World of Steam*.

**Note:** This project was created just hours after the game's release. At this stage, it handles save file unpacking and repacking, as well as DailyNazo data decoding and encoding. It does not provide direct save editing functionality.

## Requirements

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)
- The game executable: `LaytonGame-Win64-Shipping.exe` (required for save file operations)
- [uesave](https://github.com/trumank/uesave) (required for converting GVAS files to and from JSON)

## Setup

1. Clone or download this repository.
2. Make sure you have [uv](https://docs.astral.sh/uv/) installed.
3. Install the project dependencies:

   ```bash
   uv sync
   ```

4. Extract the AES key from your local game executable (required only for save file operations):

   ```bash
   uv run extract-key "path/to/LaytonGame-Win64-Shipping.exe"
   ```

The extractor identifies the executable by its SHA-256 hash and uses it to determine the corresponding AES key offset. Only known game builds registered in this project are supported.

The extracted key is saved as `aes_key.bin` in the current working directory. Run the command from the project directory so the save editor can find the key.

**Important:** This repository does not distribute game files, encryption keys, or proprietary assets. You must provide your own legally obtained copy of the game and extract the AES key yourself. Keep `aes_key.bin` private and do not upload or share it.

---

## Save File Operations

The `save-editor` command handles the game's encrypted `.sav` files and converts them to and from GVAS format.

### 1. Decrypt a save file

Convert a `.sav` file into a `.gvas` file:

```bash
uv run save-editor decrypt Slot0.sav Slot0.gvas
```

### 2. Convert GVAS to JSON

Use [uesave](https://github.com/trumank/uesave) to convert the GVAS file into JSON:

```bash
uesave to-json -i Slot0.gvas -o Slot0.json
```

You can now inspect and edit `Slot0.json` using your preferred text editor.

### 3. Convert JSON back to GVAS

After editing the JSON file, rebuild the GVAS file:

```bash
uesave from-json -i Slot0.json -o Slot0.gvas
```

### 4. Encrypt the modified save

Convert the modified GVAS file back into the game's `.sav` format:

```bash
uv run save-editor encrypt Slot0.gvas Slot0_mod.sav
```

Rename `Slot0_mod.sav` to `Slot0.sav` before copying it into the game's save folder.

### Supported Save Files

The tool supports the following save file types:

- `Slot0.sav`
- `Auto0.sav`
- `UserSettings0.sav`

Other numbered variants may also work by replacing `0` with `1`, `2`, or `3`, but these have not been fully verified.

**⚠️ Security Warning:** Do not share your `UserSettings0.sav` file (or `UserSettings1.sav`, `UserSettings2.sav`, or `UserSettings3.sav`). These files store your `EpicAuthToken`, which is sensitive authentication information. Sharing these files could compromise your account. Keep them private and never upload them publicly.

---

## DailyNazo DAT Operations

The `daily-editor` command handles the game's DailyNazo `.dat` files.

Unlike save file operations, DailyNazo files do not require extracting the AES key or using `uesave`.

The tool supports decoding existing DAT files into their original contents and encoding files back into the game's DAT format.

### 1. Decode a DAT file

Convert a DailyNazo DAT file into its original contents:

```bash
uv run daily-editor decode daily20261217.dat daily20261217.json
```

The output file contains the decoded data and can be inspected or modified with a text editor.

### 2. Encode a file into DAT format

After making any desired changes, rebuild the DAT file:

```bash
uv run daily-editor encode daily20261217.json daily20261217.dat
```

The command automatically generates a `manifest.json` file in the same directory as the output DAT file.

### 3. Specify a custom manifest path

You can optionally specify a different output path for the manifest:

```bash
uv run daily-editor encode daily20261217.json daily20261217.dat --manifest custom_manifest.json
```

**Note:** Encoding another DAT file into the same output directory will overwrite the existing `manifest.json` unless a different manifest path is specified.

### How DailyNazo Data Works

DailyNazo puzzle availability involves two separate mechanisms: save file progress and the actual puzzle data provided by the game.

- **Save file (`UserSettings0.sav`):** The `SaveDataDailyQuiz_0` section stores DailyNazo-related progress information: `ServerTimeTicks_0`. Changing the server tick alone does not provide puzzle data that is missing from the game files.

- **Manifest (`manifest.json`):** Identifies the corresponding DAT file and stores its size and MD5 hash. The hash can be used to verify the integrity of the file.

- **DailyNazo data (`dailyYYYYMMDD.dat`):** Contains the actual puzzle data. Decoding it produces a JSON file with entries for individual puzzles. The inspected `daily20261217.dat` contains data for 27 puzzles.

**The save file tracks progress, while the DAT files provide the puzzle content itself.** As a result, modifying the save file cannot unlock puzzles whose data has not been made available to the game.

---

## Disclaimer

This project is an unofficial, community-made tool developed shortly after the game's release for educational purposes, personal experimentation, and save file research.

This is an early experimental tool. Its current functionality is limited to extracting, rebuilding, and converting save files, as well as decoding and encoding DailyNazo data. It does not provide a complete save editor.

It is intended solely to help users understand, extract, modify, and rebuild their own game data. It does not aim to damage, exploit, or interfere with the game, its developers, or other players.

*Professor Layton and the New World of Steam* is a single-player game, and this tool does not provide online cheating functionality or affect other players.

This project is not affiliated with, endorsed by, or associated with LEVEL-5 or any of its subsidiaries.

Always keep backups of your original save files and game data before making any changes. Use at your own risk.

## License

This project is licensed under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/).

You are free to use, modify, and redistribute this project for non-commercial purposes, provided you comply with the license terms.

Commercial use is not permitted.

If you redistribute or modify this project, please retain the original copyright notices and provide appropriate credit to the original project, including a link to this repository.
