import os
import json
from datetime import timedelta


class ConfigManager:
    """
    集中的配置管理类，用于管理应用程序的所有配置
    """
    
    def __init__(self, config_file='config.json'):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file
        self._config = self._load_config()
    
    def _load_config(self):
        """
        从配置文件加载配置，如果文件不存在则使用默认配置
        优先从环境变量加载敏感配置
        """
        default_config = {
            # 爬虫配置
            'crawler': {
                'base_url': 'https://www.cgtn.com',
                'user_agents': [
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/89.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/91.0.864.59 Safari/537.36',
                    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                ],
                'sitemap_urls': {
                    'latest_news': 'https://www.cgtn.com/sitemap_latestnews.xml',
                    'news': 'https://www.cgtn.com/sitemap_news.xml'
                },
                'max_retries': 3,
                'request_timeout': 10,
                'sleep_range': (0.5, 1.5),
                'max_links_to_check': 50,
                'content_length_min': 500,
                'date_range_days': 3
            },
            
            # 请求头配置
            'headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            },
            
            # 输出配置
            'output': {
                'directory': 'output_news_translation',
                'file_extension': '*.md'
            },
            
            # AI配置
            'ai': {
                'api_key': '',
                'api_url': 'https://api.deepseek.com/v1/chat/completions',
                'model': 'deepseek-chat',
                'correction_prompt': '''请帮我详细分析这段翻译练习：
1. 指出其中的生词、难词并提供精准释义
2. 标记翻译中不通顺、不符合中文表达习惯或与原文意思有偏差的地方，并给出优化建议
3. 提取原文中的精彩表达（如地道短语、固定搭配、修辞手法等），并提供对应的中文翻译和词汇对比分析
4. 总结翻译过程中需要注意的语言点和提升方向。''',
                'max_tokens': 4000
            },
            
            # 日志配置
            'logging': {
                'directory': 'logs',
                'level': 'INFO',
                'max_file_size': 10 * 1024 * 1024,  # 10MB
                'backup_count': 5
            }
        }
        
        # 如果配置文件存在，加载并合并配置
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    default_config = self._merge_configs(default_config, user_config)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
        
        # 从环境变量加载敏感配置，优先级最高
        # 环境变量命名规则：APP_<SECTION>_<KEY>，例如 APP_AI_API_KEY
        env_config = {}
        for key, value in os.environ.items():
            if key.startswith('APP_'):
                parts = key[4:].lower().split('_', 1)
                if len(parts) == 2:
                    section, config_key = parts
                    if section not in env_config:
                        env_config[section] = {}
                    env_config[section][config_key] = value
        
        # 合并环境变量配置到默认配置
        if env_config:
            default_config = self._merge_configs(default_config, env_config)
        
        return default_config
    
    def _merge_configs(self, default, user):
        """
        递归合并默认配置和用户配置
        """
        if not isinstance(user, dict):
            return user
        
        merged = default.copy()
        for key, value in user.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def save(self):
        """
        保存配置到文件
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key, default=None):
        """
        获取配置项，可以使用点表示法访问嵌套配置
        
        Args:
            key: 配置项键名，如 'crawler.base_url'
            default: 默认值
            
        Returns:
            配置值或默认值
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key, value):
        """
        设置配置项，可以使用点表示法访问嵌套配置
        
        Args:
            key: 配置项键名，如 'crawler.base_url'
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        for i, k in enumerate(keys[:-1]):
            if not isinstance(config.get(k), dict):
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        return True
    
    @property
    def config(self):
        """获取完整配置"""
        return self._config


# 创建全局配置实例
config_manager = ConfigManager()
config = config_manager.config


if __name__ == "__main__":
    # 测试配置管理
    print("配置示例:")
    print(f"爬虫基础URL: {config_manager.get('crawler.base_url')}")
    print(f"输出目录: {config_manager.get('output.directory')}")
    print(f"AI模型: {config_manager.get('ai.model')}")
    
    # 修改配置
    config_manager.set('crawler.max_retries', 5)
    print(f"\n修改后的重试次数: {config_manager.get('crawler.max_retries')}")
    
    # 保存配置
    if config_manager.save():
        print("配置保存成功")
    else:
        print("配置保存失败")