import sys
import os
import glob
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, 
    QListWidgetItem, QProgressBar, QMessageBox
)
from PyQt5.QtCore import Qt

# 导入爬虫线程
from workers.crawler_worker import CrawlerThread

class HomePage(QWidget):
    """
    首页组件类
    包含新闻抓取、文件列表显示等功能
    """
    def __init__(self, parent=None):
        """
        初始化首页组件
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        layout = QVBoxLayout(self)
        
        # 顶部按钮区域
        top_layout = QHBoxLayout()
        
        self.crawl_button = QPushButton("抓取新闻")
        self.crawl_button.setFixedHeight(40)
        self.crawl_button.clicked.connect(self.start_crawling)
        
        self.refresh_button = QPushButton("刷新列表")
        self.refresh_button.setFixedHeight(40)
        self.refresh_button.clicked.connect(self.refresh_file_list)
        
        top_layout.addWidget(self.crawl_button)
        top_layout.addWidget(self.refresh_button)
        
        # 进度条和状态标签
        self.status_label = QLabel("就绪")
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        # 文件列表
        self.file_list = QListWidget()
        self.file_list.setAlternatingRowColors(True)
        self.file_list.doubleClicked.connect(self.open_file)
        
        # 将组件添加到主布局
        layout.addLayout(top_layout)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.file_list)
        
        # 初始加载文件列表
        self.refresh_file_list()
    
    def refresh_file_list(self):
        """
        刷新文件列表
        """
        self.file_list.clear()
        output_dir = self.parent.config.output_dir
        
        if not os.path.exists(output_dir):
            QMessageBox.information(self, "提示", "输出目录不存在，请先配置")
            return
        
        files = glob.glob(os.path.join(output_dir, '*.md'))
        files.sort(key=os.path.getmtime, reverse=True)
        
        for file_path in files:
            filename = os.path.basename(file_path)
            # 提取日期和标题信息
            try:
                date_str = filename[:10]
                title = filename[11:].replace('_', ' ').rsplit('.', 1)[0]
                item_text = f"[{date_str}] {title}"
            except:
                item_text = filename
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, file_path)
            self.file_list.addItem(item)
    
    def start_crawling(self):
        """
        开始抓取新闻
        """
        self.crawl_button.setEnabled(False)
        self.status_label.setText("开始抓取...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        self.crawler_thread = CrawlerThread()
        self.crawler_thread.update_signal.connect(self.update_status)
        self.crawler_thread.complete_signal.connect(self.crawling_completed)
        self.crawler_thread.progress_signal.connect(self.update_progress)
        self.crawler_thread.start()
    
    def update_status(self, message):
        """
        更新状态标签
        
        Args:
            message: 状态消息
        """
        self.status_label.setText(message)
    
    def update_progress(self, value):
        """
        更新进度条
        
        Args:
            value: 进度值 (0-100)
        """
        self.progress_bar.setValue(value)
    
    def crawling_completed(self, success, message):
        """
        抓取完成处理
        
        Args:
            success: 是否成功
            message: 结果消息
        """
        if success:
            self.status_label.setText("抓取成功")
            self.refresh_file_list()
        else:
            self.status_label.setText(f"抓取失败: {message}")
        
        self.crawl_button.setEnabled(True)
        
    def open_file(self):
        """
        打开选中的文件
        """
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            return
        
        file_path = selected_items[0].data(Qt.UserRole)
        self.parent.switch_to_edit_page(file_path)
