import sys
import os
import re
from PyQt5.QtCore import QThread, pyqtSignal

# 导入现有的爬虫功能
from cgtn_news_crawler import CGTNNewsCrawler, write_news_to_md

class CrawlerThread(QThread):
    """
    爬虫线程类，用于在后台执行新闻爬取任务
    """
    update_signal = pyqtSignal(str)
    complete_signal = pyqtSignal(bool, str)
    progress_signal = pyqtSignal(int)
    
    def __init__(self):
        """
        初始化爬虫线程
        """
        super().__init__()
        self.stopped = False
    
    def run(self):
        """
        执行爬虫任务
        """
        try:
            self.update_signal.emit("开始从CGTN网站抓取新闻...")
            self.progress_signal.emit(10)
            
            crawler = CGTNNewsCrawler()
            self.update_signal.emit("正在获取新闻链接...")
            self.progress_signal.emit(30)
            
            news = crawler.crawl()
            self.progress_signal.emit(70)
            
            if news:
                self.update_signal.emit(f"找到新闻: {news['title']}")
                if write_news_to_md(news):
                    # 获取输出文件路径
                    from config import config_manager
                    output_dir = config_manager.get('output.directory')
                    file_name = f"{news['date'].strftime('%Y-%m-%d')}_{re.sub(r'[^a-zA-Z0-9_]', '', news['title'].replace(' ', '_')[:50])}.md"
                    output_path = os.path.join(output_dir, file_name)
                    self.complete_signal.emit(True, output_path)
                else:
                    self.complete_signal.emit(False, "写入文件失败")
            else:
                self.complete_signal.emit(False, "未找到符合条件的新闻")
                
        except Exception as e:
            self.complete_signal.emit(False, f"爬虫执行出错: {str(e)}")
        finally:
            self.progress_signal.emit(100)
    
    def stop(self):
        """
        停止爬虫任务
        """
        self.stopped = True
