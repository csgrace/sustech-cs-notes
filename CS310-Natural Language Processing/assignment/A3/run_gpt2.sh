#!/bin/bash
#SBATCH --job-name=run_gpt2
#SBATCH -o job.%j.out
#SBATCH --partition=rtx2080ti
#SBATCH --qos=rtx2080ti
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=24:00:00

export CUDA_VISIBLE_DEVICES=0   
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD":$PYTHONPATH

source /opt/ohpc/pub/apps/anaconda3/etc/profile.d/conda.sh
conda activate base  

cd /home/xuyang_lab/cse12311043/A3

echo "Starting pretraining..."
echo "Checking GPU status..."
nvidia-smi 

python -u run_pretrain.py \
  --data_file wikizh.txt \
  --token_ids_file wikizh_tokens.bin \
  --tokenizer wikizh_tokenizer_whitespace.json \
  --output_dir model_checkpoints \
  --batch_size 2 \
  --n_epochs 1 \
  --eval_freq 500 \
  --save_ckpt_freq 5000 \
  --lr 1e-4 \
  --use_warmup \
  --fp16

echo "Pretraining finished!"