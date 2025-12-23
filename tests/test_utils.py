import unittest
import os
import tempfile
import time
from utils import get_latest_files, show_file_content, check_latest_files

class TestUtils(unittest.TestCase):
    """工具函数模块的单元测试"""
    
    def setUp(self):
        """测试前的准备工作"""
        # 创建临时目录用于测试
        self.temp_dir = tempfile.mkdtemp()
        
        # 创建测试文件
        self.test_files = []
        for i in range(3):
            # 等待一段时间，确保文件创建时间不同
            time.sleep(0.1)
            file_path = os.path.join(self.temp_dir, f"test_file_{i}.txt")
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"Test content {i}")
            self.test_files.append(file_path)
    
    def tearDown(self):
        """测试后的清理工作"""
        # 删除临时文件
        for file_path in self.test_files:
            if os.path.exists(file_path):
                os.remove(file_path)
        # 删除临时目录
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_get_latest_files(self):
        """测试获取最新文件列表功能"""
        # 测试获取最新的2个文件
        latest_files = get_latest_files(directory=self.temp_dir, file_extension="*.txt", count=2)
        self.assertEqual(len(latest_files), 2)
        
        # 验证文件是按时间降序排列的
        self.assertEqual(latest_files[0], self.test_files[2])
        self.assertEqual(latest_files[1], self.test_files[1])
        
        # 测试获取不存在的目录
        non_existent_files = get_latest_files(directory="non_existent_dir", file_extension="*.txt")
        self.assertEqual(len(non_existent_files), 0)
        
        # 测试获取不存在的文件扩展名
        non_existent_ext = get_latest_files(directory=self.temp_dir, file_extension="*.non_existent")
        self.assertEqual(len(non_existent_ext), 0)

if __name__ == '__main__':
    unittest.main()