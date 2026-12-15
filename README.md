# DysOne

Code for the paper "DysOne: a Dutch dysarthric audiovisual dataset for personalised model development", which is under review. 

## License

The code in this repository is licensed under the MIT License. See [LICENSE](LICENSE).
Files adapted from Kaldi (e.g., `local/score.sh`, `local/prepare_dict_dut.sh`) remain under the Apache License 2.0; their original copyright headers are retained.
The DysOne dataset is not part of this repository. It is available from 4TU.ResearchData under restricted access, subject to an End User Licence Agreement.

## Structure

- `DatasetProcessing/`: from the original recordings to utterance-level audio, video and Kaldi-format files
- `ASR/Kaldi/`: hybrid TDNNF experiments using only audio data, for M01's Dutch speech, M02's Dutch speech, and M01's English speech, separately
- `ASR/ESPnet/`: Whisper zero-shot experiments

Each folder has its own README file.

## Data

The DysOne dataset is not included in this repository. It is available from 4TU.ResearchData under restricted access.
The DOI will be added once the dataset has been reviewed and approved by the 4TU.ResearchData. 
The train/validation/test splits used in the paper are provided with the DysOne dataset on 4TU.ResearchData, as lists of utterance IDs.

## Citation

If you use this code, please cite this repository: https://github.com/Yuanyuan-888/DysOne 

## Contact

Yuanyuan Zhang, Email address: Y.Zhang-44@tudelft.nl
