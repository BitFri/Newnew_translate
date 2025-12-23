import os
import json
import hashlib
from datetime import datetime, timedelta
import pickle

# 导入日志系统
from logger import info, warning, error


class CacheManager:
    """
    缓存管理器类，用于缓存网络请求响应，减少重复请求
    """
    
    def __init__(self, cache_dir='cache', max_cache_size=500, cache_expiry_hours=24):
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存目录
            max_cache_size: 最大缓存文件数量
            cache_expiry_hours: 缓存过期时间（小时）
        """
        self.cache_dir = cache_dir
        self.max_cache_size = max_cache_size
        self.cache_expiry_hours = cache_expiry_hours
        
        # 创建缓存目录
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # 缓存索引文件
        self.cache_index_file = os.path.join(self.cache_dir, 'cache_index.json')
        self._load_cache_index()
    
    def _load_cache_index(self):
        """加载缓存索引"""
        try:
            if os.path.exists(self.cache_index_file):
                with open(self.cache_index_file, 'r', encoding='utf-8') as f:
                    self.cache_index = json.load(f)
            else:
                self.cache_index = {}
        except Exception as e:
            error(f"加载缓存索引失败: {e}")
            self.cache_index = {}
    
    def _save_cache_index(self):
        """保存缓存索引"""
        try:
            with open(self.cache_index_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache_index, f, indent=2, ensure_ascii=False)
        except Exception as e:
            error(f"保存缓存索引失败: {e}")
    
    def _get_cache_filename(self, url):
        """根据URL生成缓存文件名"""
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        return os.path.join(self.cache_dir, f"{url_hash}.pkl")
    
    def _is_cache_expired(self, cache_info):
        """检查缓存是否过期"""
        if 'timestamp' not in cache_info:
            return True
        
        cache_time = datetime.fromisoformat(cache_info['timestamp'])
        expiry_time = cache_time + timedelta(hours=self.cache_expiry_hours)
        
        return datetime.now() > expiry_time
    
    def _cleanup_old_cache(self):
        """清理过期的缓存文件"""
        expired_keys = []
        for url, cache_info in self.cache_index.items():
            if self._is_cache_expired(cache_info):
                expired_keys.append(url)
        
        # 删除过期缓存
        for url in expired_keys:
            self.delete_cache(url)
        
        # 如果缓存数量仍然超过限制，删除最旧的缓存
        if len(self.cache_index) > self.max_cache_size:
            # 按时间戳排序，删除最旧的缓存
            sorted_cache = sorted(self.cache_index.items(), key=lambda x: x[1]['timestamp'])
            for url, _ in sorted_cache[:len(self.cache_index) - self.max_cache_size]:
                self.delete_cache(url)
    
    def get_cache(self, url):
        """
        获取URL的缓存内容
        
        Args:
            url: 要获取缓存的URL
            
        Returns:
            缓存的响应内容，如果缓存不存在或已过期则返回None
        """
        if url not in self.cache_index:
            return None
        
        # 检查缓存是否过期
        if self._is_cache_expired(self.cache_index[url]):
            self.delete_cache(url)
            return None
        
        # 读取缓存文件
        cache_filename = self._get_cache_filename(url)
        try:
            with open(cache_filename, 'rb') as f:
                cached_data = pickle.load(f)
            info(f"已从缓存加载: {url}")
            return cached_data
        except Exception as e:
            error(f"读取缓存失败: {e}")
            self.delete_cache(url)
            return None
    
    def set_cache(self, url, response_content):
        """
        设置URL的缓存内容
        
        Args:
            url: 要缓存的URL
            response_content: 要缓存的响应内容
        """
        # 检查缓存目录大小
        self._cleanup_old_cache()
        
        # 保存缓存数据
        cache_filename = self._get_cache_filename(url)
        try:
            with open(cache_filename, 'wb') as f:
                pickle.dump(response_content, f)
            
            # 更新缓存索引
            self.cache_index[url] = {
                'timestamp': datetime.now().isoformat(),
                'size': len(response_content) if isinstance(response_content, bytes) else len(str(response_content))
            }
            self._save_cache_index()
            info(f"已缓存响应: {url}")
        except Exception as e:
            error(f"保存缓存失败: {e}")
    
    def delete_cache(self, url):
        """
        删除URL的缓存
        
        Args:
            url: 要删除缓存的URL
        """
        if url in self.cache_index:
            cache_filename = self._get_cache_filename(url)
            try:
                if os.path.exists(cache_filename):
                    os.remove(cache_filename)
            except Exception as e:
                error(f"删除缓存文件失败: {e}")
            
            # 从索引中删除
            del self.cache_index[url]
            self._save_cache_index()
    
    def clear_cache(self):
        """清空所有缓存"""
        try:
            # 删除所有缓存文件
            for filename in os.listdir(self.cache_dir):
                if filename != 'cache_index.json':
                    file_path = os.path.join(self.cache_dir, filename)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
            
            # 清空索引
            self.cache_index = {}
            self._save_cache_index()
            info("所有缓存已清空")
        except Exception as e:
            error(f"清空缓存失败: {e}")


# 创建全局缓存管理器实例
cache_manager = CacheManager()