import random
import re
import hashlib
from datetime import datetime, timedelta
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET

# 导入日志系统和配置管理
from logger import info, warning, error
from config import config_manager


class BaseCGTNNewsCrawler:
    """
    CGTN新闻爬虫基础类，提供所有爬虫共享的核心功能
    
    主要功能：
    - 配置管理（从配置文件获取参数）
    - 随机请求头生成
    - 日期解析与范围检查
    - 网站地图解析
    - 新闻链接提取与过滤
    - 新闻内容提取
    - 乱码检测
    - 新闻有效性检查
    """
    
    def __init__(self):
        """初始化基础爬虫
        
        从配置管理器加载所有必要的配置参数
        """
        # 使用配置管理器获取爬虫配置
        self.base_url = config_manager.get('crawler.base_url')
        self.user_agents = config_manager.get('crawler.user_agents')
        self.sitemap_urls = config_manager.get('crawler.sitemap_urls')
        self.max_retries = config_manager.get('crawler.max_retries')
        self.request_timeout = config_manager.get('crawler.request_timeout')
        self.sleep_range = config_manager.get('crawler.sleep_range')
        self.max_links_to_check = config_manager.get('crawler.max_links_to_check')
        self.content_length_min = config_manager.get('crawler.content_length_min')
        
        # 计算日期范围的起始时间
        self.three_days_ago = datetime.now() - timedelta(days=config_manager.get('crawler.date_range_days'))
    
    def get_random_headers(self):
        """
        生成随机请求头，模拟不同浏览器访问
        
        Returns:
            dict: 包含随机User-Agent的请求头字典
        """
        # 从配置中获取基础请求头
        headers = config_manager.get('headers').copy()
        # 随机选择一个User-Agent
        headers['User-Agent'] = random.choice(self.user_agents)
        return headers
    
    def parse_date(self, date_str):
        """
        解析日期字符串为datetime对象
        
        Args:
            date_str (str): 日期字符串
            
        Returns:
            datetime: 解析后的日期对象，如果解析失败则返回None
        """
        # 支持的日期格式列表
        date_formats = [
            '%Y-%m-%dT%H:%M:%S.%fZ',  # ISO 8601格式
            '%Y-%m-%d %H:%M:%S',       # 普通格式
            '%Y-%m-%d',                # 仅日期格式
            '%b %d, %Y',               # 英文格式如"Oct 25, 2024"
            '%B %d, %Y'                # 完整英文月份如"October 25, 2024"
        ]
        
        if date_str:
            # 尝试用每种格式解析日期
            for fmt in date_formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
        
        return None
    
    def is_within_date_range(self, news_date):
        """
        检查新闻日期是否在指定的有效范围内
        
        Args:
            news_date (datetime): 新闻日期
            
        Returns:
            bool: 如果新闻日期在有效范围内则返回True，否则返回False
        """
        if news_date is None:
            return False
        return news_date >= self.three_days_ago
    
    def extract_links_from_sitemap_content(self, xml_content):
        """
        从网站地图XML内容中提取新闻链接
        
        Args:
            xml_content (str): 网站地图的XML内容
            
        Returns:
            list: 提取的新闻链接列表
        """
        if not xml_content:
            return []
        
        try:
            # 解析XML内容
            root = ET.fromstring(xml_content)
            # 定义命名空间
            namespaces = {
                'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9',
                'news': 'http://www.google.com/schemas/sitemap-news/0.9'
            }
            
            links = []
            # 查找所有URL元素
            for url_element in root.findall('ns:url', namespaces):
                loc = url_element.find('ns:loc', namespaces)
                if loc is not None and loc.text:
                    links.append(loc.text)
            
            return links
        except ET.ParseError as e:
            error(f"解析网站地图失败: {e}")
            return []
    
    def extract_news_links_from_homepage_content(self, homepage_content):
        """
        从首页HTML内容中提取新闻链接
        
        Args:
            homepage_content (str): 首页的HTML内容
            
        Returns:
            list: 提取的新闻链接列表
        """
        if not homepage_content:
            return []
        
        soup = BeautifulSoup(homepage_content, 'html.parser')
        links = []
        
        # 查找所有包含/news/的链接
        for a_tag in soup.find_all('a', href=True):
            href = a_tag.get('href')
            # 筛选符合条件的新闻链接
            if href and href.startswith('/news/') and len(href) > 6:
                full_url = urljoin(self.base_url, href)
                links.append(full_url)
        
        return links
    
    def is_likely_garbage(self, text):
        """
        改进的乱码检测函数，判断文本是否可能是乱码
        
        Args:
            text (str): 要检测的文本
            
        Returns:
            bool: 如果文本很可能是乱码则返回True，否则返回False
        """
        # 短文本忽略检测
        if len(text) < 10:
            return False
        
        # 检查文本是否包含有效的中文字符
        has_valid_chinese = any(0x4e00 <= ord(c) <= 0x9fff for c in text)
        
        # 检查非ASCII字符比例
        non_ascii_count = sum(1 for c in text if ord(c) > 127)
        non_ascii_ratio = non_ascii_count / len(text)
        
        # 如果非ASCII字符比例过高且没有有效中文字符，可能是乱码
        if non_ascii_ratio > 0.8 and not has_valid_chinese:
            return True
        
        # 检查连续特殊字符
        special_chars = re.findall(r'[^\w\s.,!?;:\-]+', text)
        if special_chars:
            longest_special = max(len(s) for s in special_chars)
            if longest_special > 10:
                return True
        
        return False
    
    def extract_news_content_from_html(self, html_content):
        """
        从HTML内容中提取新闻信息
        
        Args:
            html_content (str): 新闻页面的HTML内容
            
        Returns:
            tuple: (标题, 发布日期, 正文内容)，如果提取失败则返回(None, None, None)
        """
        if not html_content:
            return None, None, None
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 提取标题
        title = None
        # 尝试多种可能的标题选择器
        title_selectors = ['h1', 'h2', '.title', '.article-title', '[property="og:title"]', '[itemprop="headline"]']
        for selector in title_selectors:
            if selector.startswith('['):
                # 处理属性选择器
                attr_name, attr_value = selector[1:-1].split('=')
                title_tag = soup.find(attrs={attr_name: attr_value.strip('"')})
            else:
                # 处理标签选择器
                title_tag = soup.find(selector)
            
            if title_tag:
                title = title_tag.get_text().strip()
                if title:
                    break
        
        # 提取发布日期
        publish_date = None
        # 尝试多种可能的日期选择器
        date_selectors = ['time', '.date', '.publish-date', '[property="article:published_time"]', '[itemprop="datePublished"]']
        for selector in date_selectors:
            if selector.startswith('['):
                # 处理属性选择器
                attr_name, attr_value = selector[1:-1].split('=')
                date_tag = soup.find(attrs={attr_name: attr_value.strip('"')})
            else:
                # 处理标签选择器
                date_tag = soup.find(selector)
            
            if date_tag:
                # 从标签内容或属性中提取日期
                date_str = date_tag.get_text().strip()
                if not date_str and date_tag.has_attr('datetime'):
                    date_str = date_tag['datetime']
                if not date_str and date_tag.has_attr('content'):
                    date_str = date_tag['content']
                
                if date_str:
                    publish_date = self.parse_date(date_str)
                    if publish_date:
                        break
        
        # 提取正文内容
        content = []
        
        # 尝试多种可能的内容容器选择器
        content_selectors = ['.article-content', '.content', '.main-content', '.story-content', '.entry-content', '#main-content', '#article-body']
        
        for selector in content_selectors:
            content_container = soup.select_one(selector)
            if content_container:
                # 提取段落
                paragraphs = content_container.find_all('p')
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
                            if not self.is_likely_garbage(text):
                                content.append(text)
                info(f"从文章容器提取了{len(content)}个段落")
                break
        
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
                    if not self.is_likely_garbage(text):
                        content.append(text)
            info(f"从整个页面提取了{len(content)}个段落")
        
        # 如果还是没有提取到内容，尝试获取meta描述
        if not content:
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                content = [meta_desc['content'].strip()]
                info(f"从meta描述提取内容")
        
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
        info(f"提取的内容长度: {len(content_str)}字符")
        
        return title, publish_date, content_str
    
    def filter_news_links(self, links):
        """
        过滤不符合条件的新闻链接
        
        Args:
            links (list): 待过滤的新闻链接列表
            
        Returns:
            list: 过滤后的新闻链接列表
        """
        filtered_links = []
        
        for link in links:
            # 检查链接是否符合robots.txt规则和排除breakingnews
            if '.do' in link or 'contents.0.shareBody.shareUrl' in link or 'account.user.cgtn.com' in link or 'breakingnews' in link.lower():
                info(f"跳过不符合条件的链接: {link}")
                continue
            filtered_links.append(link)
        
        return filtered_links
    
    def prepare_news_links(self, links):
        """
        准备新闻链接列表，进行去重和随机排序
        
        Args:
            links (list): 原始新闻链接列表
            
        Returns:
            list: 处理后的新闻链接列表
        """
        # 去重
        unique_links = list(set(links))
        
        # 增强随机性 - 多次打乱链接顺序
        for _ in range(3):
            random.shuffle(unique_links)
            random.shuffle(unique_links)
        
        return unique_links
    
    def is_valid_news(self, title, publish_date, content):
        """
        检查新闻是否符合有效条件
        
        Args:
            title (str): 新闻标题
            publish_date (datetime): 新闻发布日期
            content (str): 新闻正文内容
            
        Returns:
            bool: 如果新闻有效则返回True，否则返回False
        """
        return (
            publish_date and 
            self.is_within_date_range(publish_date) and 
            title and 
            content and 
            len(content) >= self.content_length_min
        )