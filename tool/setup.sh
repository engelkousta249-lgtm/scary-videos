#!/bin/bash
# Installs everything needed. About 3 minutes.
set -e
pip install --break-system-packages -q torch diffusers transformers accelerate safetensors huggingface_hub kokoro-onnx soundfile cairocffi opencv-python-headless scipy 2>&1 | grep -i "^error" || true
mkdir -p ~/sv-voice; B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s ~/sv-voice/voices.bin ] || curl -fsSL -o ~/sv-voice/voices.bin $B/voices-v1.0.bin
[ -s ~/sv-voice/model.onnx ] || curl -fsSL -o ~/sv-voice/model.onnx $B/kokoro-v1.0.int8.onnx
python3 -c "
from huggingface_hub import snapshot_download as s;import pathlib
s('Lykon/dreamshaper-xl-v2-turbo',allow_patterns=['*.json','*.txt','*fp16.safetensors'],local_dir=str(pathlib.Path.home()/'sv-model'))" 2>&1 | tail -1
fc-list | grep -qi poppins || echo "WARNING: Poppins font missing"
echo SETUP OK
