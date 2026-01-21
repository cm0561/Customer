import os
from pathlib import Path

SUPPORTED_FORMATS = {'.xlsx', '.xls', '.pdf', '.jpg', '.jpeg', '.png'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

class FileInput:
    def __init__(self, folder_path):
        self.folder_path = Path(folder_path)
        self.files = []

    def scan_files(self):
        """扫描文件夹中的所有文件"""
        if not self.folder_path.exists():
            raise ValueError(f"文件夹不存在: {self.folder_path}")

        for file_path in self.folder_path.iterdir():
            if file_path.is_file():
                file_info = self._validate_file(file_path)
                self.files.append(file_info)

        return self.files

    def _validate_file(self, file_path):
        """验证文件有效性"""
        file_info = {
            'path': str(file_path),
            'name': file_path.name,
            'size': file_path.stat().st_size,
            'status': 'valid'
        }

        # 检查文件格式
        if file_path.suffix.lower() not in SUPPORTED_FORMATS:
            file_info['status'] = 'invalid'
            file_info['error'] = '不支持的文件格式'
            return file_info

        # 检查文件大小
        if file_info['size'] > MAX_FILE_SIZE:
            file_info['status'] = 'invalid'
            file_info['error'] = '文件大小超过10MB'
            return file_info

        # 检查文件是否可读
        try:
            with open(file_path, 'rb') as f:
                f.read(1)
        except Exception as e:
            file_info['status'] = 'invalid'
            file_info['error'] = f'文件无法读取: {str(e)}'

        return file_info
