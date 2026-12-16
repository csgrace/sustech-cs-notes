#!/bin/bash
#SBATCH -o job.%j.out
#SBATCH -e job.%j.err
#SBATCH --partition=rtx2080ti
#SBATCH --qos=rtx2080ti
#SBATCH -J sft355M
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=12:00:00

source /opt/ohpc/pub/apps/anaconda3/etc/profile.d/conda.sh
conda activate gpt

export PYTHONNOUSERSITE=1

which python
python -V

python run_sft.py \
  --data instruction-data.json \
  --model_config 355M \
  --model_path gpt2-355M.pth \
  --mask_instructions 0 \
  --save_path sft_model_no_mask.pth \
  --generate_response 1 

# python ollama_evaluate_v2.py   --file_path sft_model_no_mask_responses.json   --url https://10.16.76.75:8443

# python run_sft.py \
#   --data instruction-data.json \
#   --model_config 355M \
#   --model_path gpt2-355M.pth \
#   --save_path sft_model_mask.pth \
#   --mask_instructions 1 \
#   --generate_response 1 

# python ollama_evaluate_v2.py   --file_path sft_model_mask_responses.json   --url https://10.16.76.75:8443