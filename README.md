# Roblox Cache  Extractor

<div align="center">

<img src="https://github.com/bloonkyyrr/Roblox-Cache-Extractor/blob/main/.readme/images/Roblox-Audio-Extractor%20Logo.png" alt="" width="300px">

**A fast, modern GUI tool for extracting and converting files from the Roblox cache**

![GitHub Release](https://img.shields.io/github/v/release/bloonkyyrr/Roblox-Cache-Extractor?label=Release&color=green&logo=github)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-orange.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![GitHub stars](https://img.shields.io/github/stars/bloonkyyrr/Roblox-Cache-Extractor?style=social)](https://github.com/bloonkyyrr/Roblox-Cache-Extractor/stargazers)

</div>

## Features

- **Modern GUI** - Built with PyQt5 and PyQt-Fluent-Widgets for a clean, responsive experience
- **Automatic scanning** - Scans the Roblox cache directory and finds cached files quickly
- **Audio extraction** - Extracts hidden OGG audio files from the cache
- **Mesh extraction** - Finds Roblox mesh models in the cache and converts them to readable `.obj` files
- **Readable audio filenames** - Audio files use numbered names with duration, such as `00001-02M-03S.ogg`
- **Full cache asset extraction** - Exports images, textures, audio, meshes, models/places, animations, fonts, video, scripts, metadata, and unrecognized cache content
- **Asset IDs in filenames** - Adds the asset ID in brackets at the end of the filename when it is available
- **Smart sorting** - Two sorting methods:
  - **By duration**: groups audio by length (requires FFmpeg)
  - **By size**: groups files by size (does not require FFmpeg)
- **Format conversion** - Optional OGG to MP3 conversion (requires FFmpeg)
- **Multithreading** - Configurable thread count (1-128 threads) for fast extraction
- **Duplicate detection** - Hash-based detection prevents extracting the same file twice
- **Extraction history** - Keeps a history of extracted files and skips content that was already processed
- **Cache management** - Built-in cache cleaner to clear audio cache before extracting audio for a specific game
- **Theme support** - Dark mode, light mode, and follow system theme
- **Live progress** - Live progress tracking with speed and estimated time remaining

### Cache Asset Export

Use **Extract → Extract All Assets** to export recognized assets into categories under `extracted_assets` (or `CacheAssets` in the configured output directory). The Images, Textures, Meshes, and Models & More pages can also export their categories separately. Extraction removes Roblox `RBXH` cache wrappers and keeps the original asset bytes. Unrecognized content is saved as `.bin` under `Other` instead of being dropped silently. `manifest.csv` records the cache file and source URL for each numbered output file.

On the **Extract Textures** and **Extract All Assets** pages, enable **Also export KTX2 textures as PNG** to keep the original `.ktx2` file and also generate a `.png` from the supported base mip. This option is enabled by default. Conversion supports common BC, ETC2, ASTC, and uncompressed formats, plus Zstandard and ZLIB supercompression. BasisLZ textures can also be converted when the Khronos `ktx` command line tool is available in PATH. Install the project's `requirements.txt` to get the built-in decoding dependencies. Array and cube textures currently export only the first layer/face.

Supported formats include PNG/JPEG/GIF/BMP/WebP/TIFF/AVIF/HEIC/SVG images, KTX/KTX2/DDS textures, OGG/MP3/WAV/FLAC/M4A/AAC/AIFF audio, Roblox mesh models, RBXM/RBXMX/RBXL/RBXLX models and places, animation sequences, TTF/OTF/WOFF fonts, WebM/MP4/AVI/MPEG-TS/fMP4 video, and JSON/XML/HLS metadata. Video playlists and cached segments are exported separately; the extractor does not rebuild segmented HLS video.

<p align="center">
  <img src="https://github.com/bloonkyyrr/Roblox-Cache-Extractor/blob/main/.readme/images/GUI-Screenshot.png" alt="GUI screenshot" width="600">
</p>

## System Requirements

- **Python**: 3.7 or newer
- **Operating System**: Windows
- **FFmpeg**: required for MP3 conversion and duration-based sorting
- **Dependencies**: PyQt5, PyQt-Fluent-Widgets, and other Python packages (see `requirements.txt`)

## Installation

### Option 1: Run from Source

1. **Clone the repository**
   ```bash
   git clone https://github.com/bloonkyyrr/Roblox-Cache-Extractor.git
   cd Roblox-Cache-Extractor
   ```

2. **Install dependencies**
   - **Windows**: double-click `install_dependencies.bat`.

3. **Install FFmpeg** (optional but recommended)
   - **Windows**: download it from the [official website](https://ffmpeg.org/download.html) and add it to PATH.

4. **Run the application**
   ```bash
   python main.py
   ```

### Option 2: Use the Prebuilt Executable (Windows)

Download the latest `.exe` release from the [Releases page](https://github.com/bloonkyyrr/Roblox-Cache-Extractor/releases).

## Usage

### Main Interface

The application uses a modern tabbed interface with these sections:

1. **Home** - quick overview and shortcuts to the main features
2. **Extract Audio** - the main extraction page with all options
3. **Clear Cache** - cache management tool
4. **Extraction History** - view and manage extraction history
5. **Settings** - language, theme, and performance settings
6. **About** - application information and links

### Audio Extraction Workflow

1. **Select directory**: choose the Roblox cache directory (the default path is detected automatically)
2. **Select sorting method**:
   - **Sort by duration**: group files by audio length (requires FFmpeg)
   - **Sort by size**: group files by file size
3. **Configure options**:
   - Thread count (1-128, default: 2x CPU core count)
   - MP3 conversion (on/off)
4. **Start extraction**: click "Start Extraction" and watch the live progress
5. **View results**: the output directory opens automatically when extraction finishes

### Categories

#### Duration-based categories:
- `ultra_short_0-5s` - sound effects, notification sounds (0-5 seconds)
- `short_5-15s` - short sound effects, notification sounds (5-15 seconds)
- `medium_15-60s` - loop music, short background audio (15-60 seconds)
- `long_60-300s` - full music, long background audio (1-5 minutes)
- `ultra_long_300s+` - long music, speech (5 minutes or more)

#### Size-based categories:
- `ultra_small_0-50KB` - very small audio clips (0-50KB)
- `small_50-200KB` - small audio clips (50KB-200KB)
- `medium_200KB-1MB` - medium audio files (200KB-1MB)
- `large_1MB-5MB` - large audio files (1MB-5MB)
- `ultra_large_5MB+` - very large audio files (5MB or more)

### Cache Management

Use the cache tab to clear audio cache before extracting audio for a specific game:

1. Clear the cache
2. Start the target game and wait for it to load fully
3. Return to the extractor and extract audio

This ensures that you only extract audio from the game you want.

## Advanced Features

### Configuration

Settings are saved automatically in `~/.roblox_audio_extractor/config.json`:

- Default thread count
- Theme preference (dark/light/auto)
- Default MP3 conversion setting
- Last used directory

### Extraction History

- History is stored in `~/.roblox_audio_extractor/extracted_history.json`
- Prevents extracting the same file twice
- Can be cleared from the History tab

### Performance Tips

- **Thread count**: more threads increase speed but use more CPU
- **Recommended**: 2x CPU core count (calculated automatically)
- **Maximum**: 128 threads (use with care)

## Troubleshooting

**Q: The extractor cannot find any audio files?**  
A: Make sure you selected the Roblox cache storage directory. Newer installations usually use `%TEMP%\Roblox\rbx-storage` or `%LOCALAPPDATA%\Roblox\rbx-storage`; older installations may use `%TEMP%\Roblox\http`. The app tries to pick an existing directory automatically, and you can also browse to another cache directory manually.

**Q: Duration sorting does not work?**  
A: This feature requires FFmpeg. Make sure it is installed and available in the system PATH.

**Q: The extracted audio file does not play?**  
A: Some cache files may be damaged or incomplete. Try the MP3 conversion option; it can sometimes fix playback problems.

**Q: How do I extract audio from only one game?**  
A: Use the cache cleaner first, then load only the game you want before extracting.

## Contributing

Contributions are welcome! Feel free to open a Pull Request. For major changes:

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the GNU Affero General Public License v3.0 (AGPLv3) - see the [LICENSE](LICENSE) file for details.

Main requirements of the AGPLv3 license:
- If you distribute copies of this program, you must provide the full source code
- If you modify this program, you must distribute your changes under the same license
- If you provide the program's functionality over a network, you must provide the full source code
- You must keep the original copyright notice

## Acknowledgements

- Thanks to all contributors and users of this tool
- PyQt5 and PyQt-Fluent-Widgets for the excellent GUI framework
- FFmpeg for audio processing
- The Python community for great libraries and support

## Contact

- **GitHub Issues**: [Report a bug or request a feature](https://github.com/bloonkyyrr/Roblox-Cache-Extractor/issues)
- **Email**: muxian0219@qq.com

---

<div align="center">
  <sub>| Remember to star this project!</sub>
</div>
