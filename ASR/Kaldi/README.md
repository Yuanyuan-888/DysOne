# Kaldi TDNNF experiments on DysOne

TDNNF ASR, trained from scratch for each speaker and language, i.e., M01 Dutch, M01 English, M02 Dutch

## Versions

- Kaldi: 5.5 (July 2024)

## Folders

- `M01Dutch/`: M01's Dutch speech
- `M02Dutch/`: M02's Dutch speech
- `M01English/`: M01's English speech
- `read_spon_bootstrap.py`: bootstrap test of the WER difference between read and spontaneous speech

Each folder contains:

- `run_DysOne.sh`: data preparation, lexicon, language model and HMM-GMM (tri3b) training, following the Kaldi mini-LibriSpeech recipe
- `run_tdnnf.sh`: TDNNF training and decoding, following Hermann and Doss (2020)
- `local/`: dictionary and language model scripts
- `conf/`: feature configuration
- `cmd.sh`, `path.sh`, `srun.sh`: Kaldi and Slurm settings

## Setup

Copy a speaker folder into `kaldi/egs/<recipe>/`, link `steps` and `utils` from `kaldi/egs/wsj/s5/`, and prepare the Kaldi data files with `DatasetProcessing/` in this repository.

## Run

```bash
./run_DysOne.sh
```

The `stage` values in the scripts are the stages we last ran. To train from scratch, set `stage=0` in `run_DysOne.sh` and `--stage 10` for `run_tdnnf.sh`.

## Lexicon and language model

Lexicons are not included. The Dutch lexicon was generated with the eSpeak-based multilingual G2P toolkit; the English lexicon was generated with the CMU lexicon tool (without stress markers).

Trigram language models were trained with SRILM on the training transcriptions only.

## Bootstrap test

```bash
python read_spon_bootstrap.py
```

The script reads `read_result_clean.txt` and `spon_result_clean.txt` (format: `<utterance_id> C S D I`) from the current directory.
