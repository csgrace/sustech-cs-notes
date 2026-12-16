#!/bin/bash
#SBATCH -o alpaca_eval.%j.out
#SBATCH --partition=rtx2080ti      
#SBATCH --qos=rtx2080ti
#SBATCH -J alpaca-eval
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G                     
#SBATCH --time=02:00:00

cd /home/xuyang_lab/cse12311043/A5

# # 激活conda环境（确保 alpaca-eval 已安装）
# source /opt/ohpc/pub/apps/anaconda3/etc/profile.d/conda.sh
# conda activate base

# # 设置 OpenAI 兼容服务的 API 密钥和端点
# export OPENAI_API_KEY="course-nlp-2026"
# export OPENAI_BASE_URL="http://172.18.36.53:9810/v1"

# # 可选：避免 tiktoken 缓存问题
# export TIKTOKEN_CACHE_DIR="$HOME/.cache/tiktoken"

# # 运行评估
# alpaca_eval evaluate \
#   --model_outputs '/home/xuyang_lab/cse12311043/A5/model_outputs.json' \
#   --reference_outputs '/home/xuyang_lab/cse12311043/A5/reference_outputs.json' \
#   --annotators_config '/home/xuyang_lab/cse12311043/A5/qwen_judge'



export OPENAI_API_KEY="course-nlp-2026"
export OPENAI_API_BASE="http://172.18.36.53:9810/v1"

# Old alpaca-eval / openai==0.28.x uses OPENAI_API_BASE, not OPENAI_CLIENT_CONFIG_PATH.
alpaca_eval evaluate \
  --model_outputs '/home/xuyang_lab/cse12311043/A5/model_outputs.json' \
  --reference_outputs '/home/xuyang_lab/cse12311043/A5/reference_outputs.json' \
  --annotators_config '/home/xuyang_lab/cse12311043/A5/qwen_judge'

echo "Alpaca Eval finished!"