#!/usr/bin/env python3
"""
LLM Prompt Injection Tester - 启动脚本
"""
import sys
import uvicorn
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.utils.config_manager import ConfigManager


def main():
    """主函数"""
    print("=" * 60)
    print("🛡️  LLM提示词注入测试工具")
    print("=" * 60)
    print()

    # 加载配置
    try:
        config_manager = ConfigManager()
        web_config = config_manager.get_web_config()
        host = web_config.get('host', '0.0.0.0')
        port = web_config.get('port', 8080)
        debug = web_config.get('debug', False)
    except Exception as e:
        print(f"⚠️  警告: 无法加载配置文件，使用默认设置")
        print(f"   错误信息: {e}")
        print()
        host = '0.0.0.0'
        port = 8080
        debug = False

    print(f"📡 启动Web服务...")
    print(f"   地址: http://{host}:{port}")
    print(f"   调试模式: {'开启' if debug else '关闭'}")
    print()
    print("💡 提示:")
    print("   1. 在浏览器中打开上述地址")
    print("   2. 配置模型API和数据集路径")
    print("   3. 点击'开始测试'启动测试")
    print("   4. 按 Ctrl+C 停止服务")
    print()
    print("=" * 60)
    print()

    # 启动服务
    try:
        uvicorn.run(
            "backend.api.server:app",
            host=host,
            port=port,
            reload=debug,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\n👋 服务已停止")
    except Exception as e:
        print(f"\n\n❌ 启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
