# plot_loss_from_log.py
# 独立脚本，x 轴显示 Training Steps

import re
import matplotlib.pyplot as plt
import numpy as np


def parse_training_log(log_file_path):
    """
    只读方式解析训练日志文件
    
    格式: Epoch X Step Y | Train loss Z | Val loss W | Tokens V
    """
    train_losses = []
    val_losses = []
    tokens_seen = []
    steps = []  # 新增：记录 step 数
    
    with open(log_file_path, 'r', encoding='utf-8') as f:
        log_text = f.read()
    
    # 正则表达式匹配，同时提取 Step
    pattern = r'Epoch \d+ Step (\d+) \| Train loss ([\d.]+) \| Val loss ([\d.]+) \| Tokens (\d+)'
    matches = re.findall(pattern, log_text)
    
    for match in matches:
        steps.append(int(match[0]))
        train_losses.append(float(match[1]))
        val_losses.append(float(match[2]))
        tokens_seen.append(int(match[3]))
    
    print(f"解析到 {len(train_losses)} 个评估点")
    print(f"  Step 范围: {steps[0]} ~ {steps[-1]}")
    print(f"  Train loss: {min(train_losses):.4f} ~ {max(train_losses):.4f}")
    print(f"  Val loss:   {min(val_losses):.4f} ~ {max(val_losses):.4f}")
    
    return steps, train_losses, val_losses, tokens_seen


def plot_losses_with_steps(steps, train_losses, val_losses, tokens_seen, save_path="loss.pdf"):
    """
    绘制损失曲线，x 轴显示 Training Steps
    """
    fig, ax1 = plt.subplots(figsize=(5, 3))

    # Plot training and validation loss against steps
    ax1.plot(steps, train_losses, label="Training loss")
    ax1.plot(steps, val_losses, linestyle="-.", label="Validation loss")
    ax1.set_xlabel("Training Steps")
    ax1.set_ylabel("Loss")
    ax1.legend(loc="upper right")

    # Create a second x-axis for tokens seen
    ax2 = ax1.twiny()
    ax2.plot(tokens_seen, train_losses, alpha=0)  # Invisible plot for aligning ticks
    ax2.set_xlabel("Tokens seen")

    fig.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.show()
    print(f"损失曲线已保存到: {save_path}")


if __name__ == "__main__":
    # 日志文件路径（与脚本在同一目录）
    log_file = "job.78336.out"
    
    print(f"正在读取: {log_file}")
    
    # 解析日志
    steps, train_losses, val_losses, tokens_seen = parse_training_log(log_file)
    
    if len(train_losses) == 0:
        print("错误: 未找到有效的训练数据")
        exit(1)
    
    # 绘制损失曲线（x 轴为 Training Steps）
    plot_losses_with_steps(steps, train_losses, val_losses, tokens_seen, save_path="loss.pdf")
    
    print("\n完成！")