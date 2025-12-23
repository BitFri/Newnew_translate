import unittest
from config import ConfigManager

class TestConfigManager(unittest.TestCase):
    """配置管理模块的单元测试"""
    
    def setUp(self):
        """测试前的准备工作"""
        self.config_manager = ConfigManager()
    
    def test_initialization(self):
        """测试配置管理器的初始化"""
        self.assertIsNotNone(self.config_manager)
        self.assertIsNotNone(self.config_manager.config)
    
    def test_get_default_value(self):
        """测试获取默认配置值"""
        # 获取默认配置
        default_timeout = self.config_manager.get('crawler.request_timeout')
        self.assertEqual(default_timeout, 10)
        
        # 获取不存在的配置项，应该返回None
        non_existent = self.config_manager.get('non.existent.config')
        self.assertIsNone(non_existent)
        
        # 获取不存在的配置项，但提供默认值
        with_default = self.config_manager.get('non.existent.config', default='default_value')
        self.assertEqual(with_default, 'default_value')
    
    def test_set_config_value(self):
        """测试设置配置值"""
        # 设置新的配置值
        self.config_manager.set('test.section.key', 'test_value')
        self.assertEqual(self.config_manager.get('test.section.key'), 'test_value')
    
    def test_config_save(self):
        """测试配置保存功能"""
        # 修改配置并保存
        self.config_manager.set('crawler.max_retries', 5)
        result = self.config_manager.save()
        self.assertTrue(result)

if __name__ == '__main__':
    unittest.main()