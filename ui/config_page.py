import sys
import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, 
    QTextEdit, QFileDialog, QComboBox, QGroupBox, QFormLayout, QMessageBox
)

class ConfigPage(QWidget):
    """
    配置页面组件类
    用于配置应用程序的各种参数
    """
    def __init__(self, parent=None):
        """
        初始化配置页面组件
        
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
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 创建输出目录配置组
        output_group = QGroupBox("输出目录配置")
        output_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #495057;
                font-weight: 500;
            }
        """)
        
        output_layout = QHBoxLayout()
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setText(self.parent.config.output_dir)
        self.output_dir_edit.setPlaceholderText("选择新闻翻译文件的输出目录")
        self.output_dir_edit.setMinimumWidth(400)
        
        browse_button = QPushButton("浏览...")
        browse_button.setFixedWidth(80)
        browse_button.clicked.connect(self.browse_output_dir)
        
        output_layout.addWidget(self.output_dir_edit)
        output_layout.addWidget(browse_button)
        output_group.setLayout(output_layout)
        
        # 创建AI配置组
        ai_group = QGroupBox("AI配置")
        ai_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #495057;
                font-weight: 500;
            }
        """)
        
        ai_form = QFormLayout()
        ai_form.setSpacing(15)
        ai_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        
        # AI API密钥
        self.ai_api_key_edit = QLineEdit()
        self.ai_api_key_edit.setText(self.parent.config.ai_api_key)
        self.ai_api_key_edit.setEchoMode(QLineEdit.Password)
        self.ai_api_key_edit.setPlaceholderText("输入AI API密钥")
        
        # AI API地址
        self.ai_api_url_edit = QLineEdit()
        self.ai_api_url_edit.setText(self.parent.config.ai_api_url)
        self.ai_api_url_edit.setPlaceholderText("输入AI API地址")
        
        # AI模型选择
        self.ai_model_combo = QComboBox()
        self.ai_model_combo.addItems(["deepseek-chat", "deepseek-code", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"])
        if self.parent.config.ai_model in ["deepseek-chat", "deepseek-code", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"]:
            self.ai_model_combo.setCurrentText(self.parent.config.ai_model)
        
        ai_form.addRow("AI API密钥:", self.ai_api_key_edit)
        ai_form.addRow("AI API地址:", self.ai_api_url_edit)
        ai_form.addRow("AI模型:", self.ai_model_combo)
        
        ai_group.setLayout(ai_form)
        
        # 创建AI提示配置组
        prompt_group = QGroupBox("AI提示配置")
        prompt_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #495057;
                font-weight: 500;
            }
        """)
        
        prompt_layout = QVBoxLayout()
        
        prompt_label = QLabel("AI批改提示")
        prompt_label.setStyleSheet("font-weight: 500; margin-bottom: 10px;")
        
        self.correction_prompt_edit = QTextEdit()
        self.correction_prompt_edit.setPlainText(self.parent.config.correction_prompt)
        self.correction_prompt_edit.setPlaceholderText("输入AI批改提示文本")
        self.correction_prompt_edit.setMinimumHeight(150)
        self.correction_prompt_edit.setStyleSheet("""
            QTextEdit {
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 9pt;
            }
        """)
        
        prompt_layout.addWidget(prompt_label)
        prompt_layout.addWidget(self.correction_prompt_edit)
        
        prompt_group.setLayout(prompt_layout)
        
        # 保存按钮
        save_layout = QHBoxLayout()
        save_layout.addStretch()
        
        self.save_button = QPushButton("保存配置")
        self.save_button.setFixedHeight(40)
        self.save_button.setFixedWidth(150)
        self.save_button.clicked.connect(self.save_config)
        
        save_layout.addWidget(self.save_button)
        
        # 将组件添加到主布局
        layout.addWidget(output_group)
        layout.addWidget(ai_group)
        layout.addWidget(prompt_group)
        layout.addLayout(save_layout)
    
    def browse_output_dir(self):
        """
        浏览输出目录
        """
        directory = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if directory:
            self.output_dir_edit.setText(directory)
    
    def save_config(self):
        """
        保存配置
        """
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

