# Professor Layton and the New World of Steam Save Editor

A small Python tool to decrypt and encrypt save files from *Professor Layton and the New World of Steam*.

**Note:** This project was created just hours after the game's release. At this stage, it only handles the unpacking and repacking of save files. It does not provide direct save editing functionality.

## Requirements

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)
- The game executable: `LaytonGame-Win64-Shipping.exe`
- [uesave](https://github.com/trumank/uesave) for converting GVAS files to and from JSON.

## Setup

1. Clone or download this repository.
2. Make sure you have [uv](https://docs.astral.sh/uv/) installed.
3. Install the project dependencies:

   ```bash
   uv sync
   ```

4. Extract the AES key from your local game executable:

   ```bash
   uv run extract-key "path/to/LaytonGame-Win64-Shipping.exe"
   ```

This generates an `aes_key.bin` file in the current working directory. Run the command from the project directory so the save editor can find the key.

**Important:** This repository does not distribute game files, encryption keys, or proprietary assets. You must provide your own legally obtained copy of the game and extract the AES key yourself. Keep `aes_key.bin` private and do not upload or share it.

## Usage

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

## Supported Save Files

The tool supports the following save file types:

- `Slot0.sav`
- `Auto0.sav`
- `UserSettings0.sav`

Other numbered variants may also work by replacing `0` with `1`, `2`, or `3`, but these have not been fully verified.

**⚠️ Security Warning:** Do not share your `UserSettings0.sav` file (or `UserSettings1.sav`, `UserSettings2.sav`, or `UserSettings3.sav`). These files contain your `EpicAuthToken`, which is sensitive authentication information. Sharing these files could compromise your account. Keep them private and never upload them publicly.

## Disclaimer

This project is an unofficial, community-made tool developed shortly after the game's release for educational purposes, personal experimentation, and save file research.

This is an early experimental tool. Its current purpose is limited to extracting, rebuilding, and converting save files. It does not provide a complete save editor.

It is intended solely to help users understand, extract, modify, and rebuild their own game save files. It does not aim to damage, exploit, or interfere with the game, its developers, or other players.

*Professor Layton and the New World of Steam* is a single-player game, and this tool does not provide online cheating functionality or affect other players.

This project is not affiliated with, endorsed by, or associated with LEVEL-5 or any of its subsidiaries.

Always keep backups of your original save files before making any changes. Use at your own risk.

## License

This project is licensed under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/).

You are free to use, modify, and redistribute this project for non-commercial purposes, provided you comply with the license terms.

Commercial use is not permitted.

If you redistribute or modify this project, please retain the original copyright notices and provide appropriate credit to the original project, including a link to this repository.
