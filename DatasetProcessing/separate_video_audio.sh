#!/bin/bash
#
# Split each recording into a video-only file and an audio-only file.
#
# Input:  <dir> with *.mp4, *.MOV, *.mov files (default: current directory)
# Output: <dir>/dysarthric_recordings_remove_audio/<original_recording_name>.mp4
#             video only, stream copied without re-encoding
#         <dir>/dysarthric_recordings_audio_only/<original_recording_name>.wav
#             audio only, PCM, original sample rate and channels
#
# Usage:  ./separate_video_audio.sh <dir>
#

in_dir="${1:-.}"
if [ ! -d "$in_dir" ]; then
    echo "Error: directory $in_dir not found."
    exit 1
fi
cd "$in_dir"

mkdir -p ./dysarthric_recordings_remove_audio
mkdir -p ./dysarthric_recordings_audio_only

# Process .mp4 files
for file in *.mp4; do
    [ -e "$file" ] || continue

    # Video only
    ffmpeg -i "$file" -an -c copy -y "./dysarthric_recordings_remove_audio/$file"

    # Audio only (save as .wav, auto decode)
    ffmpeg -i "$file" -vn -y "./dysarthric_recordings_audio_only/${file%.mp4}.wav"
done

# Process .MOV files
for file in *.MOV; do
    [ -e "$file" ] || continue

    # Video only
    ffmpeg -i "$file" -an -c copy -y "./dysarthric_recordings_remove_audio/${file%.MOV}.mp4"

    # Audio only (save as .wav, auto decode)
    ffmpeg -i "$file" -vn -y "./dysarthric_recordings_audio_only/${file%.MOV}.wav"
done

# Process .mov files
for file in *.mov; do
    [ -e "$file" ] || continue

    # Video only
    ffmpeg -i "$file" -an -c copy -y \
        "./dysarthric_recordings_remove_audio/${file%.mov}.mp4"

    # Audio only
    ffmpeg -i "$file" -vn -y \
        "./dysarthric_recordings_audio_only/${file%.mov}.wav"
done

echo "Done!"
