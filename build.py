"""
SmartPick PyInstaller 打包脚本
运行: python build.py
生成: dist/SmartPick.exe
"""
import subprocess
import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

# 确保 PyInstaller 已安装
def ensure_pyinstaller():
    try:
        import PyInstaller
    except ImportError:
        print("[Build] 安装 PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

def generate_icon():
    """如果 icon.ico 不存在，用 PIL 生成一个"""
    icon_path = BASE_DIR / "assets" / "icon.ico"
    if icon_path.exists():
        return str(icon_path)

    try:
        from PIL import Image, ImageDraw

        # 生成 256x256 图标
        img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # 蓝色圆形背景
        draw.ellipse([20, 20, 236, 236], fill="#4A6CF7")

        # 白色 S 字母（简化版）
        draw.rectangle([90, 80, 166, 100], fill="white")   # 顶部横
        draw.rectangle([90, 80, 110, 130], fill="white")   # 左边竖
        draw.rectangle([90, 120, 166, 140], fill="white")  # 中间横
        draw.rectangle([146, 120, 166, 170], fill="white") # 右边竖
        draw.rectangle([90, 160, 166, 180], fill="white")  # 底部横

        # 保存为 ico
        img.save(str(icon_path), format="ICO", sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])
        print(f"[Build] 图标已生成: {icon_path}")
        return str(icon_path)
    except Exception as e:
        print(f"[Build] 无法生成图标: {e}")
        return None

def build():
    """执行 PyInstaller 打包"""
    print("=" * 50)
    print("  SmartPick 打包构建")
    print("=" * 50)

    ensure_pyinstaller()

    icon_path = generate_icon()
    icon = icon_path if icon_path else str(BASE_DIR / "assets" / "icon.ico")

    # 切换到项目根目录
    os.chdir(str(BASE_DIR))

    # PyInstaller 参数
    args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",                      # 单 exe
        "--windowed",                     # 无控制台
        "--name", "SmartPick",
        "--clean",
        "--noconfirm",
    ]

    if icon_path and os.path.exists(icon_path):
        args.extend(["--icon", icon])

    # 添加数据文件
    args.extend([
        "--add-data", f"config.json{os.pathsep}.",
        "--add-data", f"plugins{os.pathsep}plugins",
    ])

    # 隐藏导入
    args.extend([
        "--hidden-import", "pynput.keyboard._win32",
        "--hidden-import", "pynput.mouse._win32",
        "--hidden-import", "PIL._tkinter_finder",
        "--hidden-import", "sqlite3",
    ])

    # 入口文件
    args.append("main.py")

    print(f"\n[Build] 执行命令: {' '.join(args[3:])}")
    print("[Build] 开始打包，请稍候...\n")

    try:
        result = subprocess.run(args, check=True, capture_output=False)
        print(f"\n[Build] ✅ 打包成功!")
        exe_path = BASE_DIR / "dist" / "SmartPick.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"[Build] 输出文件: {exe_path}")
            print(f"[Build] 文件大小: {size_mb:.1f} MB")
    except subprocess.CalledProcessError as e:
        print(f"\n[Build] ❌ 打包失败: {e}")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(build())
