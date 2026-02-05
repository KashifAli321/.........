# Video Splitter & Merger (Windows 11 .exe)

This project provides a Windows-friendly desktop app for splitting and merging videos in bulk, plus custom split/merge workflows. It uses **FFmpeg** under the hood and a simple Tkinter GUI.

## Features

- **Bulk Split**: Split multiple videos into equal-length segments.
- **Custom Split**: Split a single video by custom time ranges.
- **Bulk Merge**: Merge videos in **each subfolder** of a chosen parent folder.
- **Custom Merge**: Merge any selected files in the order you pick.

## Requirements

- Windows 11
- [FFmpeg](https://ffmpeg.org/) installed and available on `PATH`

## Run the app (development)

```bash
python app/main.py
```

## Build a Windows .exe

1. Install dependencies:
   ```bash
   pip install pyinstaller
   ```
2. Build:
   ```bash
   pyinstaller --onefile --windowed --name "VideoSplitter" app/main.py
   ```
3. The `.exe` will be in the `dist/` directory.

## Usage Notes

- Time format accepts `HH:MM:SS` or `HH:MM:SS.mmm`.
- Bulk merge expects a parent folder where each subfolder contains videos to merge.
- The app generates output folders/files under the chosen output directory.

