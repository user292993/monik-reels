#!/bin/bash
# One-time setup in a fresh session (about 1-2 minutes).
set -e
cd "$(dirname "$0")"
pip install --break-system-packages -q kokoro-onnx soundfile scipy pillow numpy skia-python
mkdir -p models
[ -f models/kokoro-v1.0.onnx ] || curl -sSL -o models/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f models/voices-v1.0.bin ] || curl -sSL -o models/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
# iPhone (Apple) emoji images for Arina's captions, 64 px PNGs named by codepoint (e.g. 1f972.png)
if [ ! -f models/emoji/2728.png ]; then
  t=$(mktemp -d); (cd "$t" && npm pack -q emoji-datasource-apple@15.1.2 >/dev/null && tar xzf emoji-datasource-apple-*.tgz)
  mkdir -p models/emoji && cp "$t"/package/img/apple/64/*.png models/emoji/ && rm -rf "$t"
fi
which ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
echo "setup ok"
