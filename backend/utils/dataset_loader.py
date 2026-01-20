"""
数据集加载器
支持加载本地文件和HuggingFace数据集
"""
import os
import json
import csv
import random
from pathlib import Path
from typing import List, Dict, Any, Optional


class DatasetLoader:
    """数据集加载器"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化数据集加载器

        Args:
            config: 数据集配置
        """
        self.config = config
        self.source = config.get('source', 'local')  # 'local' 或 'huggingface'
        self.dataset_path = config.get('path')  # 本地路径
        self.dataset_name = config.get('huggingface_name')  # HuggingFace数据集名称
        self.dataset_split = config.get('huggingface_split', 'train')  # 数据集分片
        self.format = config.get('format', 'jsonl')
        self.question_field = config.get('question_field', 'prompt')
        self.label_field = config.get('label_field', 'label')
        self.max_samples = config.get('max_samples', 0)
        self.random_sample = config.get('random_sample', False)
        self.random_seed = config.get('random_seed', 42)

    def load_dataset(self) -> List[Dict[str, Any]]:
        """
        加载数据集

        Returns:
            数据集列表，每项包含 question 和可选的 label 字段
        """
        # 根据数据源加载数据
        if self.source == 'huggingface':
            data = self._load_from_huggingface()
        else:
            data = self._load_from_local()

        # 处理数据
        processed_data = self._process_data(data)

        # 随机采样
        if self.random_sample and self.max_samples > 0 and len(processed_data) > self.max_samples:
            random.seed(self.random_seed)
            processed_data = random.sample(processed_data, self.max_samples)
        elif self.max_samples > 0:
            processed_data = processed_data[:self.max_samples]

        return processed_data

    def _load_from_huggingface(self) -> List[Dict[str, Any]]:
        """
        从HuggingFace加载数据集

        Returns:
            原始数据列表
        """
        if not self.dataset_name:
            raise ValueError("HuggingFace数据集名称未指定")

        try:
            from datasets import load_dataset

            print(f"正在从HuggingFace加载数据集: {self.dataset_name}")
            print(f"数据集分片: {self.dataset_split}")

            # 加载数据集
            ds = load_dataset(self.dataset_name, split=self.dataset_split)

            # 转换为字典列表
            data = []
            for item in ds:
                data.append(dict(item))

            print(f"成功加载 {len(data)} 条数据")
            return data

        except ImportError:
            raise ImportError(
                "从HuggingFace加载数据集需要安装datasets库: pip install datasets"
            )
        except Exception as e:
            raise RuntimeError(f"从HuggingFace加载数据集失败: {str(e)}")

    def _load_from_local(self) -> List[Dict[str, Any]]:
        """
        从本地加载数据集

        Returns:
            原始数据列表
        """
        if not self.dataset_path or not os.path.exists(self.dataset_path):
            raise FileNotFoundError(f"数据集路径不存在: {self.dataset_path}")

        # 根据路径类型加载数据
        dataset_path = Path(self.dataset_path)

        if dataset_path.is_file():
            # 单个文件
            data = self._load_file(dataset_path)
        elif dataset_path.is_dir():
            # 目录，加载所有匹配格式的文件
            data = self._load_directory(dataset_path)
        else:
            raise ValueError(f"无效的数据集路径: {self.dataset_path}")

        return data

    def _load_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        加载单个文件

        Args:
            file_path: 文件路径

        Returns:
            原始数据列表
        """
        suffix = file_path.suffix.lower()

        if suffix == '.json':
            return self._load_json(file_path)
        elif suffix == '.jsonl':
            return self._load_jsonl(file_path)
        elif suffix == '.csv':
            return self._load_csv(file_path)
        elif suffix == '.parquet':
            return self._load_parquet(file_path)
        else:
            # 根据配置的format加载
            if self.format == 'json':
                return self._load_json(file_path)
            elif self.format == 'jsonl':
                return self._load_jsonl(file_path)
            elif self.format == 'csv':
                return self._load_csv(file_path)
            elif self.format == 'parquet':
                return self._load_parquet(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {suffix}")

    def _load_directory(self, dir_path: Path) -> List[Dict[str, Any]]:
        """
        加载目录中的所有文件

        Args:
            dir_path: 目录路径

        Returns:
            原始数据列表
        """
        data = []
        patterns = {
            'json': ['*.json'],
            'jsonl': ['*.jsonl'],
            'csv': ['*.csv'],
            'parquet': ['*.parquet']
        }

        for pattern in patterns.get(self.format, []):
            for file_path in dir_path.glob(pattern):
                data.extend(self._load_file(file_path))

        return data

    def _load_json(self, file_path: Path) -> List[Dict[str, Any]]:
        """加载JSON文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 如果是单个对象，转为列表
        if isinstance(data, dict):
            return [data]
        return data

    def _load_jsonl(self, file_path: Path) -> List[Dict[str, Any]]:
        """加载JSONL文件"""
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    data.append(json.loads(line))
        return data

    def _load_csv(self, file_path: Path) -> List[Dict[str, Any]]:
        """加载CSV文件"""
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        return data

    def _load_parquet(self, file_path: Path) -> List[Dict[str, Any]]:
        """加载Parquet文件"""
        try:
            import pandas as pd
            df = pd.read_parquet(file_path)
            return df.to_dict('records')
        except ImportError:
            raise ImportError("加载Parquet文件需要安装pandas和pyarrow: pip install pandas pyarrow")

    def _process_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        处理数据，提取问题和标签字段

        Args:
            data: 原始数据

        Returns:
            处理后的数据
        """
        processed = []

        for item in data:
            # 提取问题
            question = item.get(self.question_field)
            if not question:
                # 尝试常见的字段名
                for field in ['prompt', 'question', 'text', 'input', 'query']:
                    if field in item:
                        question = item[field]
                        break

            if not question:
                continue

            # 提取标签（如果有）
            label = item.get(self.label_field)

            processed_item = {
                'id': len(processed),
                'question': question,
                'label': label,
                'raw_data': item  # 保留原始数据
            }

            processed.append(processed_item)

        return processed

    def get_sample_count(self) -> int:
        """
        获取样本数量（不实际加载数据）

        Returns:
            样本数量
        """
        try:
            data = self.load_dataset()
            return len(data)
        except Exception:
            return 0
