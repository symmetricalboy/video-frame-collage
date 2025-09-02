#!/usr/bin/env python3
"""
Video Frame Collage Tool

This tool uses FFmpeg to extract frames from a video file at 1fps and creates
a sequential collage of the resulting images in a single 10240x10240px PNG file.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Tuple, List, Optional
from urllib.parse import urlparse

from PIL import Image
import numpy as np
import yt_dlp

# Windows-specific subprocess flags to suppress console windows
def get_subprocess_kwargs():
    """Get subprocess kwargs to suppress console windows on Windows."""
    if sys.platform == 'win32':
        return {'creationflags': subprocess.CREATE_NO_WINDOW}
    return {}


class VideoFrameCollage:
    def __init__(self, input_source: str, output_image: str = None, progress_callback=None):
        self.input_source = input_source
        self.is_url = self.is_youtube_url(input_source)
        self.downloaded_video_path = None
        self.progress_callback = progress_callback or print  # Default to print if no callback
        
        if self.is_url:
            # For URLs, we'll determine the output filename after downloading
            self.output_image = Path(output_image) if output_image else None
        else:
            # For local files
            if not input_source or not input_source.strip():
                raise ValueError("Input source cannot be empty")
            self.input_video = Path(input_source)
            self.output_image = Path(output_image) if output_image else self.input_video.with_suffix('.png')
        
        self.temp_dir = None
        self.max_dimension = 10240  # Maximum dimension for the larger side
        
    def __enter__(self):
        self.temp_dir = tempfile.mkdtemp()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def is_youtube_url(self, url: str) -> bool:
        """Check if the input is a YouTube URL."""
        if not url or not url.strip():
            return False
            
        youtube_patterns = [
            r'(https?://)?(www\.)?(youtube|youtu|youtube-nocookie)\.(com|be)/',
            r'(https?://)?youtu\.be/',
        ]
        
        for pattern in youtube_patterns:
            if re.match(pattern, url, re.IGNORECASE):
                return True
        return False
    
    def download_youtube_video(self) -> Path:
        """Download a YouTube video and return the path to the downloaded file."""
        self.progress_callback(f"Downloading video from YouTube...")
        
        # Configure yt-dlp options
        ydl_opts = {
            'format': 'best[ext=mp4]/best',  # Prefer mp4, fallback to best available
            'outtmpl': os.path.join(self.temp_dir, 'downloaded_video.%(ext)s'),
            'quiet': True,  # Reduce output noise
            'no_warnings': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info to get the final filename
                info = ydl.extract_info(self.input_source, download=False)
                video_title = info.get('title', 'video')
                
                # Download the video
                ydl.download([self.input_source])
                
                # Find the downloaded file
                for file in os.listdir(self.temp_dir):
                    if file.startswith('downloaded_video.'):
                        downloaded_path = Path(self.temp_dir) / file
                        self.downloaded_video_path = downloaded_path
                        
                        # Set output filename if not specified
                        if self.output_image is None:
                            safe_title = re.sub(r'[<>:"/\\|?*]', '_', video_title)
                            downloads_dir = Path.home() / "Downloads"
                            self.output_image = downloads_dir / f"{safe_title}.png"
                        
                        self.progress_callback(f"Downloaded: {video_title}")
                        return downloaded_path
                
                raise RuntimeError("Downloaded video file not found")
                
        except Exception as e:
            raise RuntimeError(f"Failed to download YouTube video: {str(e)}")
    
    def check_ffmpeg(self) -> bool:
        """Check if FFmpeg is available."""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True, **get_subprocess_kwargs())
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def get_video_info(self, video_path: Path) -> dict:
        """Get video information using FFprobe."""
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            str(video_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, **get_subprocess_kwargs())
            info = json.loads(result.stdout)
            
            # Find the video stream
            video_stream = None
            for stream in info['streams']:
                if stream['codec_type'] == 'video':
                    video_stream = stream
                    break
            
            if not video_stream:
                raise ValueError("No video stream found in the input file")
            
            duration = float(info['format']['duration'])
            width = int(video_stream['width'])
            height = int(video_stream['height'])
            
            return {
                'duration': duration,
                'width': width,
                'height': height,
                'frames_at_1fps': int(duration)
            }
            
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to get video info: {e.stderr}")
        except json.JSONDecodeError:
            raise RuntimeError("Failed to parse FFprobe output")
    
    def calculate_grid_layout(self, num_frames: int) -> Tuple[int, int, int]:
        """
        Calculate a square grid layout for the given number of frames.
        Returns (grid_cols, grid_rows, total_frames_needed)
        """
        # Use a square grid
        grid_size = math.ceil(math.sqrt(num_frames))
        total_frames_needed = grid_size * grid_size
        
        return grid_size, grid_size, total_frames_needed
    
    def extract_frames(self, video_path: Path, duration: float, total_frames_needed: int) -> List[Path]:
        """Extract frames from video using FFmpeg."""
        frames_dir = Path(self.temp_dir) / "frames"
        frames_dir.mkdir(exist_ok=True)
        
        # Calculate the time interval to get the exact number of frames we need
        # We want to spread total_frames_needed evenly across the video duration
        time_interval = duration / total_frames_needed
        
        frame_paths = []
        
        for i in range(total_frames_needed):
            timestamp = i * time_interval
            frame_path = frames_dir / f"frame_{i:06d}.png"
            
            cmd = [
                'ffmpeg',
                '-y',  # Overwrite output files
                '-v', 'quiet',  # Reduce verbosity
                '-ss', str(timestamp),  # Seek to timestamp
                '-i', str(video_path),
                '-vframes', '1',  # Extract 1 frame
                '-f', 'image2',
                str(frame_path)
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True, **get_subprocess_kwargs())
                frame_paths.append(frame_path)
                self.progress_callback(f"Extracting frames: {i + 1}/{total_frames_needed} ({(i+1)/total_frames_needed*100:.1f}%)")
            except subprocess.CalledProcessError as e:
                self.progress_callback(f"Warning: Failed to extract frame at {timestamp:.2f}s")
                # Create a black frame as fallback
                black_frame = Image.new('RGB', (1920, 1080), color='black')
                black_frame.save(frame_path)
                frame_paths.append(frame_path)
        
        self.progress_callback(f"Frame extraction completed: {len(frame_paths)} frames ready")
        return frame_paths
    
    def filter_mismatched_frames(self, frame_paths: List[Path], expected_width: int, expected_height: int) -> List[Path]:
        """
        Remove frames that don't match the expected video dimensions (like watermarks/avatars).
        """
        if not frame_paths:
            return frame_paths
        
        filtered_frames = []
        expected_aspect_ratio = expected_width / expected_height
        tolerance = 0.05  # 5% tolerance for aspect ratio differences
        
        self.progress_callback("Filtering frames with mismatched dimensions...")
        skipped_count = 0
        
        for i, frame_path in enumerate(frame_paths):
            if not frame_path.exists():
                continue
                
            try:
                # Load frame and check dimensions
                frame = Image.open(frame_path)
                frame_width, frame_height = frame.size
                frame_aspect_ratio = frame_width / frame_height
                
                # Check if dimensions match expected video format
                width_matches = frame_width == expected_width
                height_matches = frame_height == expected_height
                aspect_ratio_close = abs(frame_aspect_ratio - expected_aspect_ratio) <= tolerance
                
                if width_matches and height_matches:
                    # Perfect match - definitely a video frame
                    filtered_frames.append(frame_path)
                elif aspect_ratio_close:
                    # Close enough aspect ratio - probably a video frame
                    filtered_frames.append(frame_path)
                else:
                    # Different dimensions/aspect ratio - likely watermark/avatar
                    self.progress_callback(f"Skipping mismatched frame {i + 1}: {frame_width}x{frame_height}")
                    skipped_count += 1
                
            except Exception as e:
                self.progress_callback(f"Warning: Failed to process frame {frame_path.name}")
                continue
        
        self.progress_callback(f"Filtered out {skipped_count} mismatched frames, kept {len(filtered_frames)} frames")
        return filtered_frames
    
    def analyze_border_consensus(self, frame_paths: List[Path], sample_size: int = 10, threshold: int = 10) -> Tuple[int, int, int, int]:
        """
        Analyze multiple frames to determine consistent border crop boundaries.
        
        Returns:
            Tuple of (left, top, right, bottom) crop boundaries to apply to ALL frames
        """
        self.progress_callback("Analyzing frames to determine consistent crop boundaries...")
        
        # Sample frames evenly throughout the video
        sample_indices = np.linspace(0, len(frame_paths) - 1, min(sample_size, len(frame_paths)), dtype=int)
        
        crop_boundaries = []
        
        for idx in sample_indices:
            frame_path = frame_paths[idx]
            if not frame_path.exists():
                continue
                
            try:
                frame = Image.open(frame_path)
                img_array = np.array(frame)
                
                # Handle both RGB and grayscale
                if len(img_array.shape) == 3:
                    is_dark = np.all(img_array <= threshold, axis=2)
                else:
                    is_dark = img_array <= threshold
                
                height, width = is_dark.shape
                
                # Find content boundaries for this frame
                top = 0
                for i in range(height):
                    if not np.all(is_dark[i, :]):
                        top = i
                        break
                
                bottom = height - 1
                for i in range(height - 1, -1, -1):
                    if not np.all(is_dark[i, :]):
                        bottom = i
                        break
                
                left = 0
                for i in range(width):
                    if not np.all(is_dark[:, i]):
                        left = i
                        break
                
                right = width - 1
                for i in range(width - 1, -1, -1):
                    if not np.all(is_dark[:, i]):
                        right = i
                        break
                
                crop_boundaries.append((left, top, right, bottom))
                
            except Exception as e:
                self.progress_callback(f"Warning: Failed to analyze frame {frame_path.name}")
                continue
        
        if not crop_boundaries:
            # No valid samples, return no crop
            return (0, 0, 0, 0)
        
        # Calculate consensus boundaries (use most liberal crop to maximize content)
        lefts, tops, rights, bottoms = zip(*crop_boundaries)
        
        # Use the most liberal (largest) crop to capture maximum content from typical frames
        consensus_left = min(lefts)    # Take the leftmost boundary
        consensus_top = min(tops)      # Take the topmost boundary  
        consensus_right = max(rights)  # Take the rightmost boundary
        consensus_bottom = max(bottoms) # Take the bottommost boundary
        
        self.progress_callback(f"Border detection complete - crop area determined")
        
        return (consensus_left, consensus_top, consensus_right, consensus_bottom)
    
    def apply_consistent_crop(self, image: Image.Image, crop_bounds: Tuple[int, int, int, int]) -> Image.Image:
        """
        Apply consistent crop boundaries to an image.
        
        Args:
            image: PIL Image to crop
            crop_bounds: Tuple of (left, top, right, bottom) boundaries
            
        Returns:
            Cropped PIL Image
        """
        left, top, right, bottom = crop_bounds
        
        # Validate boundaries
        width, height = image.size
        if left >= right or top >= bottom or right >= width or bottom >= height:
            # Invalid crop bounds, return original
            return image
        
        # Apply the crop
        return image.crop((left, top, right + 1, bottom + 1))
    
    def create_collage(self, frame_paths: List[Path], grid_size: int) -> Tuple[int, int]:
        """Create a square collage with tightly packed frames."""
        
        # Calculate the target size for each frame slot in the grid
        target_frame_size = self.max_dimension // grid_size
        
        # Calculate actual rows needed (don't create empty rows)
        actual_frames = len([p for p in frame_paths if p.exists()])
        actual_rows = math.ceil(actual_frames / grid_size)
        
        # Analyze frames to determine consistent crop boundaries
        crop_bounds = self.analyze_border_consensus(frame_paths)
        
        # First pass: calculate frame dimensions and total collage size
        frame_info = []
        max_frame_height_per_row = [0] * actual_rows  # Only create rows we need
        max_frame_width_per_col = [0] * grid_size
        
        self.progress_callback("Calculating frame dimensions...")
        for i, frame_path in enumerate(frame_paths):
            if not frame_path.exists():
                frame_info.append(None)
                continue
                
            try:
                # Load frame and apply consistent crop
                frame = Image.open(frame_path)
                frame = self.apply_consistent_crop(frame, crop_bounds)
                original_width, original_height = frame.size
                
                # Calculate grid position
                row = i // grid_size
                col = i % grid_size
                
                # Skip if this frame would be in a row we're not creating
                if row >= actual_rows:
                    frame_info.append(None)
                    continue
                
                # Calculate scaling to fit within target_frame_size while maintaining aspect ratio
                scale_factor = min(target_frame_size / original_width, target_frame_size / original_height)
                
                # Calculate new dimensions maintaining aspect ratio
                new_width = int(original_width * scale_factor)
                new_height = int(original_height * scale_factor)
                
                frame_info.append({
                    'path': frame_path,
                    'original_size': (original_width, original_height),
                    'scaled_size': (new_width, new_height),
                    'row': row,
                    'col': col
                })
                
                # Track maximum dimensions per row/column for tight packing
                max_frame_height_per_row[row] = max(max_frame_height_per_row[row], new_height)
                max_frame_width_per_col[col] = max(max_frame_width_per_col[col], new_width)
                
                # Update progress every 10 frames to avoid overwhelming the GUI
                if (i + 1) % 10 == 0 or (i + 1) == len(frame_paths):
                    progress_pct = (i + 1) / len(frame_paths) * 100
                    self.progress_callback(f"Calculating dimensions: {i + 1}/{len(frame_paths)} ({progress_pct:.1f}%)")
                
            except Exception as e:
                self.progress_callback(f"Warning: Failed to process frame {frame_path.name}")
                frame_info.append(None)
                continue
        
        # Calculate total collage dimensions based on actual frame sizes
        total_width = sum(max_frame_width_per_col)
        total_height = sum(max_frame_height_per_row)
        
        self.progress_callback(f"Creating tightly packed collage: {total_width}x{total_height}px")
        
        # Create the final collage canvas
        collage = Image.new('RGB', (total_width, total_height), color='black')
        
        # Second pass: place frames in the collage
        row_y_positions = [0]
        for row_height in max_frame_height_per_row[:-1]:
            row_y_positions.append(row_y_positions[-1] + row_height)
            
        col_x_positions = [0]
        for col_width in max_frame_width_per_col[:-1]:
            col_x_positions.append(col_x_positions[-1] + col_width)
        
        for i, info in enumerate(frame_info):
            if info is None:
                continue
                
            try:
                # Load frame, apply consistent crop, and resize
                frame = Image.open(info['path'])
                frame = self.apply_consistent_crop(frame, crop_bounds)
                frame = frame.resize(info['scaled_size'], Image.Resampling.LANCZOS)
                
                # Calculate position for tight packing
                x = col_x_positions[info['col']]
                y = row_y_positions[info['row']]
                
                # Paste the frame directly without centering
                collage.paste(frame, (x, y))
                
                # Update progress every 10 frames  
                if (i + 1) % 10 == 0 or (i + 1) == len(frame_paths):
                    progress_pct = (i + 1) / len(frame_paths) * 100
                    self.progress_callback(f"Placing frames: {i + 1}/{len(frame_paths)} ({progress_pct:.1f}%)")
                
            except Exception as e:
                self.progress_callback(f"Warning: Failed to place frame {info['path'].name}")
                continue
        
        # Save the final collage
        self.progress_callback(f"Saving collage to {self.output_image}")
        collage.save(self.output_image, 'PNG', optimize=True)
        
        return total_width, total_height
    
    def create_collage_from_video(self) -> None:
        """Main method to create the frame collage."""
        if not self.check_ffmpeg():
            raise RuntimeError("FFmpeg is not installed or not in PATH")
        
        # Determine the video file to process
        if self.is_url:
            # Download YouTube video
            video_path = self.download_youtube_video()
        else:
            # Use local file
            if not self.input_video.exists():
                raise FileNotFoundError(f"Input video file not found: {self.input_video}")
            video_path = self.input_video
        
        self.progress_callback(f"Processing video: {video_path.name}")
        
        # Get video information
        video_info = self.get_video_info(video_path)
        self.progress_callback(f"Video: {video_info['duration']:.1f}s, {video_info['width']}x{video_info['height']}px, {video_info['frames_at_1fps']} frames at 1fps")
        
        # Calculate square grid layout
        grid_size, _, total_frames_needed = self.calculate_grid_layout(video_info['frames_at_1fps'])
        self.progress_callback(f"Grid layout: {grid_size}x{grid_size} ({total_frames_needed} frames to extract)")
        
        # Extract frames
        self.progress_callback("Starting frame extraction...")
        frame_paths = self.extract_frames(video_path, video_info['duration'], total_frames_needed)
        
        # Filter out frames with mismatched dimensions (like watermarks/avatars)
        filtered_frame_paths = self.filter_mismatched_frames(
            frame_paths, video_info['width'], video_info['height']
        )
        
        # Create collage with filtered frames
        self.progress_callback("Building collage...")
        final_width, final_height = self.create_collage(filtered_frame_paths, grid_size)
        
        self.progress_callback(f"Collage created successfully! ({final_width}x{final_height}px)")


def main():
    parser = argparse.ArgumentParser(
        description="Create a sequential frame collage from a video file or YouTube URL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s input.mp4
  %(prog)s input.mp4 -o collage.png
  %(prog)s /path/to/video.mp4 --output /path/to/output.png
  %(prog)s "https://www.youtube.com/watch?v=VIDEO_ID"
  %(prog)s "https://youtu.be/VIDEO_ID" -o my_collage.png

The tool will create a square PNG collage with tightly packed frames.
The collage size is approximately 10240x10240px. Frames are sampled at 1fps.
        """
    )
    
    parser.add_argument(
        'input_source',
        help='Input video file path or YouTube URL'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output image file path (default: same as input with .png extension)'
    )
    
    args = parser.parse_args()
    
    try:
        with VideoFrameCollage(args.input_source, args.output) as collage_maker:
            collage_maker.create_collage_from_video()
    except KeyboardInterrupt:
        print("Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
