"""
数据分析 Agent Demo — CLI 入口（直接模式）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import warmup, run_direct_analysis

def print_banner(model_name):
    model_label = "Qwen (效率优先)" if "qwen" in model_name else "DeepSeek (深度理解)"
    print("""
╔══════════════════════════════════════════╗
║       数据分析 Agent Demo v0.1          ║
║   自然语言 → SQL → 数据 → 答案          ║
║   模型: {model_label}                   ║
╚══════════════════════════════════════════╝
    """.format(model_label=model_label))

def main():
    model_name = os.getenv("AGENT_MODEL", "qwen2.5:3b")
    print_banner(model_name)
    
    warmup(model_name)
    print()
    print("💬 输入您的问题（输入 'exit' 退出, 'model' 切换模型）")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\n👉 ").strip()
            if not user_input:
                continue
            if user_input.lower() == "exit":
                print("👋 再见！")
                break
            if user_input.lower() == "model":
                if "qwen" in model_name:
                    model_name = "deepseek-r1:14b"
                else:
                    model_name = "qwen2.5:3b"
                print(f"🔄 切换到: {model_name}")
                warmup(model_name)
                continue
            
            print(f"\n🤔 思考中...")
            answer = run_direct_analysis(model_name, user_input)
            print(f"\n💎 {answer}")
            print("-" * 50)
            
        except KeyboardInterrupt:
            print("\n👋 再见！")
            break
        except Exception as e:
            print(f"❌ 错误: {e}")

if __name__ == "__main__":
    main()
