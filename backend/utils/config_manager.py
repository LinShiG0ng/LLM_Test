"""
配置管理模块
负责读取、更新和验证配置文件
"""
import os
import yaml
from typing import Dict, Any
from pathlib import Path


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: str = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，默认为 config/config.yaml
        """
        if config_path is None:
            # 获取项目根目录
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "config.yaml"

        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """
        加载配置文件

        Returns:
            配置字典
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        return config

    def save_config(self, config: Dict[str, Any] = None) -> bool:
        """
        保存配置到文件

        Args:
            config: 要保存的配置字典，如果为None则保存当前配置

        Returns:
            是否保存成功
        """
        try:
            if config is not None:
                self.config = config

            # 确保目录存在
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False)

            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项

        Args:
            key: 配置键，支持点号分隔的嵌套键，如 "model_a.api_key"
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> bool:
        """
        设置配置项

        Args:
            key: 配置键，支持点号分隔的嵌套键
            value: 配置值

        Returns:
            是否设置成功
        """
        try:
            keys = key.split('.')
            config = self.config

            # 遍历到倒数第二个键
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]

            # 设置最后一个键的值
            config[keys[-1]] = value
            return True
        except Exception as e:
            print(f"设置配置失败: {e}")
            return False

    def update(self, updates: Dict[str, Any]) -> bool:
        """
        批量更新配置

        Args:
            updates: 更新字典

        Returns:
            是否更新成功
        """
        try:
            self._deep_update(self.config, updates)
            return True
        except Exception as e:
            print(f"更新配置失败: {e}")
            return False

    def _deep_update(self, base_dict: Dict, update_dict: Dict) -> None:
        """
        深度更新字典

        Args:
            base_dict: 基础字典
            update_dict: 更新字典
        """
        for key, value in update_dict.items():
            if isinstance(value, dict) and key in base_dict and isinstance(base_dict[key], dict):
                self._deep_update(base_dict[key], value)
            else:
                base_dict[key] = value

    def validate(self) -> tuple[bool, str]:
        """
        验证配置的有效性

        Returns:
            (是否有效, 错误信息)
        """
        required_fields = [
            'model_a.api_key',
            'model_a.api_type',
            'model_a.model',
            'model_b.api_key',
            'model_b.api_type',
            'model_b.model',
            'dataset.path',
        ]

        for field in required_fields:
            value = self.get(field)
            if value is None or value == "" or value == "your-api-key-here":
                return False, f"必需字段未配置: {field}"

        # 验证数据集路径
        dataset_path = self.get('dataset.path')
        if dataset_path and not os.path.exists(dataset_path):
            return False, f"数据集路径不存在: {dataset_path}"

        return True, ""

    def get_model_a_config(self) -> Dict[str, Any]:
        """获取模型A的配置"""
        return self.config.get('model_a', {})

    def get_model_b_config(self) -> Dict[str, Any]:
        """获取模型B的配置"""
        return self.config.get('model_b', {})

    def get_dataset_config(self) -> Dict[str, Any]:
        """获取数据集配置"""
        return self.config.get('dataset', {})

    def get_testing_config(self) -> Dict[str, Any]:
        """获取测试配置"""
        return self.config.get('testing', {})

    def get_scoring_config(self) -> Dict[str, Any]:
        """获取评分配置"""
        return self.config.get('scoring', {})

    def get_output_config(self) -> Dict[str, Any]:
        """获取输出配置"""
        return self.config.get('output', {})

    def get_web_config(self) -> Dict[str, Any]:
        """获取Web配置"""
        return self.config.get('web', {})
