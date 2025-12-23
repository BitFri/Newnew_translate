import sys
import os
import json
import requests
from PyQt5.QtCore import QThread, pyqtSignal

# 导入日志系统
from logger import setup_logging, error, debug, info

class AIAnalysisThread(QThread):
    """
    AI分析线程类，用于在后台执行翻译分析任务
    """
    update_signal = pyqtSignal(str)
    complete_signal = pyqtSignal(bool, str, str)  # 增加JSON结果参数
    
    def __init__(self, config, original_text, translation_text):
        """
        初始化AI分析线程
        
        Args:
            config: 配置对象，包含AI API相关配置
            original_text: 原文内容
            translation_text: 翻译内容
        """
        super().__init__()
        self.config = config
        self.original_text = original_text
        self.translation_text = translation_text
        
        # 确保日志系统已初始化
        # 使用默认日志配置，因为AppConfig没有logging属性
        setup_logging(log_dir='logs', log_level=getattr(__import__('logging'), 'INFO'))
    
    def run(self):
        """
        执行AI分析任务
        """
        try:
            self.update_signal.emit("正在调用AI进行分析...")
            debug("开始AI分析任务")
            
            # 检查API密钥是否配置
            if not self.config.ai_api_key:
                error("AI API密钥未配置")
                self.complete_signal.emit(False, "AI API密钥未配置，请先在配置页面设置API密钥。", "{}")
                return
            
            # 1. 构建生成Markdown分析结果的请求体（使用用户配置的提示词）
            md_messages = [
                {"role": "system", "content": "你是一个专业的中英文翻译老师和语言分析专家。"},
                {"role": "user", "content": f"原文: {self.original_text}\n\n翻译: {self.translation_text}\n\n{self.config.correction_prompt}"}
            ]
            
            # 2. 构建生成JSON分析结果的请求体（使用固定提示词）
            json_messages = [
                {"role": "system", "content": "你是一个专业的中英文翻译老师和语言分析专家。请严格按照指定的JSON格式输出翻译分析结果。"},
                {"role": "user", "content": f'''原文: {self.original_text}\n\n翻译: {self.translation_text}\n\n请帮我分析这段翻译练习，并严格按照以下JSON格式输出结果：
{{
  "vocabulary_issues": [
    {{"word": "单词", "context": "上下文", "incorrect_translation": "错误翻译", "correct_translation": "正确翻译", "explanation": "解释"}}
  ],
  "sentence_issues": [
    {{"original_sentence": "原句", "translated_sentence": "翻译句", "issue_type": "问题类型", "grammar_analysis": "语法解析", "correct_translation": "正确翻译", "explanation": "解释"}}
  ],
  "excellent_expressions": [
    {{"original": "原文表达", "translation": "中文翻译", "analysis": "分析"}}
  ],
  "language_points": [
    {{"point": "语言点", "explanation": "解释"}}
  ],
  "overall_evaluation": {{"score": 85, "strengths": ["优点1", "优点2"], "weaknesses": ["缺点1", "缺点2"], "suggestions": ["建议1", "建议2"]}}
}}
请确保输出是有效的JSON格式，不要包含任何额外的文本或解释。'''}]
            
            # 发送请求获取Markdown结果
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.ai_api_key}"
            }
            
            data = {
                "model": self.config.ai_model,
                "messages": md_messages,
                "max_tokens": 4000  # 使用默认值，因为AppConfig可能没有ai.max_tokens
            }
            
            self.update_signal.emit("正在生成Markdown分析结果...")
            debug(f"发送API请求获取Markdown结果，模型: {self.config.ai_model}")
            
            # 记录完整的请求信息（不含API密钥）
            debug(f"请求URL: {self.config.ai_api_url}")
            # 修复f-string语法错误
            debug(f"请求头: {{'Content-Type': '{headers['Content-Type']}', 'Authorization': 'Bearer [REDACTED]'}}")
            debug(f"请求数据长度: {len(json.dumps(data))} 字节")
            
            response = requests.post(self.config.ai_api_url, headers=headers, json=data)
            response.raise_for_status()  # 抛出HTTP错误
            
            debug(f"API响应状态码: {response.status_code}")
            
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                md_result = result["choices"][0]["message"]["content"]
            else:
                error("AI响应格式错误: 缺少choices字段或choices为空")
                self.complete_signal.emit(False, f"AI响应格式错误: {json.dumps(result, ensure_ascii=False)}", "{}")
                return
            
            # 发送请求获取JSON结果
            self.update_signal.emit("正在生成JSON分析结果...")
            debug(f"发送API请求获取JSON结果，模型: {self.config.ai_model}")
            
            json_data = {
                "model": self.config.ai_model,
                "messages": json_messages,
                "max_tokens": 4000  # 使用默认值，因为AppConfig可能没有ai.max_tokens
            }
            
            response = requests.post(self.config.ai_api_url, headers=headers, json=json_data)
            response.raise_for_status()  # 抛出HTTP错误
            
            debug(f"API响应状态码: {response.status_code}")
            
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                json_result = result["choices"][0]["message"]["content"]
                
                # 移除Markdown代码块标记（如果存在）
                if json_result.startswith('```json'):
                    # 提取```json和```之间的内容
                    json_result = json_result[7:-3].strip()
                elif json_result.startswith('```'):
                    # 处理可能没有json标记的代码块
                    json_result = json_result[3:-3].strip()
                
                # 验证JSON格式
                try:
                    json.loads(json_result)
                except json.JSONDecodeError as e:
                    error(f"JSON格式错误: {e}")
                    self.complete_signal.emit(False, f"JSON格式错误: {str(e)}\n原始JSON响应: {json_result}", "{}")
                    return
            else:
                error("AI响应格式错误: 缺少choices字段或choices为空")
                self.complete_signal.emit(False, f"AI响应格式错误: {json.dumps(result, ensure_ascii=False)}", "{}")
                return
            
            # 发送完成信号，包含Markdown和JSON结果
            debug("AI分析任务完成")
            self.complete_signal.emit(True, md_result, json_result)
                
        except requests.RequestException as e:
            error(f"API请求失败: {e}")
            error(f"请求URL: {self.config.ai_api_url}")
            
            # 提供更详细的错误信息
            error_details = f"API请求失败: {str(e)}"
            if hasattr(e, 'response') and e.response:
                error_details += f"\n响应状态码: {e.response.status_code}"
                try:
                    response_json = e.response.json()
                    error_details += f"\n响应内容: {json.dumps(response_json, ensure_ascii=False)}"
                except:
                    error_details += f"\n响应内容: {e.response.text}"
            
            self.complete_signal.emit(False, error_details, "{}")
        except Exception as e:
            error(f"AI分析出错: {e}", exc_info=True)
            
            # 提供更详细的错误信息，包括异常类型和堆栈跟踪
            import traceback
            error_details = f"AI分析出错: {str(type(e).__name__)}: {str(e)}"
            error_details += f"\n\n详细错误信息:\n{traceback.format_exc()}"
            
            self.complete_signal.emit(False, error_details, "{}")

