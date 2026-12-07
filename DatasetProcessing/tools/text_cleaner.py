"""
Normalise the transcriptions in a Kaldi text file.

Input:
    --input_file  : Kaldi text file, "<utterance_id> <transcription>"
Output:
    --output_file : Kaldi text file, "<utterance_id> <normalised transcription>"

Steps:
    1. Keep [SIL] (any case) as [SIL]
    2. Normalise apostrophe variants to '
    3. Lowercase
    4. Remove "*" plus the following character (e.g. word*u -> word)
    5. Replace hyphens with spaces
    6. Remove punctuation except apostrophes
    7. Remove extra spaces

Usage:
    python text_cleaner.py --input_file text --output_file text_clean
"""


import re
import argparse
def text_cleaner(input_file, output_file):


    with open(input_file, 'r', encoding='utf-8') as infile, open(output_file, 'w', encoding='utf-8') as outfile:
        for line in infile:
            # Split the line into uttid and text content
            parts = line.split(maxsplit=1)

            uttid, text_content = parts

            # Protect [SIL]
            text_content = re.sub(r'\[sil\]', ' zzsilplaceholderzz ', text_content, flags=re.IGNORECASE)
 
            # Normalize all apostrophe variants to '
            text_content = re.sub(r"[’‘`´ʼ′]", "'", text_content)
 
            # Convert to lower case
            text_content = text_content.lower()

            # Remove leading spaces
            text_content = text_content.lstrip()
        
            # Remove star + one following character, e.g. this*u -> this
            text_content = re.sub(r'\*\S', '', text_content)

            # Replace hyphens with space
            text_content = text_content.replace('-', ' ')
            
            # Remove punctuations except for apostrophe
            text_content = re.sub(r"[^\w\s']", ' ', text_content)

            # Remove extra spaces
            text_content = re.sub(r'\s+', ' ', text_content).strip()
    
            # Restore [SIL]
            text_content = re.sub(r'\bzzsilplaceholderzz\b', '[SIL]', text_content)

            # Write the cleaned line to the output file
            outfile.write(f"{uttid} {text_content}\n")

def main():
    parser = argparse.ArgumentParser(description="Clean and process text in the input file.")
    parser.add_argument('--input_file', type=str, required=True, help="Path to the input file")
    parser.add_argument('--output_file', type=str, required=True, help="Path to the output file")
    
    args = parser.parse_args()
    
    text_cleaner(args.input_file, args.output_file)

if __name__ == "__main__":
    main()

# For the processed kaldi format text file using this script, the [SIL] is kepted in the text file. To replace [SIL] with "" (i.e., empty content), please use this command:
# [ ! -e text_SIL ] && mv text text_SIL && sed -E 's/\[SIL\]//g; s/ +/ /g; s/ +$//' text_SIL > text && echo "Empty lines:" && awk 'NF==1' text
