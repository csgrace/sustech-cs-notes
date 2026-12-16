import os
import json
import glob


def extract_and_concat(input_dir, output_file):
    print(f"Reading from {input_dir}...")
    # 找到所有文件夹下的所有文件 (例如 AA/wiki_00, AB/wiki_01 等)
    file_paths = glob.glob(os.path.join(input_dir, '**/*'), recursive=True)
    file_paths = [f for f in file_paths if os.path.isfile(f)]

    total_files = len(file_paths)
    print(f"Found {total_files} files.")

    with open(output_file, 'w', encoding='utf-8') as f_out:
        for idx, file_path in enumerate(file_paths):
            with open(file_path, 'r', encoding='utf-8') as f_in:
                for line in f_in:
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        title = data.get('title', '')
                        text = data.get('text', '')
                        # 拼接 title 和 text
                        combined_text = f"{title}\n{text}\n\n"
                        f_out.write(combined_text)
                    except json.JSONDecodeError:
                        continue
            if (idx + 1) % 100 == 0:
                print(f"Processed {idx + 1}/{total_files} files...")

    print(f"Extraction complete. Data saved to {output_file}")


if __name__ == "__main__":
    # 假设你解压后的数据在 data/ 目录下
    input_directory = "data/"
    output_filename = "wikizh.txt"
    extract_and_concat(input_directory, output_filename)