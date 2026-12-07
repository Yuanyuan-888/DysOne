"""
Prepare Kaldi-format data files from the segmented audio, video and text.

Input:
    --audio_tg_dir : directory processed by segment_audio_video.py.
                     Reads <audio_tg_dir>/segment/, which contains
                     <utterance_id>.wav, <utterance_id>.mp4, <original_recording_name>.txt and
                     uttid_<original_recording_name>.txt.

Output (written to <audio_tg_dir>/kaldi4files/):
    wav.scp        : "<utterance_id> sox ... |", converts audio to 16 kHz,
                     16-bit, mono on the fly
    mp4.scp        : "<utterance_id> <path to mp4>"
    utt2spk        : "<utterance_id> <speaker_id>", speaker_id is the part of
                     utterance_id before the first "-"
    text           : "<utterance_id> <transcription>", from all <original_reording_name>.txt
    uttid_textpool : "<utterance_id> <uttid from the text pool>"

Note: spk2utt is not created here. Create it with kaldi ./utils/ tool
    utils/utt2spk_to_spk2utt.pl utt2spk > spk2utt

Usage:
    python prepare_kaldi_files.py --audio_tg_dir <dir>
"""

import os
import glob
import argparse

def parse_args():
    parser = argparse.ArgumentParser(description="Prepare Kaldi-format metadata files.")
    parser.add_argument("--audio_tg_dir", type=str, required=True, 
                        help="Path to the audio and TextGrid working directory")
    return parser.parse_args()

def get_uttid(file_path, extension_len):
    """Extract utterance ID from the segmented .wav files"""
    base_name = os.path.basename(file_path)
    return base_name[:-extension_len]

def main():
    args = parse_args()
    
    wav_folder = os.path.abspath(os.path.join(args.audio_tg_dir, "segment"))
    meta_folder = os.path.abspath(os.path.join(args.audio_tg_dir, "kaldi4files"))
    
    os.makedirs(meta_folder, exist_ok=True)
    print(f"Creating Kaldi files in: {meta_folder}")

    wav_scp_path = os.path.join(meta_folder, "wav.scp")
    mp4_scp_path = os.path.join(meta_folder, "mp4.scp")
    utt2spk_path = os.path.join(meta_folder, "utt2spk")
    text_path = os.path.join(meta_folder, "text")
    uttid_textpool_path = os.path.join(meta_folder, "uttid_textpool")

    wav_files = sorted(glob.glob(os.path.join(wav_folder, "*.wav")))
    print(f"Found {len(wav_files)} .wav files.")
    
    with open(wav_scp_path, "w", encoding="utf-8") as f_wav, \
         open(utt2spk_path, "w", encoding="utf-8") as f_u2s:
         
        for wav_path in wav_files:
            uttid = get_uttid(wav_path, 4) 
            
            spkid = uttid.split("-")[0] if "-" in uttid else uttid
            
            sox_cmd = f"sox -t wav {wav_path} -r 16k -b 16 -t wav - remix - |"
            
            f_wav.write(f"{uttid} {sox_cmd}\n")
            f_u2s.write(f"{uttid} {spkid}\n")

    mp4_files = sorted(glob.glob(os.path.join(wav_folder, "*.mp4")))
    print(f"Found {len(mp4_files)} .mp4 files.")
    
    with open(mp4_scp_path, "w", encoding="utf-8") as f_mp4:
        for mp4_path in mp4_files:
            uttid = get_uttid(mp4_path, 4) 
            f_mp4.write(f"{uttid} {mp4_path}\n")


    txt_files = glob.glob(os.path.join(wav_folder, "*.txt"))
    print(f"Found {len(txt_files)} total .txt files to concatenate.")
    
    with open(text_path, "w", encoding="utf-8") as f_text, \
         open(uttid_textpool_path, "w", encoding="utf-8") as f_pool:
         
        for txt_path in sorted(txt_files):
            file_name = os.path.basename(txt_path)
            
            with open(txt_path, "r", encoding="utf-8") as f_in:
                content = f_in.read().strip()
            
            if not content:
                continue
                
            if file_name.startswith("uttid_"):
                f_pool.write(f"{content}\n")
            else:
                f_text.write(f"{content}\n")
    print("All 5 Kaldi metadata files generated successfully!")

if __name__ == "__main__":
    main()
