import sys
import os
import json
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QTextEdit, QGroupBox, QFormLayout, QSplitter, QMessageBox
)
from PyQt5.QtCore import Qt, QFileInfo
from PyQt5.QtGui import QFont, QIcon

class ReviewPage(QWidget):
    """
    复习页面组件类
    用于展示和复习翻译分析结果
    """
    def __init__(self, parent=None):
        """
        初始化复习页面组件
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        self.parent = parent
        self.current_file = None
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
        layout = QHBoxLayout(self)
        
        # 创建左侧文件列表
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_panel.setMaximumWidth(300)
        
        file_list_label = QLabel("可复习的翻译文件")
        file_list_label.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        left_layout.addWidget(file_list_label)
        
        self.file_list = QListWidget()
        self.file_list.itemClicked.connect(self.load_selected_file)
        self.file_list.itemDoubleClicked.connect(self.load_selected_file)
        left_layout.addWidget(self.file_list)
        
        refresh_button = QPushButton("刷新文件列表")
        refresh_button.clicked.connect(self.refresh_file_list)
        left_layout.addWidget(refresh_button)
        
        # 创建右侧内容展示区域
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 文件信息区域
        info_group = QGroupBox("文件信息")
        info_layout = QFormLayout(info_group)
        
        self.file_name_label = QLabel("未选择文件")
        self.file_date_label = QLabel("-")
        self.score_label = QLabel("-")
        
        info_layout.addRow("文件名称:", self.file_name_label)
        info_layout.addRow("创建日期:", self.file_date_label)
        info_layout.addRow("评分:", self.score_label)
        
        right_layout.addWidget(info_group)
        
        # 分析结果展示区域
        result_splitter = QSplitter(Qt.Vertical)
        
        # 设置QSplitter的最小高度和初始分割比例
        result_splitter.setMinimumHeight(300)
        result_splitter.setSizes([150, 150, 150])
        
        # 优秀表达区域
        excellent_group = QGroupBox("优秀表达")
        excellent_layout = QVBoxLayout(excellent_group)
        self.excellent_text = QTextEdit()
        self.excellent_text.setReadOnly(True)
        self.excellent_text.setFont(QFont("SimSun", 9))
        self.excellent_text.setMinimumHeight(100)
        excellent_layout.addWidget(self.excellent_text)
        result_splitter.addWidget(excellent_group)
        
        # 语言点区域
        language_group = QGroupBox("语言点")
        language_layout = QVBoxLayout(language_group)
        self.language_text = QTextEdit()
        self.language_text.setReadOnly(True)
        self.language_text.setFont(QFont("SimSun", 9))
        self.language_text.setMinimumHeight(100)
        language_layout.addWidget(self.language_text)
        result_splitter.addWidget(language_group)
        
        # 总体评价区域
        evaluation_group = QGroupBox("总体评价")
        evaluation_layout = QVBoxLayout(evaluation_group)
        self.evaluation_text = QTextEdit()
        self.evaluation_text.setReadOnly(True)
        self.evaluation_text.setFont(QFont("SimSun", 9))
        self.evaluation_text.setMinimumHeight(100)
        evaluation_layout.addWidget(self.evaluation_text)
        result_splitter.addWidget(evaluation_group)
        
        right_layout.addWidget(result_splitter)
        
        # 将左右面板添加到主布局
        layout.addWidget(left_panel)
        layout.addWidget(right_panel)
        
        # 初始化时加载文件列表
        self.refresh_file_list()
    
    def refresh_file_list(self):
        """
        刷新文件列表，加载所有JSON分析文件
        """
        self.file_list.clear()
        output_dir = self.parent.config.output_dir
        
        if os.path.exists(output_dir):
            for file_name in os.listdir(output_dir):
                if file_name.endswith(".json"):
                    item = QListWidgetItem(file_name)
                    file_path = os.path.join(output_dir, file_name)
                    item.setData(Qt.UserRole, file_path)
                    self.file_list.addItem(item)
        
        if self.file_list.count() == 0:
            QMessageBox.information(self, "提示", "当前没有可复习的翻译分析文件")
    
    def load_selected_file(self, item):
        """
        加载选中的JSON文件并展示内容
        
        Args:
            item: 选中的列表项
        """
        self.current_file = item.data(Qt.UserRole)
        file_info = QFileInfo(self.current_file)
        
        try:
            with open(self.current_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 更新文件信息
            self.file_name_label.setText(file_info.fileName())
            self.file_date_label.setText(file_info.created().toString("yyyy-MM-dd HH:mm"))
            
            # 更新评分
            if "overall_evaluation" in data and "score" in data["overall_evaluation"]:
                self.score_label.setText(str(data["overall_evaluation"]["score"]))
            else:
                self.score_label.setText("-")
            
            # 更新优秀表达
            self._display_excellent_expressions(data)
            
            # 更新语言点
            self._display_language_points(data)
            
            # 更新总体评价
            self._display_evaluation(data)
            
        except json.JSONDecodeError:
            QMessageBox.warning(self, "错误", "JSON文件格式错误")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载文件失败: {str(e)}")
    
    def _display_excellent_expressions(self, data):
        """
        展示优秀表达内容
        
        Args:
            data: JSON数据
        """
        if "excellent_expressions" in data and isinstance(data["excellent_expressions"], list):
            content = ""
            for i, expr in enumerate(data["excellent_expressions"], 1):
                content += f"{i}. 原文: {expr.get('original', '')}\n"
                content += f"   翻译: {expr.get('translation', '')}\n"
                content += f"   分析: {expr.get('analysis', '')}\n\n"
            
            if not content:
                content = "没有优秀表达记录"
        else:
            content = "没有优秀表达记录"
        
        self.excellent_text.setPlainText(content)
    
    def _display_language_points(self, data):
        """
        展示语言点内容
        
        Args:
            data: JSON数据
        """
        if "language_points" in data and isinstance(data["language_points"], list):
            content = ""
            for i, point in enumerate(data["language_points"], 1):
                content += f"{i}. {point.get('point', '')}\n"
                content += f"   解释: {point.get('explanation', '')}\n\n"
            
            if not content:
                content = "没有语言点记录"
        else:
            content = "没有语言点记录"
        
        self.language_text.setPlainText(content)
    
    def _display_evaluation(self, data):
        """
        展示总体评价内容
        
        Args:
            data: JSON数据
        """
        if "overall_evaluation" in data:
            eval_data = data["overall_evaluation"]
            content = ""
            
            # 优点
            if "strengths" in eval_data and isinstance(eval_data["strengths"], list):
                content += "优点:\n"
                for i, strength in enumerate(eval_data["strengths"], 1):
                    content += f"   {i}. {strength}\n"
                content += "\n"
            
            # 缺点
            if "weaknesses" in eval_data and isinstance(eval_data["weaknesses"], list):
                content += "缺点:\n"
                for i, weakness in enumerate(eval_data["weaknesses"], 1):
                    content += f"   {i}. {weakness}\n"
                content += "\n"
            
            # 建议
            if "suggestions" in eval_data and isinstance(eval_data["suggestions"], list):
                content += "建议:\n"
                for i, suggestion in enumerate(eval_data["suggestions"], 1):
                    content += f"   {i}. {suggestion}\n"
        else:
            content = "没有总体评价记录"
        
        self.evaluation_text.setPlainText(content)

