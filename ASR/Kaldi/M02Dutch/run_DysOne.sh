#!/usr/bin/env bash


. ./cmd.sh
. ./path.sh

. utils/parse_options.sh
test_sets="M02Dutch_test"
train_set=M02Dutch_train
set -euo pipefail


stage=0
mfccdir=mfcc
cmvn=cmvn

if [ $stage -le 0 ]; then
  # when the "--stage 3" option is used below we skip the G2P steps, and use the
  # lexicon we have already downloaded from openslr.org/11/
#for Dutch, this step we copy from siyuan CGN dict_nosp
  local/prepare_dict_dut.sh --stage 3 --nj 3 --cmd "$train_cmd" \
   data/local/lm data/local/lm data/local/dict_nosp

  utils/prepare_lang.sh data/local/dict_nosp \
   "<unk>" data/local/lang_tmp_nosp data/lang_nosp
fi


#prepare LM with own data
if [ $stage -le 2 ]; then
    local/train_lms_srilm.sh --train-text data/M02Dutch_train/text --dev-text data/M02Dutch_val/text \
      --oov-symbol "<unk>" data/ data/srilm
fi


#format the 3-gram lm trained with my own data
if [ $stage -le 3 ]; then
    utils/format_lm.sh data/lang_nosp data/srilm/lm.gz data/local/dict_nosp/lexicon.txt data/lang_nosp_test
fi

#do 2-fold speed perturbation on the training data, with factor {0.9, 1.1}
if [ $stage -le 4 ]; then
  # Although the nnet will be trained by high resolution data, we still have to
  # perturb the normal data to get the alignment _sp stands for speed-perturbed
  echo "$0: preparing directory for low-resolution speed-perturbed data (for alignment)"
  utils/data/perturb_data_dir_speed_3way.sh data/${train_set} data/${train_set}_sp
fi

#make MFCC features for train/val/test sets
if [ $stage -le 5 ]; then
  for part in $test_sets ${train_set} ${train_set}_sp M02Dutch_val; do
    steps/make_mfcc.sh --cmd "$train_cmd" --nj 3 --mfcc-config conf/mfcc.conf data/$part exp/make_mfcc/$part $mfccdir
    steps/compute_cmvn_stats.sh data/$part exp/make_mfcc/$part $mfccdir
  done
fi


# train a monophone system
if [ $stage -le 6 ]; then
  # TODO(galv): Is this too many jobs for a smaller dataset?
  steps/train_mono.sh --boost-silence 1.25 --nj 3 --cmd "$train_cmd" \
    data/${train_set}_sp data/lang_nosp exp/mono

  steps/align_si.sh --boost-silence 1.25 --nj 3 --cmd "$train_cmd" \
    data/${train_set}_sp data/lang_nosp exp/mono exp/mono_ali_${train_set}_sp
fi


# train a first delta + delta-delta triphone system on all utterances
if [ $stage -le 7 ]; then
  steps/train_deltas.sh --boost-silence 1.25 --cmd "$train_cmd" \
    2000 10000 data/${train_set}_sp data/lang_nosp exp/mono_ali_${train_set}_sp exp/tri1

  steps/align_si.sh --nj 3 --cmd "$train_cmd" \
    data/${train_set}_sp data/lang_nosp exp/tri1 exp/tri1_ali_${train_set}_sp
fi

# train an LDA+MLLT system.
if [ $stage -le 8 ]; then
  steps/train_lda_mllt.sh --cmd "$train_cmd" \
    --splice-opts "--left-context=3 --right-context=3" 2500 15000 \
    data/${train_set}_sp data/lang_nosp exp/tri1_ali_${train_set}_sp exp/tri2b

  # Align utts using the tri2b model
  steps/align_si.sh  --nj 3 --cmd "$train_cmd" --use-graphs true \
    data/${train_set}_sp data/lang_nosp exp/tri2b exp/tri2b_ali_${train_set}_sp
fi


# Train tri3b, which is LDA+MLLT+SAT
if [ $stage -le 9 ]; then
  steps/train_sat.sh --cmd "$train_cmd" 2500 15000 \
    data/${train_set}_sp data/lang_nosp exp/tri2b_ali_${train_set}_sp exp/tri3b
fi


# Now we compute the pronunciation and silence probabilities from training data,
# and re-create the lang directory.
if [ $stage -le 10 ]; then
  steps/get_prons.sh --cmd "$train_cmd" \
    data/${train_set}_sp data/lang_nosp exp/tri3b
  utils/dict_dir_add_pronprobs.sh --max-normalize true \
    data/local/dict_nosp \
    exp/tri3b/pron_counts_nowb.txt exp/tri3b/sil_counts_nowb.txt \
    exp/tri3b/pron_bigram_counts_nowb.txt data/local/dict

# prepare the librispeech LM
  utils/prepare_lang.sh data/local/dict \
    "<unk>" data/local/lang_tmp data/lang


fi

#prepare the LM trained by my data
if [ $stage -le 11 ]; then
  utils/format_lm.sh data/lang data/srilm/lm.gz data/local/dict/lexicon.txt data/lang_test
fi


if [ $stage -le 12 ]; then
  steps/align_fmllr.sh --nj 3 --cmd "$train_cmd" \
    data/${train_set}_sp data/lang exp/tri3b exp/tri3b_ali_${train_set}_sp
fi


if [ $stage -le 13 ]; then
  # Test the tri3b system with the silprobs and pron-probs.

  # decode using the tri3b model
  utils/mkgraph.sh data/lang_test \
                   exp/tri3b exp/tri3b/graph

  steps/decode_fmllr.sh --nj 1 --cmd "$decode_cmd" \
                        exp/tri3b/graph data/M02Dutch_val \
                        exp/tri3b/decode_M02Dutch_val

#  for test in $test_sets; do
  for test in $test_sets $train_set; do
    steps/decode_fmllr.sh --nj 1 --cmd "$decode_cmd" \
                          exp/tri3b/graph data/$test \
                          exp/tri3b/decode_$test
  done
fi


if [ $stage -le 14 ]; then

#  for part in ${train_set}_sp M02Dutch_val $test_sets; do
  for part in ${train_set} ${train_set}_sp M02Dutch_val $test_sets; do

    hires_part=${part}_hires

    utils/copy_data_dir.sh \
      data/${part} data/${hires_part}

    rm -f data/${hires_part}/feats.scp
    rm -f data/${hires_part}/cmvn.scp
    rm -f data/${hires_part}/utt2num_frames

    steps/make_mfcc.sh \
      --cmd "$train_cmd" \
      --nj 2 \
      --mfcc-config conf/mfcc_hires.conf \
      data/${hires_part} \
      exp/make_mfcc_hires/${hires_part} \
      mfcc_hires

    steps/compute_cmvn_stats.sh \
      data/${hires_part} \
      exp/make_mfcc_hires/${hires_part} \
      mfcc_hires

    utils/fix_data_dir.sh data/${hires_part}

  done
fi





if [ $stage -le 15 ]; then
  run_tdnnf.sh --stage 24
fi




