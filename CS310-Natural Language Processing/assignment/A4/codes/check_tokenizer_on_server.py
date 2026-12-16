import os
import sys

def check_tiktoken_cache():
    # tiktoken 默认缓存目录（Linux）
    cache_dir = os.path.expanduser("~/.cache/tiktoken")
    print(f"[tiktoken] expected cache dir: {cache_dir}")

    if not os.path.isdir(cache_dir):
        print("❌ cache dir not found. Create it with: mkdir -p ~/.cache/tiktoken")
        return False

    files = sorted(os.listdir(cache_dir))
    if not files:
        print("❌ cache dir is empty.")
        return False

    print("✅ cache dir exists. Files:")
    for f in files:
        p = os.path.join(cache_dir, f)
        if os.path.isfile(p):
            print(f"  - {f} ({os.path.getsize(p)} bytes)")
    return True

def try_load_tiktoken():
    print("\nTrying: import tiktoken; tiktoken.get_encoding('gpt2')")
    try:
        import tiktoken
        enc = tiktoken.get_encoding("gpt2")
        print("✅ tiktoken gpt2 encoding loaded.")
        # 简单编码/解码测试
        ids = enc.encode("Hello, world")
        txt = enc.decode(ids)
        print("Encode test:", ids[:10])
        print("Decode test:", txt)
        return True
    except Exception as e:
        print("❌ failed to load tiktoken encoding:", repr(e))
        return False

def check_hf_local_dir(local_dir="./gpt2_tokenizer"):
    print(f"\n[HF tokenizer] checking local dir: {local_dir}")
    if not os.path.isdir(local_dir):
        print("ℹ️ local tokenizer dir not found (this is OK if you use tiktoken).")
        return False

    needed = ["tokenizer.json"]
    # GPT2Tokenizer 常见组合：vocab.json + merges.txt 或 tokenizer.json（任选其一足够）
    # 你给的 tokenizer_config.json 只能算配置文件，不够。
    existing = set(os.listdir(local_dir))
    print("Files:", sorted(existing))

    ok = any(x in existing for x in needed) or (("vocab.json" in existing) and ("merges.txt" in existing))
    if ok:
        print("✅ local HF tokenizer files look OK.")
    else:
        print("❌ local HF tokenizer dir seems incomplete.")
        print("   Need either tokenizer.json OR (vocab.json + merges.txt).")
    return ok

if __name__ == "__main__":
    _ = check_tiktoken_cache()
    _ = check_hf_local_dir("./gpt2_tokenizer")
    ok = try_load_tiktoken()
    sys.exit(0 if ok else 1)