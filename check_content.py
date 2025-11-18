import os
from glob import glob

def check_latest_file():
    dir_path = 'output_news_translation'
    files = glob(os.path.join(dir_path, '*.md'))
    
    if not files:
        print("没有找到markdown文件")
        return
        
    latest_file = max(files, key=os.path.getctime)
    print(f"最新文件: {latest_file}")
    
    with open(latest_file, 'r', encoding='utf-8') as f:
        content = f.read()
        print("\n文件内容:\n")
        print(content)

if __name__ == "__main__":
    check_latest_file()