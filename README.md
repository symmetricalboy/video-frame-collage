# Video Frame Collage

A professional Windows application for creating sequential frame collages from videos. Extract frames at 1fps intervals and automatically arrange them into beautiful, high-resolution grid layouts with real-time progress tracking.

## ✨ Features

- **YouTube & Local File Support** - Process videos from URLs or local files
- **Real-time Progress Updates** - Live status tracking during frame extraction and processing
- **Smart Grid Layout** - Automatic square grid calculation for optimal viewing
- **Border Detection** - Removes letterboxing/pillarboxing automatically  
- **Tight Frame Packing** - No wasted space between frames for maximum content density
- **High Resolution Output** - ~10240x10240px collages with professional quality
- **Beautiful Custom Icon** - Film strip design for professional Windows integration
- **Silent Operation** - No console windows or interruptions during processing
- **Smart Defaults** - Downloads folder output with intelligent path handling
- **GitHub Integration** - Direct link to repository for updates and support

## 🚀 Quick Start

### Option 1: Portable .exe (Recommended) ⚡

1. **Download** `VideoFrameCollage.exe` from the latest release
2. **Double-click** to run - **NO INSTALLATION NEEDED!**
3. **Paste** YouTube URL or select local video file
4. **Click** "Create Collage" and enjoy! ✨

*The portable .exe (~35MB) includes everything: Python, GUI, and all dependencies! Features beautiful custom icon and professional Windows integration.*

### Option 2: From Source (Developers)

```bash
# Prerequisites: Python 3.8+ and FFmpeg
pip install -r requirements.txt

# GUI Version
python video_collage_gui.py

# Command Line
python video_frame_collage.py "https://youtu.be/VIDEO_ID"
python video_frame_collage.py "your_video.mp4"
```

## 📋 Requirements

### For Portable .exe Users

- **FFmpeg** only (for video processing)
- Everything else is built-in! 🎉

### For Source Code Users

- **Python 3.8+**
- **FFmpeg** (must be in PATH)
- **Dependencies**: Pillow, yt-dlp, numpy

## 🔨 Building the .exe from Source

If you want to build the executable yourself, follow these steps:

1. **Clone the repository:**

    ```bash
    git clone https://github.com/symmetricalboy/video-frame-collage.git
    cd video-frame-collage
    ```

2. **Create a virtual environment:**

    ```bash
    python -m venv .venv
    .\.venv\Scripts\activate
    ```

3. **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    pip install pyinstaller
    ```

4. **Run PyInstaller:**

    Use the following command to create a single, portable `.exe` file. The result will be in the `dist` folder.

    ```bash
    pyinstaller --noconfirm --onefile --windowed --icon "video-frame-collage.ico" --add-data "video-frame-collage.ico;." --add-data "video-frame-collage.png;." "video_collage_gui.py" -n "VideoFrameCollage"
    ```

5. **Copy and cleanup:**

    ```powershell
    Copy-Item dist\VideoFrameCollage.exe . -Force
    Remove-Item -Recurse -Force build, dist
    Remove-Item VideoFrameCollage.spec
    deactivate
    Remove-Item -Recurse -Force .venv
    ```

### 🔧 Build Notes

- **Virtual Environment Required:** Always use a virtual environment to avoid bundling your entire global Python installation (~35MB vs 200MB+)
- **Icon Cache Issues:** If the file icon doesn't appear, clear Windows icon cache:

  ```powershell
  taskkill /IM explorer.exe /F
  Remove-Item -Path "$env:localappdata\IconCache.db" -Force -ErrorAction SilentlyContinue
  Start-Process explorer.exe
  ```

- **Build Time:** Takes ~2-3 minutes depending on your system
- **File Size:** Final `.exe` should be approximately 35MB

**Note:** The `.exe` is not committed to git - download it from [GitHub Releases](https://github.com/symmetricalboy/video-frame-collage/releases) instead!

## 🎯 How It Works

1. **Analyze** video duration and dimensions with real-time feedback
2. **Extract** frames at 1-second intervals with live progress tracking
3. **Detect** and crop consistent borders using consensus analysis
4. **Arrange** frames in optimal square grid with tight packing
5. **Export** high-quality PNG collage to Downloads folder (or custom location)

## 📊 Output Examples

| Video Length | Frames | Grid Size | Typical Output Dimensions |
|--------------|--------|-----------|---------------------------|
| 3 minutes    | 180    | 14×14     | ~10240×7300px            |
| 5 minutes    | 300    | 18×17     | ~10240×9600px            |
| 10 minutes   | 600    | 25×24     | ~10240×9800px            |

*Actual dimensions vary based on frame content and tight packing optimization*

## 🛠️ Advanced Features

- **Consensus Border Detection** - Analyzes multiple frames for consistent cropping
- **Liberal Boundary Logic** - Maximizes content preservation across all frames
- **Aspect Ratio Preservation** - Maintains natural frame proportions with letterboxing
- **Smart Grid Calculation** - Handles edge cases and incomplete rows automatically
- **Progress Optimization** - Updates every 10 frames to prevent GUI overwhelm
- **Professional Windows Integration** - Custom icon, proper file associations, silent operation

## 🎬 Perfect For

- **Content creators** showcasing video progression
- **Video analysis** and frame-by-frame review  
- **Social media** content creation
- **Educational materials** demonstrating processes
- **Archival purposes** creating visual summaries

## 🤝 Contributing

Contributions welcome! Open an issue or submit a pull request.

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.
