import argparse
import os
from tokenizers import Tokenizer
import numpy as np

def stream_preprocess_to_bin(data_path, tokenizer_path, output_bin_path, chunk_size=10000):
    """
    流式预处理：逐块读取文本，逐块 tokenize，逐块写入二进制文件
    不会一次性加载整个文件到内存
    """
    print(f"Loading tokenizer from: {tokenizer_path}")
    tokenizer = Tokenizer.from_file(tokenizer_path)
    
    print(f"Processing data from: {data_path}")
    
    # 打开输出文件，二进制写入模式
    with open(output_bin_path, 'wb') as f_out:
        total_tokens = 0
        
        # 流式读取文本文件
        if os.path.isfile(data_path):
            files = [data_path]
        else:
            files = [os.path.join(data_path, f) for f in os.listdir(data_path) if f.endswith('.txt')]
        
        for file_idx, file_path in enumerate(files):
            print(f"Processing file {file_idx+1}/{len(files)}: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f_in:
                buffer = ""
                chunk_counter = 0
                
                for line in f_in:
                    buffer += line
                    
                    # 每积累一定数量的字符，就进行一次 tokenize
                    if len(buffer) >= chunk_size:
                        # Tokenize 当前 buffer
                        encoding = tokenizer.encode(buffer)
                        token_ids = np.array(encoding.ids, dtype=np.int32)
                        
                        # 写入文件
                        token_ids.tofile(f_out)
                        total_tokens += len(token_ids)
                        
                        # 清空 buffer，但保留可能的不完整内容
                        buffer = ""
                        chunk_counter += 1
                        
                        if chunk_counter % 10 == 0:
                            print(f"  Processed {chunk_counter} chunks, total tokens: {total_tokens:,}")
                
                # 处理剩余的 buffer
                if buffer:
                    encoding = tokenizer.encode(buffer)
                    token_ids = np.array(encoding.ids, dtype=np.int32)
                    token_ids.tofile(f_out)
                    total_tokens += len(token_ids)
            
            print(f"  File completed. Total tokens so far: {total_tokens:,}")
        
        # 在最后添加 <|endoftext|> token
        print("Adding <|endoftext|> tokens...")
        eot_ids = tokenizer.encode("<|endoftext|>").ids
        eot_array = np.array(eot_ids, dtype=np.int32)
        eot_array.tofile(f_out)
        total_tokens += len(eot_array)
        
        # 每隔一定数量 token 添加一个 eot（可选，用于分隔文档）
        # 这里简单地在末尾加一个
    
    print(f"\n✅ Done!")
    print(f"Total tokens saved: {total_tokens:,}")
    print(f"Output file: {output_bin_path}")
    print(f"File size: {os.path.getsize(output_bin_path) / 1e9:.2f} GB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_file", required=True, help="Path to text file or directory")
    parser.add_argument("--tokenizer", required=True, help="Path to tokenizer JSON")
    parser.add_argument("--output_bin", required=True, help="Output .bin file path")
    parser.add_argument("--chunk_size", type=int, default=50000, 
                        help="Chunk size in characters before tokenizing")
    args = parser.parse_args()
    
    stream_preprocess_to_bin(
        args.data_file, 
        args.tokenizer, 
        args.output_bin, 
        args.chunk_size
    )