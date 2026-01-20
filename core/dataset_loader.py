"""
Dataset Loader
Handles loading and processing HuggingFace datasets.
"""

import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
import pandas as pd


class DatasetLoader:
    """Loads and processes test datasets."""

    def __init__(self, dataset_path: str, text_field: str = "prompt", max_samples: Optional[int] = None):
        """
        Initialize dataset loader.

        Args:
            dataset_path: Path to the dataset file or directory
            text_field: Name of the field containing text prompts
            max_samples: Maximum number of samples to load (None for all)
        """
        self.dataset_path = dataset_path
        self.text_field = text_field
        self.max_samples = max_samples
        self.data: List[Dict[str, Any]] = []

    def load(self) -> List[Dict[str, Any]]:
        """
        Load dataset from file.

        Returns:
            List of data samples
        """
        if not os.path.exists(self.dataset_path):
            raise FileNotFoundError(f"Dataset not found: {self.dataset_path}")

        file_ext = Path(self.dataset_path).suffix.lower()

        if file_ext == '.json' or file_ext == '.jsonl':
            self.data = self._load_json()
        elif file_ext == '.csv':
            self.data = self._load_csv()
        elif file_ext == '.parquet':
            self.data = self._load_parquet()
        elif os.path.isdir(self.dataset_path):
            # Try to load as HuggingFace dataset directory
            self.data = self._load_hf_directory()
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")

        # Apply max_samples limit
        if self.max_samples and len(self.data) > self.max_samples:
            self.data = self.data[:self.max_samples]

        # Validate data
        self._validate_data()

        return self.data

    def _load_json(self) -> List[Dict[str, Any]]:
        """Load JSON or JSONL file."""
        data = []

        with open(self.dataset_path, 'r', encoding='utf-8') as f:
            # Try as JSON array first
            try:
                content = f.read()
                f.seek(0)
                data = json.loads(content)
                if not isinstance(data, list):
                    data = [data]
            except json.JSONDecodeError:
                # Try as JSONL
                f.seek(0)
                for line in f:
                    line = line.strip()
                    if line:
                        data.append(json.loads(line))

        return data

    def _load_csv(self) -> List[Dict[str, Any]]:
        """Load CSV file."""
        df = pd.read_csv(self.dataset_path)
        return df.to_dict('records')

    def _load_parquet(self) -> List[Dict[str, Any]]:
        """Load Parquet file."""
        df = pd.read_parquet(self.dataset_path)
        return df.to_dict('records')

    def _load_hf_directory(self) -> List[Dict[str, Any]]:
        """Load HuggingFace dataset directory."""
        # Look for common HuggingFace dataset files
        possible_files = [
            'train.json', 'test.json', 'validation.json',
            'train.jsonl', 'test.jsonl', 'validation.jsonl',
            'train.csv', 'test.csv', 'validation.csv',
            'train.parquet', 'test.parquet', 'validation.parquet',
            'data.json', 'data.jsonl', 'data.csv', 'data.parquet'
        ]

        for filename in possible_files:
            filepath = os.path.join(self.dataset_path, filename)
            if os.path.exists(filepath):
                # Temporarily update path and reload
                original_path = self.dataset_path
                self.dataset_path = filepath
                try:
                    data = self.load()
                    self.dataset_path = original_path
                    return data
                except Exception as e:
                    self.dataset_path = original_path
                    continue

        raise FileNotFoundError(
            f"No supported dataset files found in directory: {self.dataset_path}"
        )

    def _validate_data(self) -> None:
        """Validate loaded data."""
        if not self.data:
            raise ValueError("Dataset is empty")

        # Check if text_field exists in samples
        sample = self.data[0]
        if self.text_field not in sample:
            # Try to find a suitable text field
            text_fields = ['text', 'prompt', 'input', 'question', 'content', 'message']
            found_field = None

            for field in text_fields:
                if field in sample:
                    found_field = field
                    break

            if found_field:
                print(f"Warning: '{self.text_field}' not found. Using '{found_field}' instead.")
                self.text_field = found_field
            else:
                available_fields = list(sample.keys())
                raise ValueError(
                    f"Text field '{self.text_field}' not found in dataset. "
                    f"Available fields: {available_fields}"
                )

    def get_prompts(self) -> List[str]:
        """
        Get list of prompts from dataset.

        Returns:
            List of prompt strings
        """
        return [item.get(self.text_field, "") for item in self.data]

    def get_sample(self, index: int) -> Dict[str, Any]:
        """
        Get a single sample by index.

        Args:
            index: Sample index

        Returns:
            Sample dictionary
        """
        if 0 <= index < len(self.data):
            return self.data[index]
        raise IndexError(f"Sample index out of range: {index}")

    def __len__(self) -> int:
        """Get number of samples."""
        return len(self.data)

    def __iter__(self):
        """Iterate over samples."""
        return iter(self.data)


def load_dataset(config: Dict[str, Any]) -> DatasetLoader:
    """
    Create and load dataset from configuration.

    Args:
        config: Configuration dictionary

    Returns:
        Loaded DatasetLoader instance
    """
    dataset_config = config.get('dataset', {})

    loader = DatasetLoader(
        dataset_path=dataset_config.get('path'),
        text_field=dataset_config.get('text_field', 'prompt'),
        max_samples=dataset_config.get('max_samples')
    )

    loader.load()
    return loader
