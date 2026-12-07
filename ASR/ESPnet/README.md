# Whisper zero-shot ASR on DysOne

Zero-shot evaluation of Whisper large-v3 on DysOne, using ESPnet.

## Versions

- ESPnet: commit 35c2e2b (19 Jan 2024)
- openai-whisper: 20231117 (`large` = large-v3)

## Data

1. Prepare the Kaldi-format files with `DysOne/DatasetProcessing/`.
2. Copy `run_whisper_0shot_test.sh` into an ESPnet recipe folder (`egs2/<recipe>/asr1/`) and run:

```bash
./run_whisper_0shot_test.sh
```

## Output

- WER: `<outdir>/score_wer/result.txt`
