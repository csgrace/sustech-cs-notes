from tokenizers import Tokenizer

def count_total_tokens(tokenizer_path, text_path):
    print(f"Loading tokenizer from {tokenizer_path}...")
    tokenizer = Tokenizer.from_file(tokenizer_path)
    
    total_tokens = 0
    line_count = 0
    
    print(f"Counting tokens in {text_path} (this might take a minute)...")
    # 我们逐行读取文件并计算，防止文件太大把内存撑爆
    with open(text_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                # 对每一行进行分词，并把这行的 token 数量加到总数里
                encoded = tokenizer.encode(line)
                total_tokens += len(encoded.ids)
            
            line_count += 1
            if line_count % 100000 == 0:
                print(f"Processed {line_count} lines...")

    print("="*40)
    print(f"Done! Total tokens in the dataset: {total_tokens}")
    print("="*40)

if __name__ == "__main__":
    tokenizer_file = "wikizh_tokenizer_whitespace.json"
    text_file = "wikizh.txt"
    count_total_tokens(tokenizer_file, text_file)