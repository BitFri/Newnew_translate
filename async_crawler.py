import asyncio
import aiohttp
import random
from datetime import datetime, timedelta
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import re
import hashlib
import xml.etree.ElementTree as ET
import os
import logging

# 导入日志系统和缓存管理器
from logger import info, warning, error
from config import config_manager
from cache_manager import cache_manager
from base_crawler import BaseCGTNNewsCrawler


class AsyncCGTNNewsCrawler(BaseCGTNNewsCrawler):
    """
    异步CGTN新闻爬虫类，继承自BaseCGTNNewsCrawler
    
    使用异步IO提高爬取效率，支持：
    - 异步HTTP请求（aiohttp）
    - 并行爬取多个页面
    - 请求重试机制
    - 缓存支持
    - 异步网站地图解析
    - 异步新闻内容提取
    """
    
    def __init__(self):
        """初始化异步爬虫
        
        调用父类初始化方法，并设置异步相关的配置
        """
        # 调用父类初始化方法
        super().__init__()
        # 记录当前目录
        self.current_dir = os.path.dirname(os.path.abspath(__file__))
        
    def get_headers(self):
        """
        生成随机请求头
        
        Returns:
            dict: 包含随机User-Agent的请求头字典
        """
        # 调用父类方法获取请求头
        return super().get_random_headers()
    
    async def fetch_url(self, url, cache_key=None, retries=None):
        """
        异步获取URL内容，支持重试和缓存
        
        Args:
            url (str): 要请求的URL
            cache_key (str, optional): 缓存键，如果提供则使用缓存
            retries (int, optional): 重试次数，默认使用配置值
            
        Returns:
            str: URL的响应内容，如果失败则返回None
        """
        # 设置默认重试次数
        if retries is None:
            retries = self.max_retries
        
        # 尝试从缓存获取
        if cache_key:
            cached_content = cache_manager.get(cache_key)
            if cached_content is not None:
                info(f"从缓存获取了 {url} 的内容")
                return cached_content
        
        # 使用异步会话请求URL
        async with aiohttp.ClientSession() as session:
            for attempt in range(retries + 1):
                try:
                    headers = self.get_headers()
                    info(f"尝试获取 {url} (第{attempt + 1}/{retries + 1}次)")
                    
                    # 发送异步请求
                    async with session.get(url, headers=headers, timeout=self.request_timeout) as response:
                        if response.status == 200:
                            content = await response.text()
                            
                            # 保存到缓存
                            if cache_key:
                                cache_manager.set(cache_key, content)
                            
                            return content
                        else:
                            warning(f"请求 {url} 失败，状态码: {response.status}")
                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    warning(f"请求 {url} 出现异常: {e} (第{attempt + 1}/{retries + 1}次)")
                
                # 如果不是最后一次尝试，等待一段时间后重试
                if attempt < retries:
                    await asyncio.sleep(random.uniform(*self.sleep_range))
        
        error(f"尝试 {retries + 1} 次后，获取 {url} 仍然失败")
        return None
    
    async def fetch_sitemap(self):
        """
        异步获取网站地图
        
        Returns:
            str: 网站地图的XML内容，如果失败则返回None
        """
        sitemap_url = random.choice(self.sitemap_urls)
        return await self.fetch_url(sitemap_url, cache_key=f"sitemap_{datetime.now().strftime('%Y%m%d')}")
    
    async def fetch_homepage(self):
        """
        异步获取首页内容
        
        Returns:
            str: 首页的HTML内容，如果失败则返回None
        """
        return await self.fetch_url(self.base_url, cache_key=f"homepage_{datetime.now().strftime('%Y%m%d')}")
    
    async def extract_news_links_from_sitemap(self):
        """
        异步从网站地图提取新闻链接
        
        Returns:
            list: 提取的新闻链接列表
        """
        info("开始从网站地图提取新闻链接")
        sitemap_content = await self.fetch_sitemap()
        if not sitemap_content:
            return []
        
        links = self.extract_links_from_sitemap_content(sitemap_content)
        info(f"从网站地图提取了 {len(links)} 个链接")
        return links
    
    async def extract_news_links_from_homepage(self):
        """
        异步从首页提取新闻链接
        
        Returns:
            list: 提取的新闻链接列表
        """
        info("开始从首页提取新闻链接")
        homepage_content = await self.fetch_homepage()
        if not homepage_content:
            return []
        
        links = self.extract_news_links_from_homepage_content(homepage_content)
        info(f"从首页提取了 {len(links)} 个链接")
        return links
    
    async def extract_news_links(self):
        """
        异步提取所有新闻链接（网站地图和首页）
        
        Returns:
            list: 合并并处理后的新闻链接列表
        """
        info("开始提取所有新闻链接")
        
        # 并行获取网站地图和首页的链接
        sitemap_links_task = self.extract_news_links_from_sitemap()
        homepage_links_task = self.extract_news_links_from_homepage()
        
        # 等待两个任务完成
        sitemap_links, homepage_links = await asyncio.gather(sitemap_links_task, homepage_links_task)
        
        # 合并链接列表
        all_links = sitemap_links + homepage_links
        info(f"总共提取了 {len(all_links)} 个原始链接")
        
        # 过滤和准备链接
        filtered_links = self.filter_news_links(all_links)
        prepared_links = self.prepare_news_links(filtered_links)
        
        # 限制最大链接数量
        final_links = prepared_links[:self.max_links_to_check]
        info(f"最终选择了 {len(final_links)} 个链接进行爬取")
        
        return final_links
    
    def parse_date(self, date_str):
        """
        解析日期字符串为datetime对象
        
        Args:
            date_str (str): 日期字符串
            
        Returns:
            datetime: 解析后的日期对象，如果解析失败则返回None
        """
        # 调用父类的日期解析方法
        return super().parse_date(date_str)
    
    def is_likely_garbage(self, text):
        """
        判断文本是否可能是乱码
        
        Args:
            text (str): 要检测的文本
            
        Returns:
            bool: 如果文本很可能是乱码则返回True，否则返回False
        """
        # 调用父类的乱码检测方法
        return super().is_likely_garbage(text)
    
    async def extract_news_content(self, link):
        """
        异步提取单个新闻内容
        
        Args:
            link (str): 新闻链接
            
        Returns:
            tuple: (链接, 标题, 发布日期, 正文内容)，如果提取失败则返回(None, None, None, None)
        """
        try:
            # 生成缓存键
            cache_key = f"news_{hashlib.md5(link.encode('utf-8')).hexdigest()}"
            
            # 异步获取新闻页面内容
            html_content = await self.fetch_url(link, cache_key=cache_key)
            
            if not html_content:
                error(f"无法获取新闻页面: {link}")
                return None, None, None, None
            
            # 提取新闻内容
            title, publish_date, content = self.extract_news_content_from_html(html_content)
            
            # 检查新闻是否有效
            if self.is_valid_news(title, publish_date, content):
                info(f"成功提取新闻: {title}")
                return link, title, publish_date, content
            else:
                warning(f"新闻无效: {link} (标题: {title}, 日期: {publish_date}, 内容长度: {len(content) if content else 0})")
                return None, None, None, None
        except Exception as e:
            error(f"处理新闻 {link} 时出现异常: {e}")
            return None, None, None, None
    
    async def crawl(self):
        """
        主爬取方法，协调整个异步爬取流程
        
        Returns:
            list: 爬取的有效新闻列表，每个元素包含(链接, 标题, 发布日期, 正文内容)
        """
        info("开始异步爬取新闻")
        
        try:
            # 提取新闻链接
            news_links = await self.extract_news_links()
            
            if not news_links:
                info("没有找到新闻链接")
                return []
            
            # 创建任务列表
            tasks = [self.extract_news_content(link) for link in news_links]
            
            # 并行执行所有任务
            results = await asyncio.gather(*tasks)
            
            # 过滤掉无效结果
            valid_news = [result for result in results if all(result)]
            
            info(f"成功爬取了 {len(valid_news)} 条有效新闻")
            return valid_news
        except Exception as e:
            error(f"爬取过程中出现异常: {e}")
            return []