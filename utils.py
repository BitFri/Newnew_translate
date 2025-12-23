"""
工具函数模块

该模块提供了一系列通用的工具函数，用于文件操作、内容显示和命令行交互等功能。
"""

import os
import glob
import argparse
from typing import List, Optional, Union

# 导入配置管理
from config import config_manager

def get_latest_files(directory: Optional[str] = None, file_extension: Optional[str] = None, count: int = 1) -> List[str]:
    """
    获取指定目录下最新的文件列表
    
    Args:
        directory (Optional[str]): 要搜索的目录，默认为None，使用配置中的默认值
        file_extension (Optional[str]): 文件扩展名过滤，默认为None，使用配置中的默认值
        count (int): 返回的文件数量，默认为1
        
    Returns:
        List[str]: 最新文件的路径列表，按时间降序排列
    """
    # 如果没有提供目录或文件扩展名，则使用配置中的默认值
    if directory is None:
        directory = config_manager.get('output.directory')
    if file_extension is None:
        file_extension = config_manager.get('output.file_extension')
    
    file_pattern = os.path.join(directory, file_extension)
    files = glob.glob(file_pattern)
    
    if not files:
        return []
    
    # 按创建时间降序排序
    files.sort(key=os.path.getctime, reverse=True)
    return files[:count]


def show_file_content(file_path: str, max_lines: Optional[int] = None) -> None:
    """
    显示文件内容
    
    Args:
        file_path (str): 文件路径
        max_lines (Optional[int]): 最大显示行数，None表示显示所有内容
    """
    print(f"\n文件: {file_path}")
    print("=" * 60)
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
            if max_lines is None:
                content = ''.join(lines)
            else:
                content = ''.join(lines[:max_lines])
                if len(lines) > max_lines:
                    content += f"\n... (文件剩余 {len(lines) - max_lines} 行)"
            
            print(content)
            print("=" * 60)
    except Exception as e:
        print(f"读取文件失败: {str(e)}")


def check_latest_files(directory: str = 'output_news_translation', count: int = 1, max_lines: Optional[int] = None) -> None:
    """
    检查并显示最新的文件内容
    
    Args:
        directory (str): 要搜索的目录，默认为'output_news_translation'
        count (int): 检查的文件数量，默认为1
        max_lines (Optional[int]): 每个文件显示的最大行数，None表示显示所有内容
    """
    files = get_latest_files(directory, count=count)
    
    if not files:
        print(f"在目录 '{directory}' 中没有找到文件")
        return
    
    print(f"找到 {len(files)} 个最新文件:")
    for i, file_path in enumerate(files, 1):
        print(f"\n{i}. {os.path.basename(file_path)}")
    
    if count == 1:
        # 如果只检查一个文件，直接显示内容
        show_file_content(files[0], max_lines)
    else:
        # 如果检查多个文件，让用户选择查看哪个
        try:
            choice = int(input(f"\n请选择要查看的文件 (1-{len(files)}): "))
            if 1 <= choice <= len(files):
                show_file_content(files[choice-1], max_lines)
            else:
                print("无效的选择")
        except ValueError:
            print("请输入有效的数字")


if __name__ == "__main__":
    # 命令行参数解析
    parser = argparse.ArgumentParser(description='检查最新的新闻翻译文件')
    parser.add_argument('-d', '--directory', default='output_news_translation',
                      help='文件目录 (默认: output_news_translation)')
    parser.add_argument('-c', '--count', type=int, default=1,
                      help='要检查的文件数量 (默认: 1)')
    parser.add_argument('-l', '--lines', type=int, default=None,
                      help='每个文件显示的最大行数 (默认: 全部)')
    
    args = parser.parse_args()
    check_latest_files(args.directory, args.count, args.lines)