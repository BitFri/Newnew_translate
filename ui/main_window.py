import sys
import os
import glob
import json
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QTextEdit, QFileDialog,
    QLineEdit, QGroupBox, QFormLayout, QComboBox, QMessageBox, QSplitter,
    QProgressBar, QAction, QMenuBar, QStatusBar, QTreeWidget, QTreeWidgetItem
)
from PyQt5.QtCore import Qt, QSettings
from PyQt5.QtGui import QFont, QIcon, QColor, QTextCursor

# 导入配置管理
from config import config_manager

# 导入分离的线程模块
from workers.crawler_worker import CrawlerThread
from workers.ai_worker import AIAnalysisThread

class TranslationMainWindow(QMainWindow):
    """
    翻译应用主窗口类
    """
    def __init__(self):
        """
        初始化主窗口
        """
        super().__init__()
        self.setWindowTitle("翻译练习助手")
        self.setGeometry(100, 100, 1200, 800)
        
        # 初始化配置
        self.config = AppConfig()
        
        # 创建界面组件
        self.init_ui()
        
        # 加载最近的文件
        self.load_recent_files()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        # 创建中央部件和标签页
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # 创建翻译标签页
        self.create_translation_tab()
        
        # 创建AI分析标签页
        self.create_ai_analysis_tab()
        
        # 创建文件管理标签页
        self.create_file_manager_tab()
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def create_translation_tab(self):
        """
        创建翻译标签页
        """
        translation_tab = QWidget()
        self.tab_widget.addTab(translation_tab, "翻译练习")
        
        # 创建布局
        layout = QHBoxLayout(translation_tab)
        
        # 左侧面板：原文
        left_panel = QGroupBox("原文")
        left_layout = QVBoxLayout(left_panel)
        
        self.original_text_edit = QTextEdit()
        self.original_text_edit.setFont(QFont("SimSun", 12))
        left_layout.addWidget(self.original_text_edit)
        
        # 右侧面板：翻译
        right_panel = QGroupBox("翻译")
        right_layout = QVBoxLayout(right_panel)
        
        self.translation_text_edit = QTextEdit()
        self.translation_text_edit.setFont(QFont("SimSun", 12))
        right_layout.addWidget(self.translation_text_edit)
        
        # 将面板添加到布局
        layout.addWidget(left_panel)
        layout.addWidget(right_panel)
    
    def create_ai_analysis_tab(self):
        """
        创建AI分析标签页
        """
        ai_tab = QWidget()
        self.tab_widget.addTab(ai_tab, "AI分析")
        
        # 创建布局
        layout = QVBoxLayout(ai_tab)
        
        # AI分析结果显示
        self.ai_analysis_text = QTextEdit()
        self.ai_analysis_text.setFont(QFont("SimSun", 12))
        self.ai_analysis_text.setReadOnly(True)
        layout.addWidget(self.ai_analysis_text)
        
        # 分析按钮
        analyze_btn = QPushButton("分析翻译")
        analyze_btn.clicked.connect(self.analyze_translation)
        layout.addWidget(analyze_btn)
    
    def create_file_manager_tab(self):
        """
        创建文件管理标签页
        """
        file_tab = QWidget()
        self.tab_widget.addTab(file_tab, "文件管理")
        
        # 创建布局
        layout = QHBoxLayout(file_tab)
        
        # 左侧：文件列表
        left_panel = QGroupBox("最近的文件")
        left_layout = QVBoxLayout(left_panel)
        
        self.file_list = QListWidget()
        self.file_list.itemDoubleClicked.connect(self.open_selected_file)
        left_layout.addWidget(self.file_list)
        
        # 文件操作按钮
        file_buttons_layout = QHBoxLayout()
        
        self.load_btn = QPushButton("加载文件")
        self.load_btn.clicked.connect(self.load_file)
        file_buttons_layout.addWidget(self.load_btn)
        
        self.delete_btn = QPushButton("删除文件")
        self.delete_btn.clicked.connect(self.delete_selected_file)
        file_buttons_layout.addWidget(self.delete_btn)
        
        left_layout.addLayout(file_buttons_layout)
        
        # 右侧：爬取新闻
        right_panel = QGroupBox("新闻爬取")
        right_layout = QVBoxLayout(right_panel)
        
        self.crawl_btn = QPushButton("爬取最新新闻")
        self.crawl_btn.clicked.connect(self.start_crawling)
        right_layout.addWidget(self.crawl_btn)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        right_layout.addWidget(self.progress_bar)
        
        # 爬取状态
        self.crawl_status = QLabel("就绪")
        right_layout.addWidget(self.crawl_status)
        
        # 将面板添加到布局
        layout.addWidget(left_panel)
        layout.addWidget(right_panel)
    
    def load_recent_files(self):
        """
        加载最近的文件列表
        """
        output_dir = config_manager.get('output.directory')
        file_extension = config_manager.get('output.file_extension')
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        files = glob.glob(os.path.join(output_dir, file_extension))
        files.sort(key=os.path.getctime, reverse=True)
        
        self.file_list.clear()
        for file_path in files:
            item = QListWidgetItem(os.path.basename(file_path))
            item.setData(Qt.UserRole, file_path)
            self.file_list.addItem(item)
    
    def open_selected_file(self, item):
        """
        打开选中的文件
        
        Args:
            item: 选中的列表项
        """
        file_path = item.data(Qt.UserRole)
        self.load_file_content(file_path)
    
    def load_file(self):
        """
        打开文件选择对话框加载文件
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", config_manager.get('output.directory'), "Markdown文件 (*.md)")
        if file_path:
            self.load_file_content(file_path)
    
    def load_file_content(self, file_path):
        """
        加载文件内容到翻译标签页
        
        Args:
            file_path: 文件路径
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 分割原文和翻译
            if "---翻译---" in content:
                original, translation = content.split("---翻译---", 1)
            elif "---Translation---" in content:
                original, translation = content.split("---Translation---", 1)
            else:
                original = content
                translation = ""
            
            self.original_text_edit.setPlainText(original.strip())
            self.translation_text_edit.setPlainText(translation.strip())
            self.status_bar.showMessage(f"已加载文件: {os.path.basename(file_path)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载文件失败: {str(e)}")
    
    def delete_selected_file(self):
        """
        删除选中的文件
        """
        selected_item = self.file_list.currentItem()
        if selected_item:
            file_path = selected_item.data(Qt.UserRole)
            reply = QMessageBox.question(
                self, "确认删除", f"确定要删除文件 '{os.path.basename(file_path)}' 吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                try:
                    os.remove(file_path)
                    self.file_list.takeItem(self.file_list.row(selected_item))
                    self.status_bar.showMessage(f"已删除文件: {os.path.basename(file_path)}")
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"删除文件失败: {str(e)}")
    
    def start_crawling(self):
        """
        开始爬取新闻
        """
        # 禁用爬取按钮
        self.crawl_btn.setEnabled(False)
        self.crawl_status.setText("正在爬取...")
        self.progress_bar.setValue(0)
        
        # 创建并启动爬虫线程
        self.crawler_thread = CrawlerThread()
        self.crawler_thread.update_signal.connect(self.update_crawl_status)
        self.crawler_thread.complete_signal.connect(self.crawling_completed)
        self.crawler_thread.progress_signal.connect(self.update_progress)
        self.crawler_thread.start()
    
    def update_crawl_status(self, message):
        """
        更新爬取状态
        
        Args:
            message: 状态消息
        """
        self.crawl_status.setText(message)
        self.status_bar.showMessage(message)
    
    def update_progress(self, value):
        """
        更新进度条
        
        Args:
            value: 进度值 (0-100)
        """
        self.progress_bar.setValue(value)
    
    def crawling_completed(self, success, message):
        """
        爬取完成处理
        
        Args:
            success: 是否成功
            message: 结果消息
        """
        if success:
            # 更新文件列表
            self.load_recent_files()
            QMessageBox.information(self, "成功", f"新闻爬取成功！\n文件已保存到: {message}")
            # 加载爬取的文件
            self.load_file_content(message)
        else:
            QMessageBox.warning(self, "失败", f"新闻爬取失败: {message}")
        
        # 恢复按钮状态
        self.crawl_btn.setEnabled(True)
        self.crawl_status.setText("就绪")
        self.progress_bar.setValue(100)
    
    def analyze_translation(self):
        """
        分析翻译
        """
        original_text = self.original_text_edit.toPlainText()
        translation_text = self.translation_text_edit.toPlainText()
        
        if not original_text:
            QMessageBox.warning(self, "警告", "请输入原文")
            return
        
        if not translation_text:
            QMessageBox.warning(self, "警告", "请输入翻译")
            return
        
        if not self.config.ai_api_key:
            QMessageBox.warning(self, "警告", "请先配置AI API密钥")
            return
        
        # 禁用分析按钮
        self.analyze_btn.setEnabled(False)
        self.ai_analysis_text.setText("正在分析...")
        
        # 创建并启动AI分析线程
        self.ai_thread = AIAnalysisThread(self.config, original_text, translation_text)
        self.ai_thread.update_signal.connect(self.update_ai_status)
        self.ai_thread.complete_signal.connect(self.ai_analysis_completed)
        self.ai_thread.start()
    
    def update_ai_status(self, message):
        """
        更新AI分析状态
        
        Args:
            message: 状态消息
        """
        self.status_bar.showMessage(message)
    
    def ai_analysis_completed(self, success, result, json_result="{}"):  # 添加JSON结果参数
        """
        AI分析完成处理
        
        Args:
            success: 是否成功
            result: 分析结果
            json_result: JSON分析结果（保留参数以匹配信号定义）
        """
        if success:
            self.ai_analysis_text.setPlainText(result)
            self.status_bar.showMessage("AI分析完成")
        else:
            self.ai_analysis_text.setPlainText(f"分析失败: {result}")
            self.status_bar.showMessage("AI分析失败")
        
        # 恢复按钮状态
        self.analyze_btn.setEnabled(True)

# 配置类，用于管理应用配置
class AppConfig:
    """
    应用配置类
    """
    def __init__(self):
        """
        初始化配置
        """
        self.settings = QSettings('TranslationApp', 'RobotBug')
        self.output_dir = self.settings.value('output_dir', config_manager.get('output.directory'))
        self.ai_api_key = self.settings.value('ai_api_key', config_manager.get('ai.api_key'))
        self.ai_api_url = self.settings.value('ai_api_url', config_manager.get('ai.api_url'))
        self.ai_model = self.settings.value('ai_model', config_manager.get('ai.model'))
        self.correction_prompt = self.settings.value('correction_prompt', config_manager.get('ai.correction_prompt'))
    
    def save(self):
        """
        保存配置
        """
        self.settings.setValue('output_dir', self.output_dir)
        self.settings.setValue('ai_api_key', self.ai_api_key)
        self.settings.setValue('ai_api_url', self.ai_api_url)
        self.settings.setValue('ai_model', self.ai_model)
        self.settings.setValue('correction_prompt', self.correction_prompt)
