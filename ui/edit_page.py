import sys
import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit, 
    QMessageBox, QSplitter
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class EditPage(QWidget):
    """
    编辑页面组件类
    用于编辑翻译文件的内容
    """
    def __init__(self, parent=None):
        """
        初始化编辑页面组件
        
        Args:
            parent: 父窗口
        """
        super().__init__(parent)
        self.parent = parent
        self.current_file = None
        self.original_text = ""
        self.init_ui()
    
    def init_ui(self):
        """
        初始化用户界面
        """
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
        
        # 创建左右分栏布局
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：英文原文（只读）
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.addWidget(QLabel("英语原文（只读）"))
        
        self.original_text_edit = QTextEdit()
        self.original_text_edit.setAcceptRichText(False)
        self.original_text_edit.setFont(QFont("SimHei", 10))
        self.original_text_edit.setReadOnly(True)  # 设置为只读
        
        left_layout.addWidget(self.original_text_edit)
        splitter.addWidget(left_widget)
        
        # 右侧：中文翻译（可编辑）
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.addWidget(QLabel("中文翻译（可编辑）"))
        
        self.translation_text_edit = QTextEdit()
        self.translation_text_edit.setAcceptRichText(False)
        self.translation_text_edit.setFont(QFont("SimHei", 10))
        
        right_layout.addWidget(self.translation_text_edit)
        splitter.addWidget(right_widget)
        
        # 设置左右分栏的比例
        splitter.setSizes([400, 400])
        
        # 将组件添加到主布局
        layout.addLayout(top_layout)
        layout.addWidget(splitter)
    
    def load_file(self, file_path):
        """
        加载文件内容
        
        Args:
            file_path: 文件路径
        """
        self.current_file = file_path
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 解析Markdown内容
            sections = content.split('---')
            
            if len(sections) >= 3:
                # 提取英文原文（第二个部分）
                original_section = sections[1]
                if '英文原文' in original_section:
                    self.original_text = original_section.split('英文原文')[1].strip()
                    self.original_text_edit.setPlainText(self.original_text)
                
                # 提取中文翻译（第三个部分）
                if len(sections) > 3:
                    translation_section = sections[2]
                    if '中文翻译' in translation_section:
                        translation_text = translation_section.split('中文翻译')[1].strip()
                        self.translation_text_edit.setPlainText(translation_text)
        
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载文件失败: {str(e)}")
    
    def save_file(self):
        """
        保存文件
        """
        if not self.current_file:
            QMessageBox.warning(self, "错误", "没有打开的文件")
            return
        
        try:
            # 读取原文件内容
            with open(self.current_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析原文件结构
            sections = content.split('---')
            
            if len(sections) >= 3:
                # 更新中文翻译部分
                translation_text = self.translation_text_edit.toPlainText()
                sections[2] = f"### 中文翻译（请在此处输入你的翻译）\n\n{translation_text}\n"
                
                # 重新组合内容
                updated_content = '---'.join(sections)
                
                # 保存更新后的内容
                with open(self.current_file, 'w', encoding='utf-8') as f:
                    f.write(updated_content)
            
            QMessageBox.information(self, "成功", "文件已保存")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存文件失败: {str(e)}")
    
    def analyze_with_ai(self):
        """
        使用AI分析翻译内容
        """
        if not self.current_file:
            QMessageBox.warning(self, "错误", "没有打开的文件")
            return
        
        if not self.parent.config.ai_api_key:
            QMessageBox.warning(self, "错误", "请先在配置页设置AI API密钥")
            return
        
        # 保存当前文件
        self.save_file()
        
        # 获取原文和翻译内容
        original_text = self.original_text
        translation_text = self.translation_text_edit.toPlainText()
        
        if not original_text:
            QMessageBox.warning(self, "错误", "无法提取英文原文")
            return
        
        if not translation_text or "[你的翻译内容]" in translation_text:
            QMessageBox.warning(self, "错误", "请先完成中文翻译")
            return
        
        # 切换到分析页面并启动分析
        self.parent.switch_to_analysis_page(self.current_file, original_text, translation_text)