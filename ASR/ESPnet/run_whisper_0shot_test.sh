#!/usr/bin/env bash
# Set bash to 'debug' mode, it will exit on :
# -e 'error', -u 'undefined variable', -o ... 'error in pipeline', -x 'print commands',
set -e
set -u
set -o pipefail

whisper_tag=large    
cleaner=whisper_basic
hyp_cleaner=whisper_basic 
nj=2
nlsyms_txt="data/non_syms.txt"
test_sets="M01Dutch M02Dutch"
#test_sets="M01English" # set language to en
whisper_dir="./whisper_model"
# decode_options is used in Whisper model's transcribe method
#decode_options="{language: en, task: transcribe, temperature: 0, beam_size: 10, fp16: False}"
decode_options="{language: nl, task: transcribe, temperature: 0, beam_size: 10, fp16: False}"

for x in ${test_sets}; do
    wavscp=dump/raw/${x}/wav.scp    # path to wav.scp
    outdir=whisper-large_outputs_V3_DysOne_temp0_beam10/${x}
    gt_text=dump/raw/${x}/text      # path to groundtruth text file (for scoring only)

    scripts/utils/evaluate_asr.sh \
        --whisper_tag ${whisper_tag} \
        --nj ${nj} \
        --gpu_inference true \
        --stage 1 \
        --stop_stage 3 \
        --cleaner ${cleaner} \
        --hyp_cleaner ${hyp_cleaner} \
        --decode_options "${decode_options}" \
        --nlsyms_txt ${nlsyms_txt} \
        --gt_text ${gt_text} \
        --whisper_dir ${whisper_dir} \
        ${wavscp} \
        ${outdir}
done


