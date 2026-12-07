#!/bin/bash
#
# DysOne preprocessing pipeline.
#
# For each recording, the latest TextGrid is used:
#   V3-<original_recording_name>.TextGrid, else V2-, else the original.
#
# Input:
#   --audio_tg_dir : directory with the long *.wav files and their TextGrid files
#   --video_dir    : directory with the long *.mp4 files (needed for Stage 3)
#
# Final output:
#   <audio_tg_dir>/org_wav/      : original (unmuted) long wav files
#   <audio_tg_dir>/*.wav         : muted long wav files
#   <audio_tg_dir>/segment/      : <utterance_id>.wav, <utterance_id>.mp4,
#                                  <original_recording_name>.txt,
#                                  uttid_<original_recording_name>.txt
#   <audio_tg_dir>/kaldi4files/  : wav.scp, mp4.scp, utt2spk, uttid_textpool,
#                                  text_org (raw text),
#                                  text (normalized text),
#                                  text_SIL (normalized text with [SIL],
#                                            only if --remove_sil true)
#
# Note: Stage 2 skips files whose original is already in org_wav/.
#       If Stage 2 was run before, use --skip_mute_delete true.
#
# Usage:
#   ./run.sh --audio_tg_dir <dir> --video_dir <dir>
#   ./run.sh --audio_tg_dir <dir> --video_dir <dir> --stage 3 --stop-stage 4
#   ./run.sh --audio_tg_dir <dir> --video_dir <dir> --remove_sil false
#

# Exit immediately if a command exits with a non-zero status
set -e
set -o pipefail

stage=1
stop_stage=4
audio_tg_dir=""
video_dir=""
skip_mute_delete=false
remove_sil=true

# Help message
help_message() {
    echo "Usage: $0 [--stage <stage>] [--stop-stage <stop_stage>] --audio_tg_dir <path> --video_dir <path>"
    echo "  Options:"
    echo "    --stage            : Stage to start from (default: 1)"
    echo "    --stop-stage       : Stage to stop at (default: 4)"
    echo "    --audio_tg_dir     : Path to the audio/TextGrid directory (required)"
    echo "    --video_dir        : Path to the video (*.mp4) directory (required for Stage 3)"
    echo "    --skip_mute_delete : true = skip Stage 2 (use if Stage 2 ran before); false = run it (default: false)"
    echo "    --remove_sil       : true = delete [SIL] from kaldi4files/text; false = keep [SIL] (default: true)"
    exit 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --stage) stage="$2"; shift 2 ;;
        --stop-stage) stop_stage="$2"; shift 2 ;;
        --audio_tg_dir) audio_tg_dir="$2"; shift 2 ;;
        --video_dir) video_dir="$2"; shift 2 ;;
        --skip_mute_delete) skip_mute_delete="$2"; shift 2 ;;
        --remove_sil) remove_sil="$2"; shift 2 ;;
        -h|--help) help_message ;;
        *) echo "Unknown option: $1"; help_message ;;
    esac
done

# Validation: audio_tg_dir is always required
if [ -z "${audio_tg_dir}" ]; then
    echo "Error: --audio_tg_dir is required."
    help_message
fi

# Accept true/True/TRUE and false/False/FALSE; anything else is an error
skip_mute_delete="${skip_mute_delete,,}"
remove_sil="${remove_sil,,}"

if [[ "${skip_mute_delete}" != "true" && "${skip_mute_delete}" != "false" ]]; then
    echo "Error: --skip_mute_delete must be true or false."
    exit 1
fi

if [[ "${remove_sil}" != "true" && "${remove_sil}" != "false" ]]; then
    echo "Error: --remove_sil must be true or false."
    exit 1
fi

echo "Start Stage: ${stage} -> Stop Stage: ${stop_stage}"
echo "Working directory: ${audio_tg_dir}"
echo "------------------------------------------------"

# Stage 1: normalize the encoding of TextGrid files to UTF-8
if [ ${stage} -le 1 ] && [ ${stop_stage} -ge 1 ]; then
    echo "Stage 1: Converting TextGrid files to UTF-8..."

    ./tools/convert_utf8.sh "${audio_tg_dir}"

    echo "Stage 1 completed successfully."
    echo "------------------------------------------------"
fi

# Stage 2: mute the audio where marked as "delete" in the PII tier or the transcription tier
if [ ${stage} -le 2 ] && [ ${stop_stage} -ge 2 ]; then
    if [ "${skip_mute_delete}" = true ]; then
        echo "Stage 2 skipped by --skip_mute_delete."
        echo "------------------------------------------------"
    else
        echo "Stage 2: Muting DELETE-marked regions in long wav files..."

        python3 ./tools/mute_delete_PII.py --audio_tg_dir "${audio_tg_dir}"

        echo "Stage 2 completed successfully."
        echo "------------------------------------------------"
    fi
fi

# Stage 3: segment audio and video according to the timestamps, and write
# the transcriptions and uttids of each recording to text files
if [ ${stage} -le 3 ] && [ ${stop_stage} -ge 3 ]; then
    echo "Stage 3: Segmenting audio and video..."

    if [ -z "${video_dir}" ]; then
        echo "Error: Stage 3 requires --video_dir to be provided."
        exit 1
    fi

    python3 ./tools/segment_audio_video.py --audio_tg_dir "${audio_tg_dir}" --video_dir "${video_dir}"

    echo "Stage 3 completed successfully."
    echo "------------------------------------------------"
fi

# Stage 4: make Kaldi/ESPnet metadata files and normalize the text file
if [ ${stage} -le 4 ] && [ ${stop_stage} -ge 4 ]; then
    echo "Stage 4: Preparing Kaldi-format metadata..."

    python3 ./tools/prepare_kaldi_files.py --audio_tg_dir "${audio_tg_dir}"

    # Normalize the text file.
    #   kaldi4files/text_org = raw transcriptions (renamed)
    #   kaldi4files/text     = normalized transcriptions, [SIL] kept
    kaldi_dir="${audio_tg_dir}/kaldi4files"
    mv "${kaldi_dir}/text" "${kaldi_dir}/text_org"
    python3 ./tools/text_cleaner.py --input_file "${kaldi_dir}/text_org" --output_file "${kaldi_dir}/text"

    # If --remove_sil true, delete [SIL] from the normalized text.
    #   kaldi4files/text_SIL = normalized transcriptions, [SIL] kept (renamed)
    #   kaldi4files/text     = normalized transcriptions, [SIL] deleted
    if [ "${remove_sil}" = true ]; then
        mv "${kaldi_dir}/text" "${kaldi_dir}/text_SIL"
        sed -E 's/\[SIL\]//g; s/ +/ /g; s/ +$//' "${kaldi_dir}/text_SIL" > "${kaldi_dir}/text"
    fi

    echo "Stage 4 completed successfully."
    echo "------------------------------------------------"
fi

echo "Pipeline finished successfully!"
