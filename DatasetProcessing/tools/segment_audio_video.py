"""
Segment audio and video into utterance-level chunks based on TextGrid files.

Input:
    --audio_tg_dir : directory with *.wav files (muted by mute_delete_PII.py)
                     and their TextGrid files. For each wav, the latest
                     TextGrid is used: V3-<name>.TextGrid, else
                     V2-<name>.TextGrid, else <name>.TextGrid.
    --video_dir    : directory with the corresponding <name>.mp4 files.

Output (written to <audio_tg_dir>/segment/):
    <name>-001.wav, <name>-002.wav, ... : audio chunks
    <name>-001.mp4, <name>-002.mp4, ... : video chunks (no audio)
    <name>.txt       : one line per utterance, "<utterance_id> <transcription>"
    uttid_<name>.txt : one line per utterance, "<utterance_id> <utterance_id from the text pool>"
                       (only if the TextGrid has an uttid tier)

Each non-empty interval in the transcription tier becomes one chunk.
Intervals labelled "delete" are skipped.

Usage:
    python segment_audio_video.py --audio_tg_dir <dir> --video_dir <dir>
"""


import os
import glob
import math
import argparse

def should_skip_segment(text):
    """Check if segment should be skipped (i.e., marked as delete at the transcriptions tier)"""
    cleaned_text = text.lower().strip()
    return cleaned_text == "" or cleaned_text == "delete"

def parse_textgrid(textgrid_file):
    """
    Extract information from TextGrid files, with or without the uttid tier.
    Note: the pii tier is not used to segment the recording file into speech chunks.  
    Return two lists. 
    """
    tier_transcriptions = []
    tier_uttid = []
    found_tiers = set()
    
    with open(textgrid_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        current_tier_name = None
        i = 0 
        while i < len(lines):
            if 'name = "' in lines[i]:
                current_tier_name = lines[i].split('"')[1].lower()
                found_tiers.add(current_tier_name)
            
            if "intervals [" in lines[i]:
                index = int(lines[i].split("[")[1].split("]")[0])
                xmin = float(lines[i+1].split("=")[1].strip())
                xmax = float(lines[i+2].split("=")[1].strip())
                text = lines[i+3].split("=")[1].strip().strip('"')
                
                if text.strip() != "": 
                    if current_tier_name in ["transcription", "transcriptions", "annotations"]: # M01 English, some TextGrid files use "annotations" to save transcriptions.
                        tier_transcriptions.append((index, xmin, xmax, text))
                    elif current_tier_name == "uttid":
                        tier_uttid.append((index, xmin, xmax, text))
            i += 1

    if not any(tier in found_tiers for tier in ["transcriptions", "annotations", "transcription"]):
        raise ValueError(
        f"    Error! There is no transcriptions or annotations tier in {textgrid_file}."
    )

    return tier_transcriptions, tier_uttid


def process_dataset(audio_tg_dir, video_dir):
    """
    audio_tg_dir: Input the directory containing all *.wav and *.TextGrid files
    video_dir: the video dir 
    """
    output_path = os.path.join(audio_tg_dir, "segment")
    os.makedirs(output_path, exist_ok=True)

    wav_files = glob.glob(os.path.join(audio_tg_dir, "*.wav"))
    if not wav_files:
        print(f"There is not *.wav files found in {audio_tg_dir}.")       
        return

    for audio_file in wav_files:
        base_name = os.path.splitext(os.path.basename(audio_file))[0]
        
        # Use V3 if it exists, else V2, else the original TextGrid
        textgrid_file = None
        for name in [f"V3-{base_name}.TextGrid", f"V2-{base_name}.TextGrid", f"{base_name}.TextGrid"]:
            path = os.path.join(audio_tg_dir, name)
            if os.path.exists(path):
                textgrid_file = path
                break
        if textgrid_file is None:
            print(f"Did not find corresponding TextGrid file for {base_name}.")
            continue

        video_file = os.path.join(video_dir, f"{base_name}.mp4")
        if not os.path.exists(video_file):
            print(f"Did not find the corresponding .mp4 file for {base_name}.") 
            continue

        tier_transcriptions, tier_uttid = parse_textgrid(textgrid_file)

        uttid_dict = {
            (round(u[1], 3), round(u[2], 3)): u[3] 
            for u in tier_uttid
        }

        trans_txt_path = os.path.join(output_path, f"{base_name}.txt")
        uttid_txt_path = os.path.join(output_path, f"uttid_{base_name}.txt")

        for p in (trans_txt_path, uttid_txt_path):
            if os.path.exists(p):
                os.remove(p)

        j = 1 
        
        for i, interval in enumerate(tier_transcriptions, start=1):
            index, xmin, xmax, trans_text = interval
            
            if should_skip_segment(trans_text):
                continue

            # Using j as the segmented speech chunk number, since skipping "Delete" marks. 
            chunk_id = f"{base_name}-{j:03}"
            duration = xmax - xmin

            output_audio_file = os.path.join(output_path, f"{chunk_id}.wav")
            output_video_file = os.path.join(output_path, f"{chunk_id}.mp4")

            command_audio = f"sox {audio_file} {output_audio_file} trim {xmin} {duration}"
            command_video = f'ffmpeg -nostdin -y -ss {xmin:.3f} -i "{video_file}" -t {duration:.3f} -c:v libx264 -bf 0 -an -avoid_negative_ts make_zero "{output_video_file}"'
            
            os.system(command_audio)
            os.system(command_video)

            with open(trans_txt_path, "a", encoding="utf-8") as trans_file:
                trans_file.write(f"{chunk_id} {trans_text}\n")

            time_key = (round(xmin, 3), round(xmax, 3))
            if time_key in uttid_dict:
                uttid_text = uttid_dict[time_key]
                with open(uttid_txt_path, "a", encoding="utf-8") as uttid_file:
                    uttid_file.write(f"{chunk_id} {uttid_text}\n")
            j += 1 


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Segment audio and video based on TextGrid files.")
    parser.add_argument(
        "--audio_tg_dir", 
        type=str, 
        required=True, 
        help="The directory including both *.TextGrid and *.wav files."
    )
    
    parser.add_argument(
        "--video_dir", 
        type=str, 
        required=True, 
        help="The directory including video only *.mp4 files."
    )
    
    args = parser.parse_args()
    process_dataset(args.audio_tg_dir, args.video_dir)
