# DysOne dataset processing

Scripts to process the DysOne recordings into utterance-level audio, video and Kaldi-format files.

## Requirements

- Python 3
- sox
- ffmpeg

## Step 1: Separate audio and video

Split each recording (`.mp4`, `.MOV`, `.mov`) into a video-only `.mp4` and an audio-only `.wav`:

```bash
./separate_video_audio.sh <recording_dir>
```

Output:
- `<recording_dir>/dysarthric_recordings_remove_audio/`: video-only `.mp4`
- `<recording_dir>/dysarthric_recordings_audio_only/`: audio-only `.wav`

## Step 2: Run the pipeline

Put the `.wav` files and their TextGrid files in one directory (`<audio_tg_dir>`), then run:

```bash
./run.sh --audio_tg_dir <audio_tg_dir> --video_dir <video_dir>
```

| Stage | Script | What it does |
|---|---|---|
| 1 | `tools/convert_utf8.sh` | Converts TextGrid files to UTF-8 |
| 2 | `tools/mute_delete_PII.py` | Mutes intervals labelled `delete` in the transcription and PII tiers |
| 3 | `tools/segment_audio_video.py` | Segments audio and video into utterances |
| 4 | `tools/prepare_kaldi_files.py`, `tools/text_cleaner.py` | Creates Kaldi-format files and normalizes the text |

Options:
- `--stage`, `--stop-stage`: run only some stages (default: 1 to 4)
- `--skip_mute_delete true`: skip Stage 2 if it was run before
- `--remove_sil false`: keep `[SIL]` in the text (default: `true`, i.e. remove)

## Output

- `<audio_tg_dir>/org_wav/`: original `.wav` files
- `<audio_tg_dir>/*.wav`: muted `.wav` files
- `<audio_tg_dir>/segment/`: utterance-level `.wav`, `.mp4` and `.txt` files
- `<audio_tg_dir>/kaldi4files/`: `wav.scp`, `mp4.scp`, `utt2spk`, `text`, `text_org`, `uttid_textpool`
