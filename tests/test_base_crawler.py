import unittest
from datetime import datetime, timedelta
from base_crawler import BaseCGTNNewsCrawler

class TestBaseCGTNNewsCrawler(unittest.TestCase):
    """基础爬虫模块的单元测试"""
    
    def setUp(self):
        """测试前的准备工作"""
        self.crawler = BaseCGTNNewsCrawler()
    
    def test_parse_date(self):
        """测试日期解析功能"""
        # 测试标准格式
        date_str = "2024-07-01"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertEqual(parsed_date, datetime(2024, 7, 1))
        
        # 测试英文格式 (Oct 25, 2024)
        date_str = "Oct 25, 2024"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertEqual(parsed_date, datetime(2024, 10, 25))
        
        # 测试另一种英文格式 (October 25, 2024)
        date_str = "October 25, 2024"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertEqual(parsed_date, datetime(2024, 10, 25))
        
        # 测试ISO 8601格式
        date_str = "2024-07-01T12:00:00.000Z"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertEqual(parsed_date, datetime(2024, 7, 1, 12, 0, 0))
        
        # 测试带时间的普通格式
        date_str = "2024-07-01 12:30:45"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertEqual(parsed_date, datetime(2024, 7, 1, 12, 30, 45))
        
        # 测试无效日期
        date_str = "invalid date"
        parsed_date = self.crawler.parse_date(date_str)
        self.assertIsNone(parsed_date)
    
    def test_is_within_date_range(self):
        """测试日期范围检查功能"""
        # 测试在范围内的日期
        today = datetime.now()
        yesterday = today - timedelta(days=1)
        within_range = self.crawler.is_within_date_range(yesterday)
        self.assertTrue(within_range)
        
        # 测试超出范围的日期
        four_days_ago = today - timedelta(days=4)
        outside_range = self.crawler.is_within_date_range(four_days_ago)
        self.assertFalse(outside_range)
        
        # 测试None日期
        none_date = self.crawler.is_within_date_range(None)
        self.assertFalse(none_date)
    
    def test_is_chinese_garbage(self):
        """测试中文乱码检测功能"""
        # 正常中文
        normal_chinese = "这是一段正常的中文文本"
        self.assertFalse(self.crawler.is_likely_garbage(normal_chinese))
        
        # 乱码文本
        garbage_text = "å½“å‰ç½‘ç«™ä¸æ”¯æŒè¯¥åŠŸèƒ½"
        self.assertTrue(self.crawler.is_likely_garbage(garbage_text))
        
        # 混合文本
        mixed_text = "This is English with some garbage å½“å‰ç½‘ç«™"
        self.assertFalse(self.crawler.is_likely_garbage(mixed_text))  # 大部分是英文，不应被识别为乱码
        
        # 短文本
        short_text = "乱码"
        self.assertFalse(self.crawler.is_likely_garbage(short_text))  # 短文本不进行乱码检测
        
        # 测试英文
        english = "English text"
        self.assertFalse(self.crawler.is_likely_garbage(english))

if __name__ == '__main__':
    unittest.main()