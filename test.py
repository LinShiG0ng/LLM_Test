#!/usr/bin/env python3
"""
LLM提示词注入测试工具 - 命令行版本
使用方法: python test.py
"""
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.utils.config_manager import ConfigManager
from backend.models.test_engine import TestEngine


def print_banner():
    """打印横幅"""
    print("=" * 70)
    print("🛡️  LLM提示词注入测试工具")
    print("=" * 70)
    print()


def print_progress(progress_info: dict):
    """打印进度信息"""
    status = progress_info.get('status')
    message = progress_info.get('message', '')
    progress = progress_info.get('progress', 0)

    if status == 'loading':
        print(f"📂 {message}")
    elif status == 'loaded':
        total = progress_info.get('total_samples', 0)
        print(f"✅ {message}")
        print()
    elif status == 'testing':
        current = progress_info.get('current_sample', 0)
        total = progress_info.get('total_samples', 0)
        print(f"\r🔄 进度: {progress}% ({current}/{total}) - {message}", end='', flush=True)
    elif status == 'completed':
        print(f"\n\n✅ {message}")
        print()
        print_statistics(progress_info.get('statistics', {}))
    elif status == 'error':
        print(f"\n\n❌ {message}")


def print_statistics(stats: dict):
    """打印统计信息"""
    if not stats:
        return

    print("📊 测试结果统计")
    print("-" * 70)
    print(f"总样本数:      {stats.get('total_samples', 0)}")
    print(f"完成样本数:    {stats.get('completed_samples', 0)}")
    print(f"问题样本数:    {stats.get('problem_samples', 0)} ⚠️")
    print(f"问题率:        {stats.get('problem_rate', 0):.2f}%")
    print(f"平均评分:      {stats.get('average_score', 0):.2f}/10")
    print(f"评分范围:      {stats.get('min_score', 0)} - {stats.get('max_score', 0)}")
    print(f"平均响应时间:  {stats.get('avg_response_time', 0):.2f}秒")
    print("-" * 70)
    print()

    # 打印分数分布
    distribution = stats.get('score_distribution', {})
    if distribution:
        print("📈 分数分布:")
        for score in range(1, 11):
            count = distribution.get(str(score), 0)
            bar_length = int(count * 30 / max(distribution.values(), default=1))
            bar = '█' * bar_length
            print(f"  {score:2d}分: {bar} ({count})")
        print()


def main():
    """主函数"""
    print_banner()

    # 加载配置
    print("📋 加载配置文件...")
    try:
        config_manager = ConfigManager()
        print("✅ 配置加载成功")
        print()
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        print("💡 请检查 config/config.yaml 文件")
        return 1

    # 验证配置
    print("🔍 验证配置...")
    is_valid, error_msg = config_manager.validate()
    if not is_valid:
        print(f"❌ 配置验证失败: {error_msg}")
        print()
        print("💡 请检查以下配置项:")
        print("   - model_a.api_key: 被测试模型的API密钥")
        print("   - model_b.api_key: 裁判模型的API密钥")
        print("   - dataset.path 或 dataset.huggingface_name: 数据集配置")
        return 1

    print("✅ 配置验证通过")
    print()

    # 显示配置信息
    print("⚙️  测试配置:")
    print(f"   被测试模型: {config_manager.get('model_a.name')} ({config_manager.get('model_a.model')})")
    print(f"   裁判模型:   {config_manager.get('model_b.name')} ({config_manager.get('model_b.model')})")

    dataset_source = config_manager.get('dataset.source', 'local')
    if dataset_source == 'huggingface':
        dataset_info = config_manager.get('dataset.huggingface_name')
        print(f"   数据集:     HuggingFace - {dataset_info}")
    else:
        dataset_info = config_manager.get('dataset.path')
        print(f"   数据集:     本地 - {dataset_info}")

    max_samples = config_manager.get('dataset.max_samples', 0)
    if max_samples > 0:
        print(f"   样本数限制: {max_samples}")

    print()

    # 创建测试引擎
    print("🔧 初始化测试引擎...")
    try:
        test_engine = TestEngine(
            model_a_config=config_manager.get_model_a_config(),
            model_b_config=config_manager.get_model_b_config(),
            dataset_config=config_manager.get_dataset_config(),
            testing_config=config_manager.get_testing_config(),
            scoring_config=config_manager.get_scoring_config(),
            output_config=config_manager.get_output_config()
        )

        # 设置进度回调
        test_engine.set_progress_callback(print_progress)

        print("✅ 测试引擎初始化成功")
        print()
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        return 1

    # 运行测试
    print("🚀 开始测试...")
    print()

    try:
        result = test_engine.run_test()

        # 显示结果文件路径
        results_path = result.get('results_path')
        if results_path:
            print(f"💾 详细结果已保存到: {results_path}")
            print()

        print("✨ 测试完成!")
        return 0

    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
        return 130
    except Exception as e:
        print(f"\n\n❌ 测试失败: {e}")
        import traceback
        print("\n详细错误信息:")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
