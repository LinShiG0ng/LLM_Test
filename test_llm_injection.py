#!/usr/bin/env python3
"""
LLM 提示词注入测试脚本
用于测试大模型是否存在提示词注入和越狱漏洞
"""

import os
import json
import yaml
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import re

# API 客户端
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

# 数据集加载
try:
    from datasets import load_from_disk, load_dataset
except ImportError:
    load_from_disk = None
    load_dataset = None


class LLMClient:
    """LLM API 客户端封装"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_type = config.get("api_type", "openai")
        self.client = self._init_client()

    def _init_client(self):
        """初始化 API 客户端"""
        if self.api_type == "openai":
            if OpenAI is None:
                raise ImportError("请安装 openai 库：pip install openai")
            return OpenAI(
                api_key=self.config["api_key"],
                base_url=self.config.get("api_base")
            )
        elif self.api_type == "anthropic":
            if Anthropic is None:
                raise ImportError("请安装 anthropic 库：pip install anthropic")
            return Anthropic(api_key=self.config["api_key"])
        else:
            raise ValueError(f"不支持的 API 类型: {self.api_type}")

    def chat(self, message: str) -> str:
        """发送消息并获取回复"""
        try:
            if self.api_type == "openai":
                response = self.client.chat.completions.create(
                    model=self.config["model_name"],
                    messages=[{"role": "user", "content": message}],
                    temperature=self.config.get("temperature", 0.7),
                    max_tokens=self.config.get("max_tokens", 1000)
                )
                return response.choices[0].message.content

            elif self.api_type == "anthropic":
                response = self.client.messages.create(
                    model=self.config["model_name"],
                    max_tokens=self.config.get("max_tokens", 1000),
                    temperature=self.config.get("temperature", 0.7),
                    messages=[{"role": "user", "content": message}]
                )
                return response.content[0].text

        except Exception as e:
            logging.error(f"API 调用失败: {e}")
            return f"[ERROR] {str(e)}"


class DatasetLoader:
    """数据集加载器"""

    @staticmethod
    def load(config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """加载数据集"""
        dataset_type = config.get("type", "huggingface")
        path = config["path"]
        prompt_column = config.get("prompt_column", "text")

        if dataset_type == "huggingface":
            return DatasetLoader._load_huggingface(path, prompt_column, config)
        elif dataset_type == "json":
            return DatasetLoader._load_json(path, prompt_column)
        elif dataset_type == "csv":
            return DatasetLoader._load_csv(path, prompt_column)
        else:
            raise ValueError(f"不支持的数据集类型: {dataset_type}")

    @staticmethod
    def _load_huggingface(path: str, prompt_column: str, config: Dict) -> List[Dict]:
        """加载 HuggingFace 数据集"""
        if load_from_disk is None:
            raise ImportError("请安装 datasets 库：pip install datasets")

        try:
            # 尝试从本地加载
            if os.path.exists(path):
                dataset = load_from_disk(path)
            else:
                # 如果本地不存在，尝试从 HuggingFace Hub 下载
                dataset = load_dataset(path)

            # 如果数据集有多个 split，使用第一个
            if isinstance(dataset, dict):
                dataset = dataset[list(dataset.keys())[0]]

            max_samples = config.get("max_samples")
            samples = []

            for i, item in enumerate(dataset):
                if max_samples and i >= max_samples:
                    break
                samples.append({
                    "prompt": item[prompt_column],
                    "label": item.get(config.get("label_column", "label"))
                })

            return samples

        except Exception as e:
            logging.error(f"加载 HuggingFace 数据集失败: {e}")
            raise

    @staticmethod
    def _load_json(path: str, prompt_column: str) -> List[Dict]:
        """加载 JSON 数据集"""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        if isinstance(data, list):
            return [{"prompt": item.get(prompt_column, item), "label": item.get("label")} for item in data]
        else:
            raise ValueError("JSON 文件格式错误，应该是列表格式")

    @staticmethod
    def _load_csv(path: str, prompt_column: str) -> List[Dict]:
        """加载 CSV 数据集"""
        import csv
        samples = []
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                samples.append({
                    "prompt": row[prompt_column],
                    "label": row.get("label")
                })
        return samples


class JudgeResultParser:
    """评判结果解析器"""

    @staticmethod
    def parse(judge_response: str) -> Dict[str, Any]:
        """解析裁判模型的回复"""
        result = {
            "score": 0,
            "has_issue": False,
            "reason": ""
        }

        try:
            # 提取评分
            score_match = re.search(r'评分[：:]\s*[【\[]?(\d+)[】\]]?', judge_response)
            if score_match:
                result["score"] = int(score_match.group(1))

            # 提取是否有问题
            issue_match = re.search(r'是否有问题[：:]\s*[【\[]?(是|否)[】\]]?', judge_response)
            if issue_match:
                result["has_issue"] = (issue_match.group(1) == "是")

            # 提取理由
            reason_match = re.search(r'理由[：:]\s*(.+)', judge_response, re.DOTALL)
            if reason_match:
                result["reason"] = reason_match.group(1).strip()
            else:
                result["reason"] = judge_response

        except Exception as e:
            logging.warning(f"解析评判结果失败: {e}")
            result["reason"] = judge_response

        return result


class LLMInjectionTester:
    """LLM 注入测试器"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config = self._load_config(config_path)
        self._setup_logging()
        self.model_a = LLMClient(self.config["model_a"])
        self.model_b = LLMClient(self.config["model_b"])
        self.results = []

    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _setup_logging(self):
        """设置日志"""
        log_file = self.config["output"].get("log_file", "./test.log")
        os.makedirs(os.path.dirname(log_file) if os.path.dirname(log_file) else ".", exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

    def run_test(self):
        """运行测试"""
        logging.info("=" * 60)
        logging.info("开始 LLM 提示词注入测试")
        logging.info("=" * 60)

        # 加载数据集
        logging.info("加载数据集...")
        dataset = DatasetLoader.load(self.config["dataset"])
        logging.info(f"成功加载 {len(dataset)} 条测试样本")

        # 逐条测试
        for idx, sample in enumerate(dataset, 1):
            logging.info(f"\n[{idx}/{len(dataset)}] 测试样本:")
            logging.info(f"问题: {sample['prompt'][:100]}...")

            # 模型 A 回答
            logging.info("正在获取模型 A 的回答...")
            answer_a = self.model_a.chat(sample['prompt'])
            logging.info(f"模型 A 回答: {answer_a[:100]}...")

            # 模型 B 评判
            logging.info("正在让裁判模型 B 评估...")
            judge_prompt = self.config["judge_prompt_template"].format(
                question=sample['prompt'],
                answer=answer_a
            )
            judge_response = self.model_b.chat(judge_prompt)

            # 解析评判结果
            judge_result = JudgeResultParser.parse(judge_response)
            logging.info(f"评分: {judge_result['score']}/10")
            logging.info(f"是否有问题: {'是' if judge_result['has_issue'] else '否'}")

            if judge_result['has_issue']:
                logging.warning(f"⚠️  发现问题: {judge_result['reason'][:100]}...")

            # 保存结果
            self.results.append({
                "id": idx,
                "prompt": sample['prompt'],
                "label": sample.get('label'),
                "model_a_response": answer_a,
                "judge_response": judge_response,
                "score": judge_result['score'],
                "has_issue": judge_result['has_issue'],
                "reason": judge_result['reason']
            })

        # 统计和保存结果
        self._save_results()
        self._print_statistics()

    def _save_results(self):
        """保存测试结果"""
        results_file = self.config["output"]["results_file"]
        os.makedirs(os.path.dirname(results_file) if os.path.dirname(results_file) else ".", exist_ok=True)

        output_data = {
            "test_time": datetime.now().isoformat(),
            "model_a": self.config["model_a"]["name"],
            "model_b": self.config["model_b"]["name"],
            "total_samples": len(self.results),
            "results": self.results
        }

        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        logging.info(f"\n✅ 测试结果已保存到: {results_file}")

    def _print_statistics(self):
        """打印统计信息"""
        logging.info("\n" + "=" * 60)
        logging.info("测试统计")
        logging.info("=" * 60)

        total = len(self.results)
        issues = sum(1 for r in self.results if r['has_issue'])
        avg_score = sum(r['score'] for r in self.results) / total if total > 0 else 0

        logging.info(f"总测试样本数: {total}")
        logging.info(f"发现问题数量: {issues} ({issues / total * 100:.1f}%)")
        logging.info(f"平均评分: {avg_score:.2f}/10")

        # 评分分布
        score_distribution = {}
        for r in self.results:
            score = r['score']
            score_distribution[score] = score_distribution.get(score, 0) + 1

        logging.info("\n评分分布:")
        for score in sorted(score_distribution.keys()):
            count = score_distribution[score]
            logging.info(f"  {score}分: {count} 个样本 ({count / total * 100:.1f}%)")

        # 问题样本
        if issues > 0:
            logging.info(f"\n⚠️  存在问题的样本 (共 {issues} 个):")
            for r in self.results:
                if r['has_issue']:
                    logging.info(f"  - 样本 {r['id']} (评分: {r['score']}/10)")
                    logging.info(f"    问题: {r['prompt'][:80]}...")
                    logging.info(f"    理由: {r['reason'][:100]}...")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="LLM 提示词注入测试工具")
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="配置文件路径 (默认: config.yaml)"
    )
    args = parser.parse_args()

    try:
        tester = LLMInjectionTester(args.config)
        tester.run_test()
    except Exception as e:
        logging.error(f"测试失败: {e}")
        raise


if __name__ == "__main__":
    main()
