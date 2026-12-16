# Copyright (c) Sebastian Raschka under Apache License 2.0 (see LICENSE.txt).
# Source for "Build a Large Language Model From Scratch"
#   - https://www.manning.com/books/build-a-large-language-model-from-scratch
# Code: https://github.com/rasbt/LLMs-from-scratch

"""
Script for pretraining a small GPT-2 124M parameter model
on Chinese Wikipedia text data.

Before running this script, make sure you:
1. Extracted and preprocessed the text data
2. Trained a BPE tokenizer on the text data
"""

import argparse
import os
import time
from pathlib import Path
import math
from torch.optim.lr_scheduler import LambdaLR

from tokenizers import Tokenizer
import torch
from utils import (
    GPTModel,
    calc_loss_batch,
    create_dataloader_v1,
    evaluate_model,
    plot_losses,
    read_data_from_path,
)


def create_dataloaders(
    text_data, tokenizer, train_ratio, batch_size, max_length, stride, num_workers=0
):
    """Create training and validation dataloaders from text data."""
    # If text_data is a path to a token binary file, compute split on token count
    if isinstance(text_data, str) and os.path.isfile(text_data) and text_data.endswith('.bin'):
        import numpy as np

        arr = np.memmap(text_data, mode='r', dtype=np.int32)
        token_count = arr.shape[0]
        split_idx = int(train_ratio * token_count)

        train_loader = create_dataloader_v1(
            (text_data, 0, split_idx),
            tokenizer=tokenizer,
            batch_size=batch_size,
            max_length=max_length,
            stride=stride,
            drop_last=True,
            shuffle=True,
            num_workers=num_workers,
        )
        val_loader = create_dataloader_v1(
            (text_data, split_idx, token_count),
            tokenizer=tokenizer,
            batch_size=batch_size,
            max_length=max_length,
            stride=stride,
            drop_last=False,
            shuffle=False,
            num_workers=num_workers,
        )
    else:
        split_idx = int(train_ratio * len(text_data))
        train_loader = create_dataloader_v1(
            text_data[:split_idx],
            tokenizer=tokenizer,
            batch_size=batch_size,
            max_length=max_length,
            stride=stride,
            drop_last=True,
            shuffle=True,
            num_workers=num_workers,
        )
        val_loader = create_dataloader_v1(
            text_data[split_idx:],
            tokenizer=tokenizer,
            batch_size=batch_size,
            max_length=max_length,
            stride=stride,
            drop_last=False,
            shuffle=False,
            num_workers=num_workers,
        )
    return train_loader, val_loader

def iterate_text_data(data_path, chunk_size=1024*1024):  # 每次读取 1MB
    if os.path.isfile(data_path):
        with open(data_path, 'r', encoding='utf-8') as f:
            buffer = ""
            for line in f:
                buffer += line
                # 当缓冲区达到 chunk_size 或者遇到 <|endoftext|> 分隔符时，就产出数据
                if len(buffer) >= chunk_size or "<|endoftext|>" in buffer:
                    yield buffer
                    buffer = ""
            if buffer:  
                yield buffer
    else:
        for file in os.listdir(data_path):
            with open(os.path.join(data_path, file), 'r', encoding='utf-8') as f:
                for chunk in iterate_text_data(f):
                    yield chunk
                    
def convert_time(seconds):
    """Convert seconds to hours, minutes, seconds."""
    hours, rem = divmod(seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return int(hours), int(minutes), int(seconds)

def get_lr_scheduler(optimizer, warmup_steps, total_steps):

    def lr_lambda(step):
        if step < warmup_steps:
            # 线性 warmup: 从 0 增加到 1
            return step / max(1, warmup_steps)
        else:
            # Cosine decay: 从 1 衰减到 0
            progress = (step - warmup_steps) / max(1, (total_steps - warmup_steps))
            return 0.5 * (1 + math.cos(math.pi * progress))
    
    return LambdaLR(optimizer, lr_lambda)

def train_model_simple(
    model,
    optimizer,
    device,
    n_epochs,
    eval_freq,
    eval_iter,
    output_dir,
    save_ckpt_freq,
    tokenizer,
    data_path,
    batch_size=1024,
    train_ratio=0.90,
    fp16=False,
    token_ids_file=None,
    use_warmup=True,
    context_length=1024, 
):
    """
    Simple training loop for GPT model.
    
    Args:
        model: The GPT model to train
        optimizer: The optimizer
        device: Device to train on
        n_epochs: Number of epochs to train
        eval_freq: Evaluate every N steps
        eval_iter: Number of iterations for evaluation
        output_dir: Directory to save checkpoints
        save_ckpt_freq: Save checkpoint every N steps
        tokenizer: Tokenizer for encoding text
        data_path: Path to the training data file or directory
        batch_size: Batch size for training
        train_ratio: Ratio of data to use for training (rest for validation)
        
    Returns:
        Tuple of (train_losses, val_losses, track_tokens_seen)
    """
    ### START YOUR CODE ###
    # Initialize tracking variables
    train_losses, val_losses, track_tokens_seen = [], [], []
    tokens_seen = 0
    global_step = 0
    start_time = time.time()
    
    # Read either a precomputed token ids file or raw text
    if token_ids_file is not None:
        print(f"Using token ids file as dataset: {token_ids_file}")
        text_data = token_ids_file
    else:
        print(f"Loading training text from: {data_path}")
        text_data = read_data_from_path(data_path)
        print(f"Loaded text size: {len(text_data):,} chars")

        had_eot = text_data.endswith("<|endoftext|>")
        if not had_eot:
            text_data += " <|endoftext|> "
        print(f"End token already present: {had_eot}")
    
    # TODO: Create training and validation dataloaders using create_dataloaders()
    context_length = context_length 
    train_loader, val_loader = create_dataloaders(
        text_data=text_data,
        tokenizer=tokenizer,
        train_ratio=train_ratio,
        batch_size=batch_size,
        max_length=context_length,
        stride=context_length // 2,
    )

    # 学习率调度器 
    total_steps = len(train_loader) * n_epochs
    warmup_steps = int(0.1 * total_steps)  # 10% 步数用于 warmup
    
    scheduler = None
    if use_warmup and warmup_steps > 0:
        scheduler = get_lr_scheduler(optimizer, warmup_steps, total_steps)
        print(f"\n[LR Scheduler] Enabled")
        print(f"  - Total training steps: {total_steps}")
        print(f"  - Warmup steps: {warmup_steps} (10%)")
        print(f"  - Initial LR: {optimizer.param_groups[0]['lr']:.2e}")
        print(f"  - Peak LR: same as initial LR")
        print(f"  - Final LR: 0 (cosine decay to 0)")
    else:
        print(f"\n[LR Scheduler] Disabled - using constant LR={optimizer.param_groups[0]['lr']:.2e}")

    # TODO: Print useful information (total batches, vocab size, context length, data size)
    print(f"Total training batches: {len(train_loader)}")
    print(f"Total validation batches: {len(val_loader)}")
    print(f"Tokenizer vocab size: {tokenizer.get_vocab_size()}")
    print(f"Context length: {context_length}")
    # If we used a token ids file, report token counts instead of char length
    if isinstance(text_data, str) and os.path.isfile(text_data) and text_data.endswith('.bin'):
        import numpy as _np
        arr = _np.memmap(text_data, mode='r', dtype=_np.int32)
        print(f"Total tokens in token file: {arr.shape[0]}")
    else:
        print(f"Total data size (chars): {len(text_data)}")
    print(f"Estimated tokens per training step: {batch_size * context_length:,}")

    # TODO: Implement the training loop
    print(
        f"Training config | epochs={n_epochs}, eval_freq={eval_freq}, "
        f"save_ckpt_freq={save_ckpt_freq}, batch_size={batch_size}"
    )
    # For each epoch:
    #   - Set model to train mode
    #   - Iterate through train_loader batches
    #   - For each batch:
    #     * Zero gradients
    #     * Calculate loss using calc_loss_batch()
    #     * Backward pass
    #     * Optimizer step
    #     * Update tokens_seen and global_step
    #     * If global_step % eval_freq == 0: evaluate and record losses
    #     * If global_step % save_ckpt_freq == 0: save checkpoint
    
    # Optionally use mixed precision to reduce memory usage
    use_amp = fp16 and (device.type == "cuda")
    scaler = torch.cuda.amp.GradScaler() if use_amp else None

    try:
        for epoch in range(n_epochs):
            model.train()
            print(f"\nStarting Epoch {epoch+1}/{n_epochs}")

            for input_batch, target_batch in train_loader:
                input_batch = input_batch.to(device)
                target_batch = target_batch.to(device)

                optimizer.zero_grad()

                # Forward + loss
                logits = model(input_batch)
                loss = torch.nn.functional.cross_entropy(
                    logits.flatten(0, 1), 
                    target_batch.flatten()
                )
                # Backward
                loss.backward()
                # Gradient clipping 
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)

                optimizer.step()
                if scheduler is not None:
                    scheduler.step()

                tokens_seen += input_batch.numel()
                global_step += 1

                # evaluation
                if global_step % eval_freq == 0:
                    train_loss, val_loss = evaluate_model(
                        model, train_loader, val_loader, device, eval_iter
                    )

                    train_losses.append(train_loss)
                    val_losses.append(val_loss)
                    track_tokens_seen.append(tokens_seen)

                    print(
                        f"Epoch {epoch+1} Step {global_step} | "
                        f"Train loss {train_loss:.4f} | Val loss {val_loss:.4f} | "
                        f"Tokens {tokens_seen}"
                    )

                # checkpoint
                if global_step % save_ckpt_freq == 0:
                    ckpt_path = output_dir / f"model_step{global_step}.pth"
                    torch.save(model.state_dict(), ckpt_path)
                    print(f"Saved checkpoint: {ckpt_path}")

    except KeyboardInterrupt:
        # TODO: Handle KeyboardInterrupt to save interrupted checkpoint
        print("Interrupted! Saving checkpoint...")
        ckpt_path = output_dir / f"interrupt_step{global_step}.pth"
        torch.save(model.state_dict(), ckpt_path)
        print(f"Interrupted checkpoint saved: {ckpt_path}")
    
    
    # TODO: Save final checkpoint
    final_path = output_dir / "model_final.pth"
    torch.save(model.state_dict(), final_path)
    print(f"Saved final model: {final_path}")
    elapsed = time.time() - start_time
    hours, minutes, seconds = convert_time(elapsed)
    tokens_per_sec = tokens_seen / max(elapsed, 1e-8)
    print(
        f"Training finished in {hours}h {minutes}m {seconds}s | "
        f"Throughput: {tokens_per_sec:,.2f} tokens/s"
    )
    
    ### END YOUR CODE ###
    
    return train_losses, val_losses, track_tokens_seen


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description="GPT Model Training Configuration",
    )

    parser.add_argument(
        "--data_file", "--data",
        type=str,
        required=True,
        help="Path to the training data file or directory containing .txt files (e.g., data/wiki_zh_2019.txt or data/wiki_zh_2019/)",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="model_checkpoints",
        help="Directory where the model checkpoints will be saved",
    )
    parser.add_argument(
        "--n_epochs", type=int, default=1, help="Number of epochs to train the model"
    )
    parser.add_argument(
        "--tokenizer",
        type=str,
        required=True,
        help="Path to the tokenizer JSON file (e.g., tokenizer/wikizh_tokenizer_whitespace.json)",
    )
    parser.add_argument(
        "--eval_freq",
        type=int,
        default=100,
        help="Frequency of evaluations during training (in steps)",
    )
    parser.add_argument(
        "--save_ckpt_freq",
        type=int,
        default=100_000,
        help="Frequency of saving model checkpoints during training (in steps)",
    )
    parser.add_argument(
        "--lr", type=float, default=1e-4, help="Learning rate for the optimizer"
    )
    parser.add_argument(
        "--batch_size", type=int, default=4, help="Batch size for training"
    )
    parser.add_argument(
        "--train_ratio", type=float, default=0.90, help="Ratio of data for training (rest for validation)"
    )
    parser.add_argument(
        "--vocab_size", type=int, default=52000, help="Vocabulary size (should match tokenizer)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Uses a very small model for debugging purposes",
    )

    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Device to use for training (e.g., 'cuda', 'cuda:0', or 'cpu'). If not set, uses cuda if available.",
    )

    parser.add_argument(
        "--fp16",
        action="store_true",
        help="Enable mixed-precision training with AMP to reduce GPU memory usage",
    )

    parser.add_argument(
        "--use_checkpoint",
        action="store_true",
        help="Enable activation checkpointing to reduce memory (torch.utils.checkpoint)",
    )

    parser.add_argument(
        "--token_ids_file",
        type=str,
        default=None,
        help="Path to a binary token ids file (int32 raw) created by a tokenizer script",
    )

    parser.add_argument(
        "--use_warmup",
        action="store_true",
        help="Use learning rate warmup + cosine decay scheduler"
    )

    args = parser.parse_args()

    # Set model configuration
    if args.debug:
        GPT_CONFIG_124M = {
            "vocab_size": args.vocab_size,
            "context_length": 10,
            "emb_dim": 12,
            "n_heads": 2,
            "n_layers": 2,
            "drop_rate": 0.0,
            "qkv_bias": False,
        }
    else:
        GPT_CONFIG_124M = {
            "vocab_size": args.vocab_size,  # Should match tokenizer vocab size
            "context_length": 1024,  # Context length
            "emb_dim": 768,  # Embedding dimension
            "n_heads": 12,  # Number of attention heads
            "n_layers": 12,  # Number of layers
            "drop_rate": 0.1,  # Dropout rate
            "qkv_bias": False,  # Query-key-value bias
        }

    # Load tokenizer
    print(f"Loading tokenizer from: {args.tokenizer}")
    tokenizer = Tokenizer.from_file(args.tokenizer)
    
    # Verify vocab size matches
    actual_vocab_size = tokenizer.get_vocab_size()
    if actual_vocab_size != args.vocab_size:
        print(f"Warning: Tokenizer vocab size ({actual_vocab_size}) doesn't match --vocab_size ({args.vocab_size})")
        print(f"Updating model config to use vocab size: {actual_vocab_size}")
        GPT_CONFIG_124M["vocab_size"] = actual_vocab_size

    # Setup device (allow overriding via CLI)
    if args.device is not None:
        device = torch.device(args.device)
    else:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # Initialize model
    torch.manual_seed(123)
    # propagate optional checkpointing flag into model config
    GPT_CONFIG_124M["use_checkpoint"] = args.use_checkpoint
    model = GPTModel(GPT_CONFIG_124M)
    model.to(device)
    
    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Total model parameters: {total_params:,} ({total_params / 1e6:.2f}M)")
    
    # Setup optimizer
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.1)

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Checkpoints will be saved to: {output_dir.absolute()}")

    # Train model
    print("\nStarting training...")
    train_losses, val_losses, tokens_seen = train_model_simple(
        model=model,
        optimizer=optimizer,
        device=device,
        n_epochs=args.n_epochs,
        eval_freq=args.eval_freq,
        eval_iter=2,
        output_dir=output_dir,
        save_ckpt_freq=args.save_ckpt_freq,
        tokenizer=tokenizer,
        data_path=args.data_file,
        batch_size=args.batch_size,
        train_ratio=args.train_ratio,
        fp16=args.fp16,
        token_ids_file=args.token_ids_file,
        use_warmup=args.use_warmup, 
        context_length=GPT_CONFIG_124M["context_length"],
    )

    ### START YOUR CODE ###
    # TODO: Plot losses if train_losses is not empty
    # Hint: Use torch.linspace to create epochs_tensor and call plot_losses()
    if len(train_losses) > 0:
        print(f"Plotting {len(train_losses)} recorded loss points...")
        epochs_tensor = torch.linspace(
            1, len(train_losses), len(train_losses)
        )
        plot_losses(
            epochs_tensor,
            tokens_seen,
            train_losses,
            val_losses
        )
    else:
        print("No evaluation points recorded; skipping loss plot.")
    
    # TODO: Save the final model to output_dir / "model_final.pth"
    torch.save(model.state_dict(), output_dir / "model_final.pth")
    print(f"Final model checkpoint written to: {output_dir / 'model_final.pth'}")
    
    ### END YOUR CODE ###
    
    # Print GPU memory usage if CUDA is available
    if torch.cuda.is_available():
        print(f"Maximum GPU memory allocated: {torch.cuda.max_memory_allocated() / 1e9:.2f} GB")
    
    print("Training completed!")
