import requests
import os

print("Downloading GPT-2 tokenizer files directly from OpenAI...")

# 创建输出目录
output_dir = "./tiktoken_files"
os.makedirs(output_dir, exist_ok=True)

# 需要下载的两个文件
files_to_download = {
    "vocab.bpe": "https://openaipublic.blob.core.windows.net/gpt-2/encodings/main/vocab.bpe",
    "encoder.json": "https://openaipublic.blob.core.windows.net/gpt-2/encodings/main/encoder.json",
}

for filename, url in files_to_download.items():
    filepath = os.path.join(output_dir, filename)
    print(f"\n⬇️  Downloading {filename}...")
    print(f"   From: {url}")
    
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
        
        size = os.path.getsize(filepath)
        print(f"   ✅ Saved to: {filepath} ({size:,} bytes)")
    except Exception as e:
        print(f"   ❌ Error: {e}")

print(f"\n✅ All files ready in: {output_dir}")
print("Now upload these files to server at: ~/.cache/tiktoken/")