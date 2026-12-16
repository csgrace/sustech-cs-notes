#!/bin/bash
#SBATCH -o job.%j.out
#SBATCH --partition=titan
#SBATCH --qos=titan
#SBATCH -J tokenizer_job
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1

echo "Job started"
hostname
date

source /opt/ohpc/pub/apps/anaconda3/etc/profile.d/conda.sh
conda activate base

python train_tokenizer_from_scratch.py \
  --input wikizh.txt \
  --vocab_size 52000 \
  --output wikizh_tokenizer_whitespace.json

echo "Job finished"
date