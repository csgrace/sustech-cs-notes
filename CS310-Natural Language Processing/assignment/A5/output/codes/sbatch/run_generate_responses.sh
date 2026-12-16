#!/bin/bash
#SBATCH -o gen_responses.%j.out
#SBATCH --partition=rtx2080ti
#SBATCH --qos=rtx2080ti
#SBATCH -J dpo-generate
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00

cd /home/xuyang_lab/cse12311043/A5

# Ensure tiktoken uses a local cache that is accessible on compute nodes
export TIKTOKEN_CACHE_DIR="$HOME/.cache/tiktoken"

# Optional: seed tiktoken cache from local GPT-2 tokenizer files
# Place vocab.bpe and encoder.json under $PWD/gpt2_tokenizer to use this.
export TOKENIZER_DIR="$PWD/gpt2_tokenizer"
if [[ -f "$TOKENIZER_DIR/vocab.bpe" && -f "$TOKENIZER_DIR/encoder.json" ]]; then
  python - <<'PY'
import os
import shutil

cache_dir = os.environ["TIKTOKEN_CACHE_DIR"]
src_dir = os.environ["TOKENIZER_DIR"]
# tiktoken caches files by sha1(url). These are the GPT-2 cache keys.
cache_keys = {
    "vocab.bpe": "6d1cbeee0f20b3d9449abfede4726ed8212e3aee",
    "encoder.json": "6c7ea1a7e38e3a7f062df639a5b80947f075ffe6",
}

os.makedirs(cache_dir, exist_ok=True)
for name, cache_key in cache_keys.items():
    src = os.path.join(src_dir, name)
    dst = os.path.join(cache_dir, cache_key)
    if os.path.exists(src) and not os.path.exists(dst):
        shutil.copyfile(src, dst)
PY
fi

export CUDA_VISIBLE_DEVICES=0
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD":$PYTHONPATH

source /opt/ohpc/pub/apps/anaconda3/etc/profile.d/conda.sh
conda activate base

echo "Starting response generation..."
echo "Checking GPU status..."

nvidia-smi

python generate_dpo_responses.py \
  --input /home/xuyang_lab/cse12311043/A5/alpaca_eval.json \
  --output /home/xuyang_lab/cse12311043/A5/model_outputs.json \
  --model /home/xuyang_lab/cse12311043/A5/gpt2-medium355M-dpo.pth

echo "Response generation finished!"