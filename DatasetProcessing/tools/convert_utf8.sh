#!/bin/bash

# Input the directory for saving the TextGrid files, e.g., /tudelft.net/staff-bulk/ewi/insy/SpeechLab/yuanyuanzhang/DysOne/M02/Dut/Spon
if [ -z "$1" ]; then
    echo "Usage: $0 <path_to_directory>"
    exit 1
fi

DIR="$1"

# Check if the provided directory exists
if [ ! -d "$DIR" ]; then
    echo "Error: Directory '$DIR' does not exist."
    exit 1
fi

# Create the backup directory for original non-UTF-8 files
BACKUP_DIR="${DIR}/OrgTextGridFiles"
mkdir -p "$BACKUP_DIR"


for file in "$DIR"/*.TextGrid; do
    
    base_name=$(basename "$file")
    encoding=$(file -b --mime-encoding "$file")
    
    if [ "$encoding" = "utf-8" ]; then
        echo "✅ Passed: '$base_name' is already $encoding. Skipping."
        continue
    fi
    
    echo "🔄 Converting: '$base_name' is encoded as $encoding."
    
    cp "$file" "$BACKUP_DIR/$base_name"
    
    iconv -f "$encoding" -t utf-8 "$BACKUP_DIR/$base_name" -o "$file" 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo "Successfully converted '$base_name' to utf-8."
    else
        echo "FAILED to convert '$base_name'. Restoring original."
        # If conversion fails, put the original file back
        cp "$BACKUP_DIR/$base_name" "$file"
    fi

done

echo "-----------------------------------"
echo "Done! Original non-utf-8 files are backed up in: $BACKUP_DIR"
