import sys
import os
import glob
import json
import requests
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QTextEdit, QFileDialog,
    QLineEdit, QGroupBox, QFormLayout, QComboBox, QMessageBox, QSplitter,
    QProgressBar, QAction, QMenuBar, QStatusBar, QTreeWidget, QTreeWidgetItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSettings
from PyQt5.QtGui import QFont, QIcon, QColor, QTextCursor

# 导入现有的爬虫功能
from cgtn_news_crawler import CGTNNewsCrawler, write_news_to_md

# 配置类，用于管理应用配置
class AppConfig:
    def __init__(self):
        self.settings = QSettings('TranslationApp', 'RobotBug')
        self.output_dir = self.settings.value('output_dir', 'output_news_translation')
        self.ai_api_key = self.settings.value('ai_api_key', '')
        self.ai_api_url = self.settings.value('ai_api_url', 'https://api.deepseek.com/v1/chat/completions')
        self.ai_model = self.settings.value('ai_model', 'deepseek-chat')
        self.correction_prompt = self.settings.value('correction_prompt', "请帮我详细分析这段翻译练习：\n1. 指出其中的生词、难词并提供精准释义\n2. 标记翻译中不通顺、不符合中文表达习惯或与原文意思有偏差的地方，并给出优化建议\n3. 提取原文中的精彩表达（如地道短语、固定搭配、修辞手法等），并提供对应的中文翻译和词汇对比分析\n4. 总结翻译过程中需要注意的语言点和提升方向。")
    
    def save(self):
        self.settings.setValue('output_dir', self.output_dir)
        self.settings.setValue('ai_api_key', self.ai_api_key)
        self.settings.setValue('ai_api_url', self.ai_api_url)
        self.settings.setValue('ai_model', self.ai_model)
        self.settings.setValue('correction_prompt', self.correction_prompt)

# 爬虫线程类
class CrawlerThread(QThread):
    update_signal = pyqtSignal(str)
    complete_signal = pyqtSignal(bool, str)
    progress_signal = pyqtSignal(int)
    
    def __init__(self):
        super().__init__()
        self.stopped = False
    
    def run(self):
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
                    self.complete_signal.emit(True, os.path.join("output_news_translation", f"{news['date'].strftime('%Y-%m-%d')}_{re.sub(r'[^a-zA-Z0-9_]', '', news['title'].replace(' ', '_')[:50])}.md"))
                else:
                    self.complete_signal.emit(False, "写入文件失败")
            else:
                self.complete_signal.emit(False, "未找到符合条件的新闻")
                
        except Exception as e:
            self.complete_signal.emit(False, f"爬虫执行出错: {str(e)}")
        finally:
            self.progress_signal.emit(100)
    
    def stop(self):
        self.stopped = True

# AI分析线程类
class AIAnalysisThread(QThread):
    update_signal = pyqtSignal(str)
    complete_signal = pyqtSignal(bool, str)
    
    def __init__(self, config, original_text, translation_text):
        super().__init__()
        self.config = config
        self.original_text = original_text
        self.translation_text = translation_text
    
    def run(self):
        try:
            self.update_signal.emit("正在调用AI进行分析...")
            
            # 构建请求体
            messages = [
                {"role": "system", "content": "你是一个专业的中英文翻译老师和语言分析专家。"},
                {"role": "user", "content": f"原文: {self.original_text}\n\n翻译: {self.translation_text}\n\n{self.config.correction_prompt}"}
            ]
            
            # 发送请求
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.ai_api_key}"
            }
            
            # DeepSeek API的请求格式与OpenAI类似
            data = {
                "model": self.config.ai_model,
                "messages": messages,
                "max_tokens": 1500,
                "temperature": 0.7
            }
            
            response = requests.post(
                self.config.ai_api_url,
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                analysis = result['choices'][0]['message']['content']
                self.complete_signal.emit(True, analysis)
            else:
                self.complete_signal.emit(False, f"API请求失败: {response.status_code} - {response.text}")
                
        except Exception as e:
            self.complete_signal.emit(False, f"AI分析出错: {str(e)}")

# 首页组件
class HomePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
    
    def init_ui(self):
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
        self.status_label.setText(message)
    
    def update_progress(self, value):
        self.progress_bar.setValue(value)
    
    def crawling_completed(self, success, message):
        if success:
            self.status_label.setText("抓取成功")
            self.refresh_file_list()
        else:
            self.status_label.setText(f"抓取失败: {message}")
        
        self.crawl_button.setEnabled(True)
        
    def open_file(self):
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            return
        
        file_path = selected_items[0].data(Qt.UserRole)
        self.parent.switch_to_edit_page(file_path)

# 编辑页组件
class EditPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.current_file = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 顶部按钮区域
        top_layout = QHBoxLayout()
        
        self.save_button = QPushButton("保存")
        self.save_button.setFixedHeight(40)
        self.save_button.clicked.connect(self.save_file)
        
        self.analyze_button = QPushButton("AI分析")
        self.analyze_button.setFixedHeight(40)
        self.analyze_button.clicked.connect(self.analyze_with_ai)
        
        top_layout.addWidget(self.save_button)
        top_layout.addWidget(self.analyze_button)
        
        # 文本编辑区域
        self.text_edit = QTextEdit()
        self.text_edit.setAcceptRichText(False)
        self.text_edit.setFont(QFont("SimHei", 10))
        
        # 将组件添加到主布局
        layout.addLayout(top_layout)
        layout.addWidget(self.text_edit)
    
    def load_file(self, file_path):
        self.current_file = file_path
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.text_edit.setPlainText(content)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载文件失败: {str(e)}")
    
    def save_file(self):
        if not self.current_file:
            QMessageBox.warning(self, "错误", "没有打开的文件")
            return
        
        try:
            content = self.text_edit.toPlainText()
            with open(self.current_file, 'w', encoding='utf-8') as f:
                f.write(content)
            QMessageBox.information(self, "成功", "文件已保存")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存文件失败: {str(e)}")
    
    def analyze_with_ai(self):
        if not self.current_file:
            QMessageBox.warning(self, "错误", "没有打开的文件")
            return
        
        if not self.parent.config.ai_api_key:
            QMessageBox.warning(self, "错误", "请先在配置页设置AI API密钥")
            return
        
        # 保存当前文件
        self.save_file()
        
        # 提取原文和翻译内容
        content = self.text_edit.toPlainText()
        original_text = ""
        translation_text = ""
        
        # 尝试解析markdown结构
        sections = content.split('---')
        if len(sections) >= 3:
            # 假设第二个部分是英文原文
            original_section = sections[1]
            if '英文原文' in original_section:
                original_text = original_section.split('英文原文')[1].strip()
            
            # 假设第三个部分是中文翻译
            if len(sections) > 3:
                translation_section = sections[2]
                if '中文翻译' in translation_section:
                    translation_text = translation_section.split('中文翻译')[1].strip()
        
        if not original_text:
            QMessageBox.warning(self, "错误", "无法提取英文原文")
            return
        
        if not translation_text or "[你的翻译内容]" in translation_text:
            QMessageBox.warning(self, "错误", "请先完成中文翻译")
            return
        
        # 切换到分析页面并启动分析
        self.parent.switch_to_analysis_page(self.current_file, original_text, translation_text)

# 分析批改页组件
class AnalysisPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.current_file = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 顶部按钮区域
        top_layout = QHBoxLayout()
        
        self.back_button = QPushButton("返回编辑")
        self.back_button.setFixedHeight(40)
        self.back_button.clicked.connect(self.back_to_edit)
        
        self.new_analysis_button = QPushButton("重新分析")
        self.new_analysis_button.setFixedHeight(40)
        self.new_analysis_button.clicked.connect(self.re_analyze)
        
        top_layout.addWidget(self.back_button)
        top_layout.addWidget(self.new_analysis_button)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        
        # 分析结果显示区域
        self.analysis_result = QTextEdit()
        self.analysis_result.setReadOnly(True)
        self.analysis_result.setAcceptRichText(True)
        self.analysis_result.setFont(QFont("SimHei", 10))
        
        # 将组件添加到主布局
        layout.addLayout(top_layout)
        layout.addWidget(self.status_label)
        layout.addWidget(self.analysis_result)
    
    def start_analysis(self, file_path, original_text, translation_text):
        self.current_file = file_path
        self.original_text = original_text
        self.translation_text = translation_text
        
        self.status_label.setText("正在进行AI分析...")
        self.analysis_result.clear()
        
        # 启动AI分析线程
        self.ai_thread = AIAnalysisThread(self.parent.config, original_text, translation_text)
        self.ai_thread.update_signal.connect(self.update_status)
        self.ai_thread.complete_signal.connect(self.analysis_completed)
        self.ai_thread.start()
    
    def update_status(self, message):
        self.status_label.setText(message)
    
    def analysis_completed(self, success, result):
        if success:
            self.status_label.setText("分析完成")
            # 将markdown格式的分析结果转换为富文本显示
            self.analysis_result.setMarkdown(result)
        else:
            self.status_label.setText(f"分析失败: {result}")
            self.analysis_result.setPlainText(result)
    
    def back_to_edit(self):
        if self.current_file:
            self.parent.switch_to_edit_page(self.current_file)
    
    def re_analyze(self):
        if self.current_file and hasattr(self, 'original_text') and hasattr(self, 'translation_text'):
            self.start_analysis(self.current_file, self.original_text, self.translation_text)

# 配置页组件
class ConfigPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 创建配置组
        config_group = QGroupBox("应用配置")
        config_form = QFormLayout()
        
        # 输出目录配置
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setText(self.parent.config.output_dir)
        browse_button = QPushButton("浏览...")
        browse_button.clicked.connect(self.browse_output_dir)
        
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(self.output_dir_edit)
        dir_layout.addWidget(browse_button)
        
        config_form.addRow("输出目录:", dir_layout)
        
        # AI API配置
        self.ai_api_key_edit = QLineEdit()
        self.ai_api_key_edit.setText(self.parent.config.ai_api_key)
        self.ai_api_key_edit.setEchoMode(QLineEdit.Password)
        
        self.ai_api_url_edit = QLineEdit()
        self.ai_api_url_edit.setText(self.parent.config.ai_api_url)
        
        self.ai_model_combo = QComboBox()
        self.ai_model_combo.addItems(["deepseek-chat", "deepseek-code", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"])
        if self.parent.config.ai_model in ["deepseek-chat", "deepseek-code", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"]:
            self.ai_model_combo.setCurrentText(self.parent.config.ai_model)
        
        config_form.addRow("AI API密钥:", self.ai_api_key_edit)
        config_form.addRow("AI API地址:", self.ai_api_url_edit)
        config_form.addRow("AI模型:", self.ai_model_combo)
        
        # AI提示配置
        config_form.addRow("AI批改提示:", QLabel(""))
        self.correction_prompt_edit = QTextEdit()
        self.correction_prompt_edit.setPlainText(self.parent.config.correction_prompt)
        self.correction_prompt_edit.setMinimumHeight(150)
        config_form.addRow(self.correction_prompt_edit)
        
        config_group.setLayout(config_form)
        
        # 保存按钮
        self.save_button = QPushButton("保存配置")
        self.save_button.setFixedHeight(40)
        self.save_button.clicked.connect(self.save_config)
        
        # 将组件添加到主布局
        layout.addWidget(config_group)
        layout.addWidget(self.save_button)
    
    def browse_output_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if directory:
            self.output_dir_edit.setText(directory)
    
    def save_config(self):
        self.parent.config.output_dir = self.output_dir_edit.text()
        self.parent.config.ai_api_key = self.ai_api_key_edit.text()
        self.parent.config.ai_api_url = self.ai_api_url_edit.text()
        self.parent.config.ai_model = self.ai_model_combo.currentText()
        self.parent.config.correction_prompt = self.correction_prompt_edit.toPlainText()
        
        self.parent.config.save()
        
        # 确保输出目录存在
        if not os.path.exists(self.parent.config.output_dir):
            os.makedirs(self.parent.config.output_dir)
        
        QMessageBox.information(self, "成功", "配置已保存")

# 主窗口类
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = AppConfig()
        self.init_ui()
    
    def init_ui(self):
        # 设置窗口标题和大小
        self.setWindowTitle("翻译练习助手")
        self.resize(1000, 700)
        
        # 创建标签页控件
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        
        # 创建各个页面
        self.home_page = HomePage(self)
        self.edit_page = EditPage(self)
        self.analysis_page = AnalysisPage(self)
        self.config_page = ConfigPage(self)
        
        # 添加标签页
        self.tabs.addTab(self.home_page, "首页")
        self.tabs.addTab(self.edit_page, "编辑")
        self.tabs.addTab(self.analysis_page, "总结批改")
        self.tabs.addTab(self.config_page, "配置")
        
        # 设置标签页样式
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                height: 30px;
                width: 120px;
                font-size: 12pt;
            }
            QTabBar::tab:selected {
                background-color: #e6f3ff;
            }
        """)
        
        # 设置中心部件
        self.setCentralWidget(self.tabs)
        
        # 创建菜单栏
        self.create_menu()
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪")
    
    def create_menu(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        refresh_action = QAction('刷新列表', self)
        refresh_action.triggered.connect(self.home_page.refresh_file_list)
        file_menu.addAction(refresh_action)
        
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu('编辑')
        
        save_action = QAction('保存', self)
        save_action.triggered.connect(self.edit_page.save_file)
        save_action.setShortcut('Ctrl+S')
        edit_menu.addAction(save_action)
        
        # 配置菜单
        config_menu = menubar.addMenu('配置')
        
        config_action = QAction('应用设置', self)
        config_action.triggered.connect(lambda: self.tabs.setCurrentIndex(3))
        config_menu.addAction(config_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def switch_to_edit_page(self, file_path):
        self.edit_page.load_file(file_path)
        self.tabs.setCurrentIndex(1)
    
    def switch_to_analysis_page(self, file_path, original_text, translation_text):
        self.tabs.setCurrentIndex(2)
        self.analysis_page.start_analysis(file_path, original_text, translation_text)
    
    def show_about(self):
        QMessageBox.about(self, "关于", "翻译练习助手 v1.0\n\n用于辅助英语翻译练习的工具，包含新闻抓取、编辑和AI批改功能。")

# 修复re模块导入
import re

# 主程序入口
if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # 使用Fusion样式以获得更好的跨平台一致性
    
    # 设置应用样式
    app.setStyleSheet("""
        QWidget {
            font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
            font-size: 10pt;
        }
        QPushButton {
            background-color: #f0f0f0;
            border: 1px solid #d0d0d0;
            padding: 5px 15px;
            border-radius: 3px;
        }
        QPushButton:hover {
            background-color: #e0e0e0;
        }
        QPushButton:pressed {
            background-color: #d0d0d0;
        }
    """)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())