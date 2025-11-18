import requests
from bs4 import BeautifulSoup
import re

url = 'https://news.cgtn.com/news/2025-09-16/Wang-Yi-calls-for-continued-development-of-China-Poland-partnership-1GHj5DZrXiw/p.html'

# 获取网页内容
print(f"正在访问网页: {url}")
response = requests.get(url)

if response.status_code == 200:
    print(f"成功获取网页内容，状态码: {response.status_code}")
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 打印网页的基本信息
    title = soup.title.string if soup.title else '无标题'
    print(f"\n网页标题: {title}")
    
    # 1. 查看所有可能的内容容器
    print("\n===== 详细分析网页结构 =====")
    
    # 查找所有包含大量段落的div元素
    print("\n1. 查找包含大量段落的元素：")
    all_divs = soup.find_all('div')
    content_candidates = []
    
    for i, div in enumerate(all_divs):
        paras = div.find_all('p')
        if len(paras) > 5:  # 至少包含5个段落的元素
            classes = div.get('class', '无')
            div_id = div.get('id', '无')
            content_candidates.append((i, div, len(paras), classes, div_id))
    
    # 按段落数量排序
    content_candidates.sort(key=lambda x: x[2], reverse=True)
    
    # 打印前3个候选容器
    for i, (index, div, para_count, classes, div_id) in enumerate(content_candidates[:3]):
        print(f"  候选容器 {i+1}: div[{index}], 段落数: {para_count}, ID: {div_id}, 类: {classes}")
    
    # 2. 检查元数据信息
    print("\n2. 查看网页元数据：")
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    if meta_desc:
        print(f"  页面描述: {meta_desc.get('content', '')[:150]}...")
    
    # 3. 直接查找所有段落并分析
    print("\n3. 分析所有段落内容：")
    all_paragraphs = soup.find_all('p')
    print(f"  页面中找到 {len(all_paragraphs)} 个段落标签")
    
    # 分类段落
    long_paras = []  # 长段落，可能是正文
    short_paras = []  # 短段落，可能是导航或其他辅助文本
    
    for i, p in enumerate(all_paragraphs):
        text = p.get_text().strip()
        if len(text) > 50:  # 长度超过50个字符的段落
            long_paras.append((i, text))
        else:
            short_paras.append((i, text))
    
    print(f"  长段落 (>{50}字符): {len(long_paras)}")
    print(f"  短段落 (<={50}字符): {len(short_paras)}")
    
    # 显示前几个长段落
    print("\n  前几个长段落内容：")
    for i, (para_num, text) in enumerate(long_paras[:3]):
        print(f"    段落 {para_num}: {text[:120]}...")
    
    # 4. 分析图片与段落的关系
    print("\n4. 分析图片位置：")
    images = soup.find_all('img')
    print(f"  页面中找到 {len(images)} 张图片")
    
    # 查看图片周围是否有段落
    for i, img in enumerate(images[:3]):
        # 查找图片的兄弟元素中的段落
        next_p = img.find_next_sibling('p')
        prev_p = img.find_previous_sibling('p')
        
        print(f"  图片 {i+1}:")
        if next_p:
            next_text = next_p.get_text().strip()[:60] + ("..." if len(next_p.get_text().strip()) > 60 else "")
            print(f"    后面有段落: {next_text}")
        if prev_p:
            prev_text = prev_p.get_text().strip()[:60] + ("..." if len(prev_p.get_text().strip()) > 60 else "")
            print(f"    前面有段落: {prev_text}")
    
    # 5. 模拟爬虫的内容提取逻辑
    print("\n===== 模拟爬虫实际的内容提取过程 =====")
    
    # 直接使用爬虫中的方法提取内容
    content_blocks = []
    
    # 尝试多种选择器
    selectors = [
        'article',
        'div.article-content',
        'div.content',
        'div.main-content',
        'div.article-body',
        'div.story-content',
        'div[id*="content"]',
        'div[class*="article"]',
        'main'
    ]
    
    for selector in selectors:
        elements = soup.select(selector)
        for element in elements:
            paragraphs = element.find_all('p')
            if paragraphs:
                content_blocks.append((selector, element, paragraphs))
    
    # 如果没有找到，尝试提取所有长段落
    if not content_blocks:
        print("  没有找到特定的内容容器，尝试提取所有长段落...")
        content_blocks.append(("all_long_paragraphs", None, [p[1] for p in long_paras]))
    
    # 显示提取结果
    if content_blocks:
        print(f"  找到 {len(content_blocks)} 个可能的内容来源")
        
        # 分析第一个来源（通常是主要内容）
        selector_used, element, paragraphs = content_blocks[0]
        print(f"  使用的选择器: {selector_used}")
        
        # 模拟爬虫的过滤逻辑
        keywords = ['cookie', 'privacy', 'download', 'app', 'language', 'disinformation', 
                   'hotline', 'statement', 'terms', 'use', 'explore more', 'share']
        
        def is_likely_garbage(text):
            if not text:
                return True
            if re.search(r'[\x00-\x1f\x7f-\x9f]', text):
                return True
            total_chars = len(text)
            if total_chars == 0:
                return True
            ascii_chars = sum(1 for c in text if (32 <= ord(c) <= 126))
            chinese_chars = sum(1 for c in text if (0x4e00 <= ord(c) <= 0x9fff))
            if (ascii_chars + chinese_chars) / total_chars < 0.7:
                return True
            non_recognizable = re.findall(r'[^a-zA-Z0-9\x4e00-\x9fff\s,.!?\-:;\'"()]+', text)
            for seq in non_recognizable:
                if len(seq) > 3:
                    return True
            if re.search(r'\d{5,}', text) and re.search(r'[\x80-\xff]{3,}', text):
                return True
            return False
        
        # 应用过滤
        filtered_content = []
        skipped_count = 0
        
        for para in paragraphs:
            if isinstance(para, str):
                text = para.strip()
            else:
                text = para.get_text().strip()
                
            # 检查过滤条件
            if not text or len(text) <= 10:
                skipped_count += 1
                continue
            
            # 检查关键词
            contains_keyword = False
            for keyword in keywords:
                if keyword in text.lower():
                    contains_keyword = True
                    break
            if contains_keyword:
                skipped_count += 1
                continue
            
            # 检查乱码
            if is_likely_garbage(text):
                skipped_count += 1
                continue
            
            filtered_content.append(text)
        
        print(f"  过滤后保留 {len(filtered_content)} 个段落")
        print(f"  跳过 {skipped_count} 个段落")
        
        # 显示最终提取的部分内容
        if filtered_content:
            print("\n  最终提取的部分内容：")
            for i, text in enumerate(filtered_content[:3]):
                print(f"    {i+1}. {text[:100]}...")
    else:
        print("  未能提取到任何内容")
else:
    print(f"无法访问网页，状态码: {response.status_code}")