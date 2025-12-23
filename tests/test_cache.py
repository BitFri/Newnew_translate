import unittest
import os
import tempfile
from cache_manager import CacheManager

class TestCacheManager(unittest.TestCase):
    """缓存管理器的单元测试"""
    
    def setUp(self):
        """测试前的准备工作"""
        # 创建临时目录作为缓存目录
        self.temp_cache_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(cache_dir=self.temp_cache_dir)
    
    def tearDown(self):
        """测试后的清理工作"""
        # 清空缓存
        self.cache_manager.clear_cache()
        # 删除临时目录
        if os.path.exists(self.temp_cache_dir) and not os.listdir(self.temp_cache_dir):
            os.rmdir(self.temp_cache_dir)
    
    def test_cache_initialization(self):
        """测试缓存管理器的初始化"""
        self.assertIsNotNone(self.cache_manager)
        self.assertEqual(self.cache_manager.cache_dir, self.temp_cache_dir)
    
    def test_cache_set_and_get(self):
        """测试缓存的设置和获取"""
        # 设置缓存
        key = "test_key"
        value = "test_value"
        self.cache_manager.set_cache(key, value)
        
        # 获取缓存
        retrieved_value = self.cache_manager.get_cache(key)
        self.assertEqual(retrieved_value, value)
        
        # 获取不存在的缓存
        non_existent = self.cache_manager.get_cache("non_existent_key")
        self.assertIsNone(non_existent)
    
    def test_cache_expiry(self):
        """测试缓存的过期功能"""
        # 设置一个很快过期的缓存
        key = "expiring_key"
        value = "expiring_value"
        # 修改缓存过期时间为1秒
        self.cache_manager.cache_expiry_hours = 1/3600  # 1秒
        self.cache_manager.set_cache(key, value)
        
        # 立即获取缓存，应该存在
        retrieved_value = self.cache_manager.get_cache(key)
        self.assertEqual(retrieved_value, value)
        
        # 等待2秒后获取缓存，应该不存在
        import time
        time.sleep(2)
        expired_value = self.cache_manager.get_cache(key)
        self.assertIsNone(expired_value)
    
    def test_cache_delete(self):
        """测试缓存的删除功能"""
        # 设置缓存
        key = "delete_key"
        value = "delete_value"
        self.cache_manager.set_cache(key, value)
        
        # 删除缓存
        self.cache_manager.delete_cache(key)
        
        # 验证缓存已删除
        deleted_value = self.cache_manager.get_cache(key)
        self.assertIsNone(deleted_value)
    
    def test_cache_clear(self):
        """测试清空缓存功能"""
        # 设置多个缓存
        self.cache_manager.set_cache("key1", "value1")
        self.cache_manager.set_cache("key2", "value2")
        self.cache_manager.set_cache("key3", "value3")
        
        # 清空缓存
        self.cache_manager.clear_cache()
        
        # 验证所有缓存都已删除
        self.assertIsNone(self.cache_manager.get_cache("key1"))
        self.assertIsNone(self.cache_manager.get_cache("key2"))
        self.assertIsNone(self.cache_manager.get_cache("key3"))

if __name__ == '__main__':
    unittest.main()