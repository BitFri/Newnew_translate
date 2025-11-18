import os
import glob

# 找到output_news_translation目录下最新的文件
directory = 'output_news_translation'
files = glob.glob(os.path.join(directory, '*.md'))
if not files:
    print("没有找到生成的markdown文件")
    exit()

# 获取最新的文件
latest_file = max(files, key=os.path.getctime)
print(f"最新的文件: {latest_file}")
print("\n文件内容:\n" + "="*50)

# 读取并显示文件内容
with open(latest_file, 'r', encoding='utf-8') as f:
    content = f.read()
    print(content)
print("="*50)