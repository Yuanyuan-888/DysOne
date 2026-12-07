"""
Utterance-level bootstrap test: is the WER of spontaneous speech
different from the WER of read speech?

Input (in the current directory):
    read_result_clean.txt : one line per read utterance
    spon_result_clean.txt : one line per spontaneous utterance
    Format: "<utterance_id> C S D I"
            (number of correct words, substitutions, deletions, insertions)


Output (printed):
    number of utterances, WER of read and spontaneous speech,
    WER difference, 95% CI, p-value, and whether p < 0.05

Usage:
    python read_spon_bootstrap.py
"""

import numpy as np
import os

ALPHA = 0.05
NUM_BOOTSTRAPS = 10000
RANDOM_SEED = 42

READ_FILE = "read_result_clean.txt"
SPON_FILE = "spon_result_clean.txt"


def load_utterance_data(filepath):
    """
    Input format:
        utterance_id C S D I

    Example:
        m01-d01-00189-004 3 1 0 1

    Returns:
        numpy array, columns = [C, S, D, I]
    """
    data = []

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()

            if len(parts) < 5:
                continue

            stats = list(map(int, parts[1:5]))
            data.append(stats)

    if len(data) == 0:
        raise ValueError(f"No valid utterances found in {filepath}")

    return np.array(data, dtype=int)


def calc_wer(stats_matrix):
    """
    Corpus-level WER:
        WER = sum(S + D + I) / sum(C + S + D)
    """
    C_sum, S_sum, D_sum, I_sum = np.sum(stats_matrix, axis=0)

    errors = S_sum + D_sum + I_sum
    ref_words = C_sum + S_sum + D_sum

    if ref_words == 0:
        return np.nan

    return errors / ref_words


def bootstrap_read_vs_spon(read_data, spon_data,
                           n_boot=10000,
                           alpha=0.05,
                           seed=42):

    rng = np.random.default_rng(seed)

    n_read = len(read_data)
    n_spon = len(spon_data)

    # Observed WER
    wer_read = calc_wer(read_data)
    wer_spon = calc_wer(spon_data)

    # Positive value = spontaneous is worse
    obs_diff = wer_spon - wer_read

    # Bootstrap distribution
    boot_diffs = np.zeros(n_boot)

    for b in range(n_boot):

        # Read and spontaneous are different utterance sets,
        # so resample them independently
        read_idx = rng.integers(0, n_read, size=n_read)
        spon_idx = rng.integers(0, n_spon, size=n_spon)

        read_sample = read_data[read_idx]
        spon_sample = spon_data[spon_idx]

        boot_wer_read = calc_wer(read_sample)
        boot_wer_spon = calc_wer(spon_sample)

        boot_diffs[b] = boot_wer_spon - boot_wer_read

    # 95% percentile bootstrap CI
    ci_low = np.percentile(
        boot_diffs,
        (alpha / 2) * 100
    )

    ci_high = np.percentile(
        boot_diffs,
        (1 - alpha / 2) * 100
    )

    # Centered-bootstrap p-value:
    boot_mean = np.mean(boot_diffs)
    null_dist = boot_diffs - boot_mean

    count = np.sum(
        np.abs(null_dist) >= np.abs(obs_diff)
    )

    p_value = (count + 1) / (n_boot + 1)

    return (
        wer_read,
        wer_spon,
        obs_diff,
        ci_low,
        ci_high,
        p_value,
        n_read,
        n_spon
    )


def main():

    if not os.path.exists(READ_FILE):
        print(f"ERROR: {READ_FILE} not found.")
        return

    if not os.path.exists(SPON_FILE):
        print(f"ERROR: {SPON_FILE} not found.")
        return

    read_data = load_utterance_data(READ_FILE)
    spon_data = load_utterance_data(SPON_FILE)

    (
        wer_read,
        wer_spon,
        diff,
        ci_low,
        ci_high,
        p_value,
        n_read,
        n_spon
    ) = bootstrap_read_vs_spon(
        read_data,
        spon_data,
        n_boot=NUM_BOOTSTRAPS,
        alpha=ALPHA,
        seed=RANDOM_SEED
    )

    print("=" * 50)
    print("Utterance-level bootstrap: Read vs Spontaneous")
    print("=" * 50)

    print(f"N read utterances         : {n_read}")
    print(f"N spontaneous utterances  : {n_spon}")

    print(f"\nWER read                  : {wer_read * 100:.2f}%")
    print(f"WER spontaneous           : {wer_spon * 100:.2f}%")

    print(
        f"Difference (Spon - Read)   : "
        f"{diff * 100:+.2f} percentage points"
    )

    print(
        f"95% bootstrap CI           : "
        f"[{ci_low * 100:+.2f}, {ci_high * 100:+.2f}]"
    )

    print(f"Bootstrap p-value          : {p_value:.4f}")

    if p_value < 0.05:
        print("Statistically significant  : Yes")
    else:
        print("Statistically significant  : No")

    print("=" * 50)


if __name__ == "__main__":
    main()
