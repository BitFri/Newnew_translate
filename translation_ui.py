import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, QAction,
                             QMenuBar, QStatusBar, QMessageBox)
from PyQt5.QtCore import QSettings

# 导入模块化UI组件
from ui.home_page import HomePage
from ui.edit_page import EditPage
from ui.analysis_page import AnalysisPage
from ui.config_page import ConfigPage
from ui.review_page import ReviewPage

# 配置类，用于管理应用配置
class AppConfig:
    """
    应用配置类，使用PyQt的QSettings存储和管理应用配置
    
    配置项包括：
    - output_dir: 新闻翻译输出目录
    - ai_api_key: AI API密钥
    - ai_api_url: AI API地址
    - ai_model: 使用的AI模型
    - correction_prompt: 翻译批改提示词
    """
    def __init__(self):
        """初始化应用配置，从QSettings中加载配置项"""
        # 使用组织名"TranslationApp"和应用名"RobotBug"创建配置存储
        self.settings = QSettings('TranslationApp', 'RobotBug')
        # 加载配置项，若不存在则使用默认值
        self.output_dir = self.settings.value('output_dir', 'output_news_translation')
        self.ai_api_key = self.settings.value('ai_api_key', '')
        self.ai_api_url = self.settings.value('ai_api_url', 'https://api.deepseek.com/v1/chat/completions')
        self.ai_model = self.settings.value('ai_model', 'deepseek-chat')
        self.correction_prompt = self.settings.value('correction_prompt', 
            "请帮我详细分析这段翻译练习：\n"+
            "1. 指出其中的生词、难词并提供精准释义\n"+
            "2. 标记翻译中不通顺、不符合中文表达习惯或与原文意思有偏差的地方，并给出优化建议\n"+
            "3. 提取原文中的精彩表达（如地道短语、固定搭配、修辞手法等），并提供对应的中文翻译和词汇对比分析\n"+
            "4. 总结翻译过程中需要注意的语言点和提升方向。")
    
    def save(self):
        """保存当前配置到QSettings"""
        self.settings.setValue('output_dir', self.output_dir)
        self.settings.setValue('ai_api_key', self.ai_api_key)
        self.settings.setValue('ai_api_url', self.ai_api_url)
        self.settings.setValue('ai_model', self.ai_model)
        self.settings.setValue('correction_prompt', self.correction_prompt)

# 主窗口类
class MainWindow(QMainWindow):
    """
    应用主窗口类，继承自QMainWindow
    负责管理应用的各个页面、菜单和整体布局
    """
    def __init__(self):
        """初始化主窗口"""
        super().__init__()
        # 加载应用配置
        self.config = AppConfig()
        # 初始化UI界面
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        # 设置窗口标题和大小
        self.setWindowTitle("翻译练习助手")
        self.resize(1000, 700)
        self.setMinimumSize(1000, 700)
        
        # 创建标签页控件，用于切换不同功能页面
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        
        # 创建各个功能页面
        self.home_page = HomePage(self)        # 首页 - 新闻抓取和文件管理
        self.edit_page = EditPage(self)        # 编辑页 - 翻译编辑
        self.analysis_page = AnalysisPage(self)# 分析页 - AI翻译批改
        self.review_page = ReviewPage(self)    # 复习页 - 翻译分析复习
        self.config_page = ConfigPage(self)    # 配置页 - 应用设置
        
        # 添加标签页到控件
        self.tabs.addTab(self.home_page, "首页")
        self.tabs.addTab(self.edit_page, "编辑")
        self.tabs.addTab(self.analysis_page, "总结批改")
        self.tabs.addTab(self.review_page, "翻译复习")
        self.tabs.addTab(self.config_page, "配置")
        
        # 设置标签页样式
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                height: 35px;
                width: 130px;
                font-size: 12pt;
                font-weight: 500;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-bottom-color: #dee2e6;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 0 10px;
                margin-right: 2px;
            }
            QTabBar::tab:hover {
                background-color: #e9ecef;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                border-bottom-color: #ffffff;
                color: #007bff;
            }
            QTabWidget::pane {
                border: 1px solid #dee2e6;
                border-top: none;
                background-color: #ffffff;
            }
        """)
        
        # 设置标签页为中心部件
        self.setCentralWidget(self.tabs)
        
        # 创建菜单栏
        self.create_menu()
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪")
        
        # 设置状态栏样式
        self.statusBar.setStyleSheet("""
            QStatusBar {
                background-color: #f8f9fa;
                border-top: 1px solid #dee2e6;
                font-size: 9pt;
            }
        """)
    
    def create_menu(self):
        """创建应用菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        # 刷新列表动作
        refresh_action = QAction('刷新列表', self)
        refresh_action.triggered.connect(self.home_page.refresh_file_list)
        file_menu.addAction(refresh_action)
        
        # 退出应用动作
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu('编辑')
        
        # 保存动作
        save_action = QAction('保存', self)
        save_action.triggered.connect(self.edit_page.save_file)
        save_action.setShortcut('Ctrl+S')  # 设置快捷键
        edit_menu.addAction(save_action)
        
        # 配置菜单
        config_menu = menubar.addMenu('配置')
        
        # 应用设置动作
        config_action = QAction('应用设置', self)
        config_action.triggered.connect(lambda: self.tabs.setCurrentIndex(3))  # 切换到配置页
        config_menu.addAction(config_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        # 关于动作
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def switch_to_edit_page(self, file_path):
        """
        从首页切换到编辑页并加载指定文件
        
        Args:
            file_path (str): 要加载的文件路径
        """
        self.edit_page.load_file(file_path)
        self.tabs.setCurrentIndex(1)  # 切换到编辑页（索引1）
    
    def switch_to_analysis_page(self, file_path, original_text, translation_text):
        """
        从编辑页切换到分析页并开始AI翻译批改
        
        Args:
            file_path (str): 原文文件路径
            original_text (str): 原文内容
            translation_text (str): 用户翻译内容
        """
        self.tabs.setCurrentIndex(2)  # 切换到分析页（索引2）
        self.analysis_page.start_analysis(file_path, original_text, translation_text)
    
    def show_about(self):
        """
        显示关于对话框
        """
        QMessageBox.about(self, "关于翻译练习助手", 
                          "翻译练习助手 v1.0\n\n" 
                          "一款帮助用户进行翻译练习和批改的工具\n\n" 
                          "功能特点：\n" 
                          "- 自动抓取新闻文章\n" 
                          "- 提供翻译编辑界面\n" 
                          "- AI辅助翻译批改\n" 
                          "- 详细的翻译分析报告\n\n" 
                          "© 2025 Translation App")

# 主程序入口
if __name__ == '__main__':
    """应用程序入口函数"""
    # 创建Qt应用实例
    app = QApplication(sys.argv)
    
    # 设置全局样式表
    app.setStyleSheet("""
        /* 全局样式 */
        QWidget {
            font-family: "Microsoft YaHei", "SimHei", sans-serif;
            background-color: #ffffff;
        }
        
        /* 按钮样式 */
        QPushButton {
            background-color: #007bff;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-size: 9pt;
        }
        
        QPushButton:hover {
            background-color: #0056b3;
        }
        
        QPushButton:pressed {
            background-color: #004085;
        }
        
        QPushButton:disabled {
            background-color: #6c757d;
        }
        
        /* 进度条样式 */
        QProgressBar {
            border: 1px solid #dee2e6;
            border-radius: 4px;
            text-align: center;
            height: 15px;
        }
        
        QProgressBar::chunk {
            background-color: #28a745;
            width: 20px;
        }
        
        /* 列表控件样式 */
        QListWidget {
            border: 1px solid #dee2e6;
            border-radius: 4px;
            padding: 5px;
        }
        
        /* 文本编辑样式 */
        QTextEdit {
            border: 1px solid #dee2e6;
            border-radius: 4px;
            padding: 8px;
        }
        
        /* 标签样式 */
        QLabel {
            font-size: 9pt;
        }
        
        /* 菜单栏样式 */
        QMenuBar {
            background-color: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
        }
        
        QMenuBar::item {
            background-color: transparent;
            padding: 5px 10px;
        }
        
        QMenuBar::item:selected {
            background-color: #e9ecef;
        }
        
        /* 菜单样式 */
        QMenu {
            background-color: #ffffff;
            border: 1px solid #dee2e6;
        }

        QMenu::item {
            padding: 5px 100px 5px 20px;
        }

        QMenu::item:selected {
            background-color: #007bff;
            color: white;
        }

        /* 行编辑器样式 */
        QLineEdit {
            border: 1px solid #dee2e6;
            border-radius: 4px;
            padding: 5px;
        }

        QLineEdit:focus {
            border: 1px solid #007bff;
        }

        /* 消息框样式 */
        QMessageBox {
            background-color: #ffffff;
            border: 1px solid #dee2e6;
        }

        /* 滚动条样式 */
        QScrollBar:vertical {
            background-color: #f1f1f1;
            width: 10px;
            border-radius: 5px;
        }

        QScrollBar::handle:vertical {
            background-color: #c1c1c1;
            border-radius: 5px;
            min-height: 20px;
        }

        QScrollBar::handle:vertical:hover {
            background-color: #a8a8a8;
        }

        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            background: none;
        }

        QScrollBar:horizontal {
            background-color: #f1f1f1;
            height: 10px;
            border-radius: 5px;
        }

        QScrollBar::handle:horizontal {
            background-color: #c1c1c1;
            border-radius: 5px;
            min-width: 20px;
        }

        QScrollBar::handle:horizontal:hover {
            background-color: #a8a8a8;
        }

        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            background: none;
        }
    """)
    
    # 创建主窗口实例
    main_window = MainWindow()
    
    # 显示主窗口
    main_window.show()
    
    # 运行应用事件循环
    sys.exit(app.exec_())