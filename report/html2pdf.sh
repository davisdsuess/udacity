#!/bin/sh
# usage: html2pdf.sh input.html output.pdf
PROFILE=$(mktemp -d)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-first-run \
  --user-data-dir="$PROFILE" --no-pdf-header-footer --print-to-pdf="$2" "file://$1" 2>/dev/null
rm -rf "$PROFILE"
