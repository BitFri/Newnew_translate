import sys
import os
import json
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit
)
from PyQt5.QtGui import QFont

# 导入AI分析线程
from workers.ai_worker import AIAnalysisThread

class AnalysisPage(QWidget):
    """
    分析页面组件类
    用于显示AI翻译分析的结果
    """
    def __init__(self, parent=None):
        """
        初始化分析页面组件
        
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
        """
        开始AI分析
        
        Args:
            file_path: 当前文件路径
            original_text: 原文
            translation_text: 翻译文本
        """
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
        """
        更新状态标签
        
        Args:
            message: 状态消息
        """
        self.status_label.setText(message)
    
    def analysis_completed(self, success, result, json_result="{}"):  # 添加JSON结果参数
        """
        分析完成处理
        
        Args:
            success: 是否成功
            result: Markdown分析结果或错误信息
            json_result: JSON分析结果
        """
        if success:
            self.status_label.setText("分析完成")
            # 将markdown格式的分析结果转换为富文本显示
            self.analysis_result.setMarkdown(result)
            
            # 保存分析结果到原文件
            if self.current_file:
                try:
                    with open(self.current_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 解析原文件结构
                    sections = content.split('---')
                    
                    # 更新或添加AI分析结果部分
                    analysis_section = f"\n---\n\n### AI分析结果\n\n{result}\n"
                    
                    # 如果已经有AI分析结果部分，则替换它
                    if len(sections) >= 5:
                        # 第5部分（索引4）是AI分析结果部分
                        sections[4] = analysis_section
                        updated_content = '---'.join(sections)
                    else:
                        # 如果没有AI分析结果部分，则添加到文件末尾
                        updated_content = content + analysis_section
                    
                    # 保存更新后的内容
                    with open(self.current_file, 'w', encoding='utf-8') as f:
                        f.write(updated_content)
                    
                    # 保存JSON结果到独立文件
                    if json_result and json_result != "{}":
                        # 生成JSON文件名（与原文件同名，扩展名为.json）
                        json_file_path = os.path.splitext(self.current_file)[0] + ".json"
                        # 解析JSON结果以确保格式正确
                        parsed_json = json.loads(json_result)
                        # 保存格式化的JSON
                        with open(json_file_path, 'w', encoding='utf-8') as f:
                            json.dump(parsed_json, f, ensure_ascii=False, indent=2)
                        
                    self.status_label.setText("分析完成并已保存到文件")
                    
                except json.JSONDecodeError as e:
                    self.status_label.setText(f"分析完成但JSON保存失败: {str(e)}")
                    # 显示JSON解析错误的详细信息
                    self.analysis_result.setPlainText(f"JSON格式解析错误: {str(e)}\n\n原始JSON内容:\n{json_result}")
                except Exception as e:
                    self.status_label.setText(f"分析完成但保存失败: {str(e)}")
                    # 显示保存失败的详细错误信息
                    import traceback
                    error_details = f"保存分析结果失败: {str(type(e).__name__)}: {str(e)}"
                    error_details += f"\n\n详细错误信息:\n{traceback.format_exc()}"
                    self.analysis_result.setPlainText(error_details)
        else:
            self.status_label.setText("分析失败")
            # 分析失败时显示详细错误信息
            self.analysis_result.setPlainText(result)
    
    def back_to_edit(self):
        """
        返回编辑页面
        """
        if self.current_file:
            self.parent.switch_to_edit_page(self.current_file)
    
    def re_analyze(self):
        """
        重新分析
        """
        if self.current_file and hasattr(self, 'original_text') and hasattr(self, 'translation_text'):
            self.start_analysis(self.current_file, self.original_text, self.translation_text)





