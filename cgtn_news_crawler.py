import requests
from bs4 import BeautifulSoup
import random
import time
import re
import hashlib
import xml.etree.ElementTree as ET
import os
from datetime import datetime, timedelta
from urllib.parse import urljoin

class CGTNNewsCrawler:
    def __init__(self):
        self.base_url = "https://www.cgtn.com"
        # 使用固定的User-Agent列表，避免fake_useragent的问题
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/89.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/91.0.864.59 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        ]
        self.session = requests.Session()
        # 3天前的日期
        self.three_days_ago = datetime.now() - timedelta(days=3)
        # 网站地图URL
        self.sitemap_urls = {
            'latest_news': 'https://www.cgtn.com/sitemap_latestnews.xml',
            'news': 'https://www.cgtn.com/sitemap_news.xml'
        }
        
    def get_headers(self):
        """生成随机请求头"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
    def fetch_url(self, url):
        """获取URL内容，包含重试机制"""
        max_retries = 3
        retries = 0
        
        while retries < max_retries:
            try:
                response = self.session.get(url, headers=self.get_headers(), timeout=10)
                response.raise_for_status()
                return response.text
            except requests.exceptions.RequestException as e:
                print(f"请求失败: {e}")
                retries += 1
                if retries < max_retries:
                    print(f"{retries}秒后重试...")
                    time.sleep(retries)
                else:
                    print("达到最大重试次数")
                    return None
    
    def parse_date(self, date_str):
        """解析日期字符串为datetime对象"""
        try:
            # 尝试不同的日期格式
            formats = [
                '%Y-%m-%d', 
                '%d %B %Y', 
                '%B %d, %Y',
                '%H:%M, %d-%b-%Y',  # 添加对 21:59, 15-Sep-2025 格式的支持
                '%H:%M, %d/%m/%Y',  # 添加对 21:59, 15/09/2025 格式的支持
                '%d-%b-%Y'          # 添加对 15-Sep-2025 格式的支持
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(date_str.strip(), fmt)
                except ValueError:
                    continue
            # 如果都不匹配，尝试从字符串中提取数字
            import re
            numbers = re.findall(r'\d+', date_str)
            if len(numbers) >= 3:
                # 尝试不同的年月日顺序组合
                try:
                    # 尝试年月日顺序
                    return datetime(int(numbers[0]), int(numbers[1]), int(numbers[2]))
                except:
                    try:
                        # 尝试日月年顺序
                        if len(numbers) >= 3 and int(numbers[0]) <= 31 and int(numbers[1]) <= 12:
                            return datetime(int(numbers[2]), int(numbers[1]), int(numbers[0]))
                    except:
                        pass
            return None
        except Exception as e:
            print(f"日期解析错误: {e}")
            return None
    
    def is_within_three_days(self, news_date):
        """检查新闻日期是否在最近3天内"""
        if news_date is None:
            return False
        return news_date >= self.three_days_ago
    
    def fetch_sitemap(self, sitemap_url):
        """获取网站地图内容"""
        print(f"正在获取网站地图: {sitemap_url}")
        xml_content = self.fetch_url(sitemap_url)
        if not xml_content:
            print("网站地图获取失败")
            return None
        
        try:
            root = ET.fromstring(xml_content)
            return root
        except ET.ParseError as e:
            print(f"解析网站地图失败: {e}")
            return None
            
    def extract_links_from_sitemap(self):
        """从网站地图中提取新闻链接"""
        # 优先使用最新新闻的网站地图
        sitemap_root = self.fetch_sitemap(self.sitemap_urls['latest_news'])
        
        # 如果最新新闻网站地图不可用，尝试使用普通新闻网站地图
        if not sitemap_root:
            print("尝试使用普通新闻网站地图...")
            sitemap_root = self.fetch_sitemap(self.sitemap_urls['news'])
            
        if not sitemap_root:
            print("所有网站地图均不可用，将使用传统方法获取链接")
            return self.extract_news_links_from_homepage()
        
        news_links = []
        # 命名空间处理
        namespaces = {
            'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9',
            'news': 'http://www.google.com/schemas/sitemap-news/0.9'
        }
        
        # 提取所有URL
        for url_elem in sitemap_root.findall('.//ns:url', namespaces):
            loc_elem = url_elem.find('ns:loc', namespaces)
            if loc_elem is not None:
                url = loc_elem.text
                # 过滤出新闻链接，并排除breakingnews类型的新闻
                if url and 'news' in url and '#' not in url and 'video' not in url.lower() and 'breakingnews' not in url.lower():
                    # 避免访问被robots.txt禁止的内容
                    if not ('.do' in url or 'contents.0.shareBody.shareUrl' in url or 'account.user.cgtn.com' in url):
                        news_links.append(url)
        
        # 如果通过网站地图获取的链接过少，回退到传统方法
        if len(news_links) < 5:
            print("从网站地图获取的链接过少，将补充使用传统方法")
            news_links.extend(self.extract_news_links_from_homepage())
        
        # 去重
        news_links = list(set(news_links))
        print(f"从网站地图获取了{len(news_links)}个新闻链接")
        return news_links
        
    def extract_news_links_from_homepage(self):
        """从首页提取新闻链接（作为备用方法）"""
        print("正在从首页获取新闻链接...")
        html_content = self.fetch_url(self.base_url)
        if not html_content:
            return []
        
        soup = BeautifulSoup(html_content, 'html.parser')
        news_links = []
        
        # 查找所有可能的新闻链接
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # 过滤出新闻链接，并排除breakingnews类型的新闻
            if href.startswith('/news/') or '/news/' in href:
                full_url = self.base_url + href if not href.startswith('http') else href
                # 确保链接有效且是文章页面，同时排除breakingnews
                if '#' not in full_url and 'video' not in full_url.lower() and 'breakingnews' not in full_url.lower():
                    # 避免访问被robots.txt禁止的内容
                    if not ('.do' in full_url or 'contents.0.shareBody.shareUrl' in full_url or 'account.user.cgtn.com' in full_url):
                        news_links.append(full_url)
        
        # 去重
        return list(set(news_links))
        
    def extract_news_links(self):
        """获取新闻链接的统一接口（优先使用网站地图）"""
        return self.extract_links_from_sitemap()
    
    def extract_news_content(self, url):
        """从新闻页面提取内容"""
        print(f"正在提取新闻内容: {url}")
        html_content = self.fetch_url(url)
        if not html_content:
            print(f"无法获取页面内容: {url}")
            return None, None, None
        
        soup = BeautifulSoup(html_content, 'html.parser')
        # 导入re模块用于乱码检测
        import re
        
        # 提取标题
        title = ""
        # 尝试h1标签
        title_tag = soup.find('h1')
        if title_tag:
            title = title_tag.get_text().strip()
        
        # 如果h1标签没有找到标题，尝试meta标签
        if not title:
            meta_title = soup.find('meta', attrs={'property': 'og:title'})
            if meta_title and meta_title.get('content'):
                title = meta_title['content'].strip()
                print(f"从meta标签提取标题: {title}")
        
        # 如果还是没有找到标题，尝试其他可能的标签
        if not title:
            title_tags = soup.find_all(['h2', 'h3', 'h4'], attrs={'class': lambda x: x and ('title' in x or 'headline' in x)})
            if title_tags:
                title = title_tags[0].get_text().strip()
                print(f"从其他标题标签提取标题: {title}")
        
        print(f"提取的标题: {title}")
        
        # 提取发布日期
        publish_date = None
        
        # 尝试不同的日期位置
        date_tags = soup.find_all(['time', 'span'], attrs={'class': lambda x: x and ('date' in x or 'time' in x)})
        for tag in date_tags:
            date_text = tag.get_text().strip()
            print(f"尝试解析日期: {date_text}")
            parsed_date = self.parse_date(date_text)
            if parsed_date:
                publish_date = parsed_date
                print(f"成功解析日期: {publish_date}")
                break
        
        # 如果没找到，尝试从meta标签中提取
        if not publish_date:
            meta_date = soup.find('meta', attrs={'property': 'article:published_time'})
            if meta_date and meta_date.get('content'):
                try:
                    print(f"尝试从meta标签解析日期: {meta_date['content']}")
                    # ISO格式的日期
                    publish_date = datetime.fromisoformat(meta_date['content'].replace('Z', '+00:00'))
                    print(f"成功从meta标签解析日期: {publish_date}")
                except Exception as e:
                    print(f"从meta标签解析日期失败: {e}")
        
        # 提取正文内容
        content = []
        
        # 增强的正文容器选择器逻辑
        article_body = None
        
        # 1. 首先尝试使用分析工具发现的特定容器（这些在我们的网页分析中被证明是有效的）
        specific_containers = [
            {'tag': 'div', 'class': 'g-layout'},
            {'tag': 'div', 'class': 'new-detailWrap-v3'},
            {'tag': 'div', 'class': 'cg-main-container'}
        ]
        
        for container in specific_containers:
            article_body = soup.find(container['tag'], class_=container['class'])
            if article_body:
                break
        
        # 2. 如果没有找到特定容器，尝试使用基本选择器
        if not article_body:
            basic_selectors = ['article', 'main']
            for selector in basic_selectors:
                article_body = soup.find(selector)
                if article_body:
                    break
        
        # 3. 如果没有找到，尝试使用类名查找
        if not article_body:
            class_selectors = ['article-content', 'content', 'main-content', 'article-body', 'story-content', 'article', 'detail']
            for class_name in class_selectors:
                article_body = soup.find('div', class_=lambda x: x and class_name in x)
                if article_body:
                    break
        
        # 4. 最后尝试使用ID包含content的div或整个body标签作为最后的备选
        if not article_body:
            article_body = soup.find('div', id=lambda x: x and 'content' in x.lower())
            if not article_body:
                # 最后的备选：使用整个body标签
                article_body = soup.body
        
        # 如果找到了容器，检查段落数量
        if article_body:
            para_count = len(article_body.find_all('p'))
            print(f"找到的文章容器包含{para_count}个段落")
        
        # 改进的乱码检测函数
        def is_likely_garbage(text):
            # 检查是否包含乱码特征
            if not text:
                return True
            
            # 过滤明显的乱码模式
            if re.search(r'[\x00-\x1f\x7f-\x9f]', text):  # 控制字符
                return True
            
            # 检查不可识别字符的比例
            total_chars = len(text)
            if total_chars == 0:
                return True
            
            # 统计ASCII字符（英文字母、数字、常见标点）
            ascii_chars = sum(1 for c in text if (32 <= ord(c) <= 126))
            # 统计中文字符
            chinese_chars = sum(1 for c in text if (0x4e00 <= ord(c) <= 0x9fff))
            
            # 如果可识别字符比例过低，认为是乱码
            if (ascii_chars + chinese_chars) / total_chars < 0.7:
                return True
            
            # 检查是否包含连续的非ASCII非中文字符
            non_recognizable = re.findall(r'[^a-zA-Z0-9\x4e00-\x9fff\s,.!?\-:;\'"()]+', text)
            for seq in non_recognizable:
                if len(seq) > 3:  # 连续3个以上不可识别字符
                    return True
            
            # 检查是否包含明显的垃圾文本模式（如连续数字+乱码）
            if re.search(r'\d{5,}', text) and re.search(r'[\x80-\xff]{3,}', text):
                return True
            
            return False
        
        if article_body:
            # 提取段落并过滤掉无关内容
            paragraphs = article_body.find_all('p')
            for p in paragraphs:
                text = p.get_text().strip()
                # 过滤掉包含特定关键词的无关内容
                # 但允许包含这些关键词的长段落（可能是文章的一部分）
                if text and len(text) > 10:
                    contains_keyword = any(keyword in text.lower() for keyword in 
                       ['cookie', 'privacy', 'download', 'app', 'language', 'disinformation', 
                        'hotline', 'statement', 'terms', 'use', 'explore more', 'share'])
                    
                    # 只有短段落才因为关键词被过滤
                    if not (len(text) < 100 and contains_keyword):
                        # 使用改进的乱码检测
                        if not is_likely_garbage(text):
                            content.append(text)
            print(f"从文章容器提取了{len(content)}个段落")
        
        # 如果上面的方法失败或提取的内容太少，尝试其他方法
        if not content or len(content) < 2:
            all_paragraphs = soup.find_all('p')
            for p in all_paragraphs:
                text = p.get_text().strip()
                # 过滤掉包含特定关键词的无关内容
                if text and len(text) > 10 and not any(keyword in text.lower() for keyword in 
                       ['cookie', 'privacy', 'download', 'app', 'language', 'disinformation', 
                        'hotline', 'statement', 'terms', 'use', 'explore more', 'share']):
                    # 使用改进的乱码检测
                    if not is_likely_garbage(text):
                        content.append(text)
            print(f"从整个页面提取了{len(content)}个段落")
        
        # 如果还是没有提取到内容，尝试获取meta描述
        if not content:
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                content = [meta_desc['content'].strip()]
                print(f"从meta描述提取内容")
        
        # 改进的内容清理逻辑，更保留更多有意义的内容
        cleaned_content = []
        seen_paragraphs = set()
        
        # 定义需要过滤掉的cookie通知语句
        cookie_notice = "By continuing to browse our site you agree to our use of cookies, revised Privacy Policy and Terms of Use. You can change your cookie settings through your browser."
        
        for para in content:
            # 过滤掉过短且可能是垃圾的段落
            if len(para) < 5 and len(cleaned_content) > 0:
                continue
            
            # 移除cookie通知语句
            if cookie_notice in para:
                para = para.replace(cookie_notice, '').strip()
                # 如果替换后段落为空，则跳过
                if not para:
                    continue
            
            # 移除多余的空格和换行符
            para = ' '.join(para.split())
            
            # 使用段落的哈希值而不是全文比较，避免过度去重
            para_hash = hashlib.md5(para.encode('utf-8')).hexdigest()
            if para_hash not in seen_paragraphs:
                seen_paragraphs.add(para_hash)
                cleaned_content.append(para)
        
        content_str = '\n'.join(cleaned_content)
        print(f"提取的内容长度: {len(content_str)}字符")
        
        return title, publish_date, content_str
    
    def crawl(self):
        """执行爬虫主程序 - 轻量、快速、高随机性版本"""
        print("开始从CGTN网站抓取适合翻译练习的新闻...")
        print(f"查找{self.three_days_ago.strftime('%Y-%m-%d')}以来的新闻")
        
        try:
            # 获取新闻链接（优先使用网站地图）
            news_links = self.extract_news_links()
            print(f"找到{len(news_links)}个潜在的新闻链接")
            
            if not news_links:
                print("未找到任何新闻链接")
                return None
            
            # 增强随机性 - 多次打乱链接顺序
            for _ in range(3):
                random.shuffle(news_links)
                random.shuffle(news_links)
            
            # 快速筛选 - 只检查前50个链接，提高效率
            max_links_to_check = 50
            for i, link in enumerate(news_links[:max_links_to_check]):
                # 检查链接是否符合robots.txt规则和排除breakingnews
                if '.do' in link or 'contents.0.shareBody.shareUrl' in link or 'account.user.cgtn.com' in link or 'breakingnews' in link.lower():
                    print(f"跳过不符合条件的链接: {link}")
                    continue
                
                print(f"处理第{i+1}/{max_links_to_check}个链接")
                
                title, publish_date, content = self.extract_news_content(link)
                
                # 调试信息
                print(f"\n调试信息:\n标题: {title}\n日期: {publish_date}\n内容长度: {len(content) if content else 0}字符")
                if publish_date:
                    print(f"是否在3天内: {self.is_within_three_days(publish_date)}")
                
                # 严格的内容筛选条件：日期在3天内、有标题、内容足够长（至少500字符）
                if publish_date and self.is_within_three_days(publish_date) and title and content and len(content) >= 500:
                    print(f"找到符合条件的新闻: {title}")
                    return {
                        'title': title,
                        'date': publish_date,
                        'url': link,
                        'content': content
                    }
                
                # 减少延迟时间，提高抓取速度
                time.sleep(random.uniform(0.5, 1.5))
            
            print("未找到最近3天的新闻")
            return None
        except Exception as e:
            print(f"爬虫执行过程中发生错误: {e}")
            # 在发生错误时，尝试回退到使用首页链接的方法
            print("尝试使用备用方法获取新闻...")
            try:
                # 直接使用首页链接方法
                news_links = self.extract_news_links_from_homepage()
                for link in news_links:
                    title, publish_date, content = self.extract_news_content(link)
                    if publish_date and self.is_within_three_days(publish_date) and title and content:
                        return {
                            'title': title,
                            'date': publish_date,
                            'url': link,
                            'content': content
                        }
            except:
                print("备用方法也失败了")
            return None

def write_news_to_md(news):
    """将新闻内容写入markdown文件"""
    if not news:
        return False
    
    try:
        # 生成安全的文件名（基于标题和日期）
        title_for_filename = news['title'].replace(' ', '_')[:50]
        # 移除非字母数字字符
        import re
        title_for_filename = re.sub(r'[^a-zA-Z0-9_]', '', title_for_filename)
        
        date_str = news['date'].strftime('%Y-%m-%d')
        filename = f"{date_str}_{title_for_filename}.md"
        
        # 创建输出目录（如果不存在）
        output_dir = "output_news_translation"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"创建输出目录: {output_dir}")
        
        # 完整文件路径
        full_path = os.path.join(output_dir, filename)
        
        # 写入markdown内容，确保使用正确的编码，并添加翻译练习提示
        with open(full_path, 'w', encoding='utf-8-sig') as f:
            f.write(f"# {news['title']}\n\n")
            f.write(f"**发布日期:** {date_str}\n\n")
            f.write(f"**原文链接:** [{news['url']}]({news['url']})\n\n")
            f.write("## 适合翻译练习的内容\n\n")
            f.write("---\n\n")
            f.write("### 英文原文\n\n")
            f.write(news['content'])
            f.write("\n\n")
            f.write("---\n\n")
            f.write("### 中文翻译（请在此处输入你的翻译）\n\n")
            f.write("\n[你的翻译内容]\n")
            f.write("\n\n")
            f.write("---\n\n")
            f.write("### AI批改提示\n\n")
            f.write("请帮我详细分析这段翻译练习：\n1. 指出其中的生词、难词并提供精准释义\n2. 标记翻译中不通顺、不符合中文表达习惯或与原文意思有偏差的地方，并给出优化建议\n3. 提取原文中的精彩表达（如地道短语、固定搭配、修辞手法等），并提供对应的中文翻译和词汇对比分析\n4. 总结翻译过程中需要注意的语言点和提升方向。\n")
        
        print(f"适合翻译练习的新闻已保存至: {full_path}")
        return True
    except Exception as e:
        print(f"写入文件时发生错误: {e}")
        return False

if __name__ == "__main__":
    crawler = CGTNNewsCrawler()
    news = crawler.crawl()
    
    if news:
        write_news_to_md(news)
    else:
        print("未能获取到符合条件的新闻")