"""
Mutie DELETE intervals in .wav files based on TextGrid files.

Input:
    --audio_tg_dir : directory with *.wav files and their TextGrid files.
                     For each wav, the latest TextGrid is used:
                     V3-<name>.TextGrid, else V2-<name>.TextGrid,
                     else <name>.TextGrid.

Output:
    <audio_tg_dir>/org_wav/<name>.wav : the original (unmuted) wav files (long audio files in .wav format)
    <audio_tg_dir>/<name>.wav         : the muted wav files, replacing the originals (same name, format and length)

Every interval labelled "delete" (not case-sensitive) in the transcription
tier and the PII tier (tier names: transcription, transcriptions, annotations, pii) is replaced with silence.

Note: if <audio_tg_dir>/org_wav/<name>.wav already exists, that file is skipped, so run this script only once on the original wav files.

Usage:
    python mute_delete_PII.py --audio_tg_dir <dir>
"""




import os
import glob
import wave
import shutil
import argparse


TRANSCRIPTION_TIER_NAMES = {"transcription", "transcriptions", "annotations", "pii"}


def is_delete_text(text):

    return text.strip().lower() == "delete"


def find_textgrid(wav_dir, base_name):

    tg_file_standard = os.path.join(wav_dir, f"{base_name}.TextGrid")
    tg_file_v2 = os.path.join(wav_dir, f"V2-{base_name}.TextGrid")
    tg_file_v3 = os.path.join(wav_dir, f"V3-{base_name}.TextGrid")

    if os.path.exists(tg_file_standard):
        return tg_file_standard

    if os.path.exists(tg_file_v2):
        return tg_file_v2

    if os.path.exists(tg_file_v3):
        return tg_file_v3

    return None


def parse_delete_intervals_from_textgrid(textgrid_file):
    """
    Parse a Praat TextGrid file and return DELETE intervals from the transcription/transcriptions tier AND PII tier.

    Return:
        delete_intervals: list of (xmin, xmax)
    """
    delete_intervals = []
    found_tiers = set()
    current_tier_name = None

    with open(textgrid_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if line.startswith("name = "):
            current_tier_name = line.split('"')[1].strip().lower()
            found_tiers.add(current_tier_name)

        if line.startswith("intervals ["):
            try:
                xmin = float(lines[i + 1].split("=", 1)[1].strip())
                xmax = float(lines[i + 2].split("=", 1)[1].strip())
                text = lines[i + 3].split("=", 1)[1].strip().strip('"')
            except Exception as e:
                raise ValueError(
                    f"Failed to parse interval near line {i + 1} in {textgrid_file}: {e}"
                )

            if current_tier_name in TRANSCRIPTION_TIER_NAMES:
                if is_delete_text(text):
                    delete_intervals.append((xmin, xmax))

        i += 1

    if not any(tier in found_tiers for tier in TRANSCRIPTION_TIER_NAMES):
        raise ValueError(
            f"No transcription/transcriptions tier or pii tier found in {textgrid_file}"
        )

    return delete_intervals




def convert_time_intervals_to_frame_intervals(delete_intervals, sample_rate, n_frames):
    """
    Convert TextGrid timestamps in seconds to wav frame indices.

    Example:
        sample_rate = 16000
        DELETE interval = 10.5s to 12.2s

        start_frame = round(10.5 * 16000)
        end_frame   = round(12.2 * 16000)
    """
    frame_intervals = []

    for xmin, xmax in delete_intervals:
        start_frame = int(round(xmin * sample_rate))
        end_frame = int(round(xmax * sample_rate))

        start_frame = max(0, min(start_frame, n_frames))
        end_frame = max(0, min(end_frame, n_frames))

        if end_frame > start_frame:
            frame_intervals.append((start_frame, end_frame))

    return sorted(frame_intervals)


def make_silence_bytes(num_bytes, sample_width):
    """
    Return silence bytes.

    For common 16-bit PCM wav:
        silence = 0

    For 8-bit PCM wav:
        silence is usually unsigned 128, not 0.
    """
    if sample_width == 1:
        return bytes([128]) * num_bytes

    return bytes(num_bytes)


def find_wav_data_chunk(wav_path):
    """
    Find the byte offset and size of the 'data' chunk in a RIFF/WAVE file.

    Return:
        data_start: byte position where actual audio sample data starts
        data_size: number of bytes in the audio data chunk
    """
    with open(wav_path, "rb") as f:
        riff = f.read(12)

        if len(riff) < 12:
            raise ValueError("Invalid WAV file: too small")

        if riff[0:4] != b"RIFF" or riff[8:12] != b"WAVE":
            raise ValueError("Invalid WAV file: not RIFF/WAVE format")

        while True:
            chunk_header = f.read(8)

            if len(chunk_header) < 8:
                raise ValueError("Could not find data chunk in WAV file")

            chunk_id = chunk_header[0:4]
            chunk_size = int.from_bytes(chunk_header[4:8], byteorder="little", signed=False)

            chunk_data_start = f.tell()

            if chunk_id == b"data":
                return chunk_data_start, chunk_size

            # Chunks are word-aligned. If chunk_size is odd, there is 1 padding byte.
            skip_size = chunk_size + (chunk_size % 2)
            f.seek(skip_size, os.SEEK_CUR)


def mute_wav_delete_intervals(input_wav, output_wav, delete_intervals):
    """
    Copy the original wav file first, then modify only the DELETE regions
    in the copied wav file.

    """
    # Copy original wav to output path first
    shutil.copy2(input_wav, output_wav)

    # Read wav parameters from the copied wav
    with wave.open(output_wav, "rb") as wav_in:
        n_channels = wav_in.getnchannels()
        sample_width = wav_in.getsampwidth()
        sample_rate = wav_in.getframerate()
        n_frames = wav_in.getnframes()
        comptype = wav_in.getcomptype()

    if comptype != "NONE":
        raise ValueError(
            f"Only uncompressed PCM WAV is supported. Found compression type: {comptype}"
        )

    bytes_per_frame = n_channels * sample_width

    # Find where the real audio sample data starts in the wav file
    data_start_byte, data_size = find_wav_data_chunk(output_wav)

    # Convert TextGrid timestamps to frame intervals
    frame_intervals = convert_time_intervals_to_frame_intervals(
        delete_intervals,
        sample_rate,
        n_frames
    )

    # 5. Open copied wav in binary update mode and overwrite DELETE regions only
    with open(output_wav, "r+b") as f:
        for start_frame, end_frame in frame_intervals:
            start_byte = data_start_byte + start_frame * bytes_per_frame
            end_byte = data_start_byte + end_frame * bytes_per_frame

            # Avoid writing beyond the audio data chunk
            start_byte = max(data_start_byte, start_byte)
            end_byte = min(data_start_byte + data_size, end_byte)

            if end_byte <= start_byte:
                continue

            num_bytes = end_byte - start_byte

            f.seek(start_byte)
            f.write(make_silence_bytes(num_bytes, sample_width))

    return {
        "sample_rate": sample_rate,
        "n_channels": n_channels,
        "sample_width": sample_width,
        "n_frames": n_frames,
        "duration": n_frames / sample_rate if sample_rate > 0 else None,
        "num_delete_intervals": len(delete_intervals),
        "num_frame_intervals": len(frame_intervals),
    }


def collect_wav_files(audio_tg_dir):
    """
    Collect only real wav files directly inside audio_tg_dir.
    It does not search subdirectories and ignores temporary muted wav files.
    """
    pattern = os.path.join(audio_tg_dir, "*.wav")
    wav_files = sorted(glob.glob(pattern))

    wav_files = [
        wav_file for wav_file in wav_files
        if not wav_file.endswith(".tmp_delete_muted.wav")
    ]

    return wav_files


def process_wav_file(wav_file, backup_dir):
    wav_dir = os.path.dirname(wav_file)
    base_name = os.path.splitext(os.path.basename(wav_file))[0]

    textgrid_file = find_textgrid(wav_dir, base_name)

    if textgrid_file is None:
        print(f"[SKIP] No TextGrid found for {wav_file}")
        return False

    try:
        delete_intervals = parse_delete_intervals_from_textgrid(textgrid_file)
    except Exception as e:
        print(f"[SKIP] Failed to parse TextGrid for {wav_file}: {e}")
        return False

    backup_wav = os.path.join(backup_dir, os.path.basename(wav_file))
    temp_wav = wav_file + ".tmp_delete_muted.wav"

    print(f"[PROCESS] {wav_file}")
    print(f"          TextGrid: {textgrid_file}")
    print(f"          DELETE intervals: {len(delete_intervals)}")
    print(f"          Move original wav to: {backup_wav}")

    if os.path.exists(backup_wav):
        print(f"[SKIP] Original wav already exists in org_wav: {backup_wav}")
        print("       This avoids overwriting the original backup.")
        return False

    try:
        info = mute_wav_delete_intervals(
            input_wav=wav_file,
            output_wav=temp_wav,
            delete_intervals=delete_intervals
        )

        shutil.move(wav_file, backup_wav)
        shutil.move(temp_wav, wav_file)

        print(
            f"[OK] Replaced wav with DELETE-muted version | "
            f"sr={info['sample_rate']} Hz, "
            f"channels={info['n_channels']}, "
            f"sample_width={info['sample_width']} bytes, "
            f"duration={info['duration']:.3f}s"
        )

        return True

    except Exception as e:
        print(f"[FAIL] {wav_file}: {e}")

        if os.path.exists(temp_wav):
            os.remove(temp_wav)

        return False


def process_directory(audio_tg_dir):
    audio_tg_dir = os.path.abspath(audio_tg_dir)

    backup_dir = os.path.join(audio_tg_dir, "org_wav")
    os.makedirs(backup_dir, exist_ok=True)

    wav_files = collect_wav_files(audio_tg_dir)

    if not wav_files:
        print(f"No wav files found in {audio_tg_dir}")
        return

    print(f"Found wav files: {len(wav_files)}")
    print(f"Audio/TextGrid directory: {audio_tg_dir}")
    print(f"Original wav backup directory: {backup_dir}")

    ok_count = 0
    fail_count = 0

    for wav_file in wav_files:
        ok = process_wav_file(
            wav_file=wav_file,
            backup_dir=backup_dir
        )

        if ok:
            ok_count += 1
        else:
            fail_count += 1

    print("Finished.")
    print(f"Successful files: {ok_count}")
    print(f"Skipped/failed files: {fail_count}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Move original wav files into org_wav under audio_tg_dir, "
            "then replace them with .wav files where DELETE intervals "
            "(from the transcription and PII tiers) are muted"
        )
    )

    parser.add_argument(
        "--audio_tg_dir",
        type=str,
        required=True,
        help="Directory containing wav and TextGrid files."
    )

    args = parser.parse_args()

    process_directory(args.audio_tg_dir)
