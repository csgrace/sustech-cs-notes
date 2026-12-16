import argparse
import json
import torch
from functools import partial
from torch.utils.data import Dataset, DataLoader
from transformers import AutoModelForCausalLM
# import tiktoken
from utils import GPTModel, plot_losses, text_to_token_ids, token_ids_to_text
from transformers import AutoTokenizer
import math

def format_input(entry):
    instruction_text = (
        f"Below is an instruction that describes a task. "
        f"Write a response that appropriately completes the request."

        ### START YOUR CODE ###
        # Format the instruction
        f"\n\n### Instruction:\n{entry['instruction']}"
        ### END YOUR CODE ###
    )

    ### START YOUR CODE ###
    # Format the input
    input_text = f"\n\n### Input:\n{entry['input']}" if entry["input"] else ""
    ### END YOUR CODE ###

    return instruction_text + input_text


def init_data_loaders(data, tokenizer, batch_size, dataset_class, collate_fn):
    # Split data into train_data, test_data, val_data
    train_portion = int(len(data) * 0.85)  # 85% for training
    test_portion = int(len(data) * 0.1)    # 10% for testing
    val_portion = len(data) - train_portion - test_portion  # Remaining 5% for validation

    ### START YOUR CODE ###
    train_data = data[:train_portion]
    test_data = data[train_portion:train_portion + test_portion]
    val_data = data[train_portion + test_portion:]

    train_dataset = dataset_class(train_data, tokenizer)
    test_dataset = dataset_class(test_data, tokenizer)
    val_dataset = dataset_class(val_data, tokenizer)

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        collate_fn=collate_fn,
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        collate_fn=collate_fn,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        collate_fn=collate_fn,
    )
    ### END YOUR CODE ###

    return train_loader, test_loader, val_loader


# InstructionDataset class, without masking the instruction_plus_input positions.
class InstructionDataset(Dataset):
    def __init__(self, data, tokenizer):
        self.data = data

        # Pre-tokenize texts
        self.encoded_texts = []
        for entry in data:
            ### START YOUR CODE ###
            # Format the instruction and input, by calling `format_input()`
            instruction_plus_input = format_input(entry)

            # Format the response
            response_text = f"\n\n### Response:\n{entry['output']}"

            # Concatenate the above two strings
            full_text = instruction_plus_input + response_text

            # Tokenize the full text, and append to self.encoded_texts
            self.encoded_texts.append(tokenizer.encode(full_text, add_special_tokens=False))
            ### END YOUR CODE ###
        if len(self.encoded_texts) != len(self.data):
            print(f"[WARN] InstructionDataset: data={len(self.data)} encoded={len(self.encoded_texts)}")

    def __getitem__(self, index):
        return self.encoded_texts[index]

    def __len__(self):
        return len(self.encoded_texts)


# InstructionDatasetMask class, with masking the instruction_plus_input positions.
class InstructionDatasetMask(Dataset):
    def __init__(self, data, tokenizer):
        self.data = data

        # New: Separate list for instruction lengths
        self.instruction_lengths = []
        self.encoded_texts = []

        for entry in data:
            ### START YOUR CODE ###
            # Format the instruction and input, by calling `format_input()`
            instruction_plus_input = format_input(entry)

            # Format the response
            response_text = f"\n\n### Response:\n{entry['output']}"

            # Concatenate the above two strings
            full_text = instruction_plus_input + response_text

            # Tokenize the full text, and append to self.encoded_texts
            self.encoded_texts.append(tokenizer.encode(full_text, add_special_tokens=False))

            # New: collect instruction lengths, and append to self.instruction_lengths
            instruction_length = len(tokenizer.encode(instruction_plus_input, add_special_tokens=False))
            self.instruction_lengths.append(instruction_length)
            ### END YOUR CODE ###
        if len(self.encoded_texts) != len(self.data):
            print(f"[WARN] InstructionDatasetMask: data={len(self.data)} encoded={len(self.encoded_texts)} instr_lens={len(self.instruction_lengths)}")

    def __getitem__(self, index):
        # New: return both instruction lengths and texts separately
        return self.instruction_lengths[index], self.encoded_texts[index]

    def __len__(self):
        return len(self.encoded_texts)


# Custom collate function without masking
def custom_collate_fn(
    batch,
    pad_token_id=50256,
    ignore_index=-100,
    allowed_max_length=None,
    device="cpu"
    ):
    # Find the longest sequence in the batch
    batch_max_length = max(len(item)+1 for item in batch)

    # Pad and prepare inputs and targets
    inputs_list, targets_list = [], []

    for item in batch:
        ### START YOUR CODE ###
        # Pad sequence to batch_max_length
        padded = torch.tensor(
            item + [pad_token_id] * (batch_max_length - len(item)),
            dtype=torch.long,
        )

        # Truncate the last token for inputs
        # Shift +1 to the right for targets
        inputs = padded[:-1].clone()
        targets = padded[1:].clone()

        # Replace all but the first padding tokens in targets with ignore_index
        pad_positions = torch.where(targets == pad_token_id)[0]
        if len(pad_positions) > 1:
            targets[pad_positions[1:]] = ignore_index
        ### END YOUR CODE ###

        # Optionally truncate to maximum sequence length
        if allowed_max_length is not None:
            inputs = inputs[:allowed_max_length]
            targets = targets[:allowed_max_length]

        inputs_list.append(inputs)
        targets_list.append(targets)

    # Convert list of inputs and targets to tensors and transfer to target device
    ### START YOUR CODE ###
    # Hint: call torch.stack()
    inputs_tensor = torch.stack(inputs_list).to(device)
    targets_tensor = torch.stack(targets_list).to(device)
    ### END YOUR CODE ###

    return inputs_tensor, targets_tensor


def custom_collcate_fn_mask(
    batch,
    pad_token_id=50256,
    ignore_index=-100,
    allowed_max_length=None,
    device="cpu"
    ):
    ### START YOUR CODE ###
    instruction_lengths = [item[0] for item in batch]
    token_batches = [item[1] for item in batch]

    batch_max_length = max(len(item) + 1 for item in token_batches)
    inputs_list, targets_list = [], []

    for instruction_length, item in zip(instruction_lengths, token_batches):
        padded = torch.tensor(
            item + [pad_token_id] * (batch_max_length - len(item)),
            dtype=torch.long,
        )
        inputs = padded[:-1].clone()
        targets = padded[1:].clone()

        prompt_target_length = min(instruction_length, targets.numel())
        if prompt_target_length > 0:
            targets[:prompt_target_length] = ignore_index

        pad_positions = torch.where(targets == pad_token_id)[0]
        if len(pad_positions) > 1:
            targets[pad_positions[1:]] = ignore_index

        if allowed_max_length is not None:
            inputs = inputs[:allowed_max_length]
            targets = targets[:allowed_max_length]

        inputs_list.append(inputs)
        targets_list.append(targets)

    inputs_tensor = torch.stack(inputs_list).to(device)
    targets_tensor = torch.stack(targets_list).to(device)
    
    if torch.rand(1).item() < 0.01:  # 1% 概率打印
        masked = (targets_tensor == ignore_index).sum().item()
        total = targets_tensor.numel()
        print(f"[MASK DEBUG] masked={masked}/{total} ({masked/total:.2%})")
    return inputs_tensor, targets_tensor
    ### END YOUR CODE ###


def train_model(model, optimizer, device, n_epochs, batch_size, train_loader, val_loader):
    ### START YOUR CODE ###
    train_losses = []
    val_losses = []

    total_steps = n_epochs * len(train_loader)
    warmup_steps = int(total_steps * 0.1) 

    def lr_lambda(current_step):
        if current_step < warmup_steps:
            return float(current_step) / float(max(1, warmup_steps))
        progress = float(current_step - warmup_steps) / float(max(1, total_steps - warmup_steps))
        return max(0.0, 0.5 * (1.0 + math.cos(math.pi * progress)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

    loss_fn = torch.nn.CrossEntropyLoss(ignore_index=-100)
    log_interval = 10
    global_step = 0

    for epoch in range(n_epochs):
        model.train()
        running_train_loss = 0.0
        print(f"Epoch {epoch + 1}/{n_epochs}")

        for step, (inputs, targets) in enumerate(train_loader, start=1):
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = loss_fn(logits.view(-1, logits.size(-1)), targets.view(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            scheduler.step() # 新增：更新学习率
            running_train_loss += loss.item()
            global_step += 1

            if step % log_interval == 0 or step == len(train_loader):
                lr = optimizer.param_groups[0]["lr"]
                tokens = inputs.numel()
                print(f"  step {step}/{len(train_loader)} loss={loss.item():.4f} lr={lr:.2e} tokens={tokens}")

        epoch_train_loss = running_train_loss / max(len(train_loader), 1)
        train_losses.append(epoch_train_loss)

        model.eval()
        running_val_loss = 0.0
        with torch.no_grad():
            for inputs, targets in val_loader:
                logits = model(inputs)
                loss = loss_fn(logits.view(-1, logits.size(-1)), targets.view(-1))
                running_val_loss += loss.item()

        epoch_val_loss = running_val_loss / max(len(val_loader), 1)
        val_losses.append(epoch_val_loss)
        print(
            f"Epoch {epoch + 1} done - train loss: {train_losses[-1]:.4f}, val loss: {epoch_val_loss:.4f}"
        )
    ### END YOUR CODE ###
    return train_losses, val_losses


def generate(model, input_ids, max_new_tokens:int=256):
    ### START YOUR CODE ###
    model.eval()
    device = next(model.parameters()).device
    eos_id = 50256  # <|endoftext|> token ID
    idx = input_ids.to(device)

    with torch.no_grad():
        for _ in range(max_new_tokens):
            # 截断输入以匹配模型的上下文长度
            idx_cond = idx[:, -1024:]
            logits = model(idx_cond)
            
            # 使用贪心策略选择下一个 token
            next_token = logits[:, -1, :].argmax(dim=-1, keepdim=True)
            
            # 拼接新的 token
            idx = torch.cat([idx, next_token], dim=1)
            
            # 如果生成的 token 是结束符，则停止生成
            if next_token.item() == eos_id:
                break
    ### END YOUR CODE ###
    return idx


def main(args):
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    allowed_max_length = 1024
    # tokenizer = tiktoken.get_encoding("gpt2")
    tokenizer = AutoTokenizer.from_pretrained("./gpt2_tokenizer", local_files_only=True)
    tokenizer.pad_token = tokenizer.eos_token

    if args.mask_instructions == 1:
        CustomDataset = InstructionDatasetMask
        customized_collate_fn = partial(
            custom_collcate_fn_mask,
            allowed_max_length=allowed_max_length,
            device=device,
            pad_token_id=tokenizer.pad_token_id,
        )
    elif args.mask_instructions == 0:
        CustomDataset = InstructionDataset
        customized_collate_fn = partial(
            custom_collate_fn,
            allowed_max_length=allowed_max_length,
            device=device,
            pad_token_id=tokenizer.pad_token_id,
        )
    
    # Load the data
    with open(args.data, "r", encoding="utf-8") as file:
        data = json.load(file)
    train_portion = int(len(data) * 0.85)
    test_portion = int(len(data) * 0.1)
    test_data = data[train_portion:train_portion + test_portion]
    batch_size = 8
    train_loader, test_loader, val_loader = init_data_loaders(
        data,
        tokenizer,
        batch_size,
        CustomDataset,
        customized_collate_fn,
    )
    print("Data loaded.")
    print(f"[INFO] train batches: {len(train_loader)}, val batches: {len(val_loader)}, test batches: {len(test_loader)}")
    print(f"[INFO] batch_size={batch_size}, mask_instructions={args.mask_instructions}, device={device}")
    
    # Configure the model
    BASE_CONFIG = {
            "vocab_size": 50257,     # Vocabulary size
            "context_length": 1024,  # Context length
            "drop_rate": 0.0,        # Dropout rate
            "qkv_bias": True         # Query-key-value bias
    }
    model_configs = {
        "124M": {"emb_dim": 768, "n_layers": 12, "n_heads": 12},
        "355M": {"emb_dim": 1024, "n_layers": 24, "n_heads": 16},
    }
    BASE_CONFIG.update(model_configs[args.model_config])

    # Load the pretrained model
    ### START YOUR CODE ###
    model = GPTModel(BASE_CONFIG).to(device)
    model_path = args.model_path or f"gpt2-{args.model_config}.pth"
    state_dict = torch.load(model_path, map_location=device)
    model.load_state_dict(state_dict)
    ### END YOUR CODE ###
    print("Pretrained model loaded.")

    # Training hyperparameters
    num_epochs = 2
    
    # Optimizer
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.00005, weight_decay=0.1)

    # Run SFT 
    ### START YOUR CODE ###
    # Main training loop
    train_losses, val_losses = train_model(
        model,
        optimizer,
        device,
        num_epochs,
        batch_size,
        train_loader,
        val_loader,
    )
    ### END YOUR CODE ###

    # Save the model
    ### START YOUR CODE ###
    torch.save(model.state_dict(), args.save_path)
    ### END YOUR CODE ###

    # Plot the training and validation losses
    ### START YOUR CODE ###
    epochs_seen = list(range(1, len(train_losses) + 1))
    tokens_seen = [epoch * len(train_loader) * batch_size for epoch in epochs_seen]
    plot_losses(epochs_seen, tokens_seen, train_losses, val_losses)

    if args.generate_responses == 1:
        responses = []
        from tqdm import tqdm
        import re   # 确保导入

        for entry in tqdm(test_data, desc="Generating responses"):
            prompt = format_input(entry) + "\n\n### Response:\n"
            
            input_ids = tokenizer(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(device)
            output_ids = generate(model, input_ids, max_new_tokens=128)

            prompt_len = input_ids.shape[1]
            gen_ids = output_ids[0][prompt_len:]
            response_text = tokenizer.decode(gen_ids.tolist(), skip_special_tokens=False)
            response_text = response_text.replace("<|endoftext|>", "").strip()

            response_text = re.sub(r'```[\s\S]*?```', '', response_text)
            response_text = re.sub(r'`[^`]*`', '', response_text)
            response_text = re.sub(r'-\s*\d+\s+\d+', '', response_text)
            response_text = re.sub(r'(?i)use the subtraction operator.*?\n', '', response_text)
            response_text = re.sub(r'(?i)in the language you’re working with.*?\n', '', response_text)
            response_text = re.sub(r'^\s*[-+]?\d+\s*$', '', response_text, flags=re.MULTILINE)
            
            if not response_text.strip() or re.match(r'^[\d\W]+$', response_text):
                response_text = "I cannot answer that question."
            
            sentences = re.split(r'(?<=[.!?])\s+', response_text)
            response_text = sentences[0].strip() if sentences else response_text[:100]
            
            if len(response_text) < 2 or response_text.isdigit():
                response_text = "[EMPTY]"

            responses.append(
                {
                    "instruction": entry["instruction"],
                    "input": entry["input"],
                    "output": entry["output"],
                    "model_response": response_text,
                }
            )

        output_file = args.save_path
        if output_file.endswith(".pth"):
            output_file = output_file[:-4]
        output_file = output_file + "_responses.json"

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(responses, file, ensure_ascii=False, indent=2)

        print(f"[INFO] responses saved to: {output_file} (n={len(responses)})")
    ### END YOUR CODE ###


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, default="alpaca_data.json")
    parser.add_argument("--model_config", type=str, choices=["124M", "355M"], default="124M")
    parser.add_argument("--model_path", type=str, default="")
    parser.add_argument("--num_epochs", type=int, default=2)
    parser.add_argument("--save_path", type=str, default="sft_model.pth")
    parser.add_argument("--mask_instructions", type=int, choices=[0, 1], default=0)
    parser.add_argument("--generate_response", type=int, choices=[0, 1], default=0)
    args = parser.parse_args()
    main(args)