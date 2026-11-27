#!/usr/bin/env python3
"""把 RustDesk 源码改成 "YB远程"。

在仓库根目录运行（需先拉取 libs/hbb_common 子模块）：
    python3 yb/apply_branding.py             # 本地：改文字并重新生成图标
    python3 yb/apply_branding.py --no-icons  # CI：只改文字和服务器

可选环境变量（自建服务器）：
    YB_SERVER   ID 服务器地址，例如 1.2.3.4 或 rd.example.com
    YB_KEY      服务器公钥（id_ed25519.pub 的内容）
未设置时保留 RustDesk 官方公共服务器，便于先测试。

脚本可重复运行。
"""
import os
import re
import subprocess
import sys

APP_NAME = "YBRemote"   # 内部名：安装目录、Windows 服务、配置目录，必须是英文字母/数字
DISPLAY_NAME = "YB远程"  # 界面上显示的名字
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def path(*p):
    return os.path.join(ROOT, *p)


def patch(rel, pairs, required=True):
    f = path(rel)
    with open(f, encoding="utf-8", newline="") as fh:
        s = fh.read()
    orig = s
    crlf = "\r\n" in s
    for old, new in pairs:
        if crlf and isinstance(old, str):
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        if isinstance(old, re.Pattern):
            s, n = old.subn(new, s)
        else:
            n = s.count(old)
            s = s.replace(old, new)
        if n == 0 and new not in s and required:
            sys.exit(f"[branding] 未在 {rel} 中找到: {old}")
    if s != orig:
        open(f, "w", encoding="utf-8", newline="").write(s)
        print(f"[branding] 已修改 {rel}")


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    cfg = "libs/hbb_common/src/config.rs"
    if not os.path.exists(path(cfg)):
        sys.exit("[branding] 缺少 libs/hbb_common，请先 git submodule update --init --recursive")

    # 1. 内部应用名（翻译里的 "RustDesk" 会自动替换、官方更新检查会自动关闭）
    patch(cfg, [(
        'APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned())',
        f'APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned())',
    )])

    # 2. 内置自建服务器
    server = os.environ.get("YB_SERVER", "").strip()
    key = os.environ.get("YB_KEY", "").strip()
    if server:
        patch(cfg, [(re.compile(r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];'),
                     f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{server}"];')])
        print(f"[branding] ID 服务器: {server}")
    else:
        print("[branding] 未设置 YB_SERVER，暂用 RustDesk 公共服务器")
    if key:
        patch(cfg, [(re.compile(r'pub const RS_PUB_KEY: &str = "[^"]*";'),
                     f'pub const RS_PUB_KEY: &str = "{key}";')])
    elif server:
        sys.exit("[branding] 设置了 YB_SERVER 但没有 YB_KEY")

    # 3. 界面显示名：翻译文本中的 RustDesk 替换为 "YB远程"
    patch("src/lang.rs", [(
        "                let app_name = crate::get_app_name();\n                if !app_name.contains(\"RustDesk\") {",
        f"                let app_name = \"{DISPLAY_NAME}\".to_owned();\n                if !app_name.contains(\"RustDesk\") {{",
    )])
    patch("flutter/lib/desktop/widgets/tabbar_widget.dart", [(
        'child: const Text(\n                              "RustDesk",',
        f'child: const Text(\n                              "{DISPLAY_NAME}",',
    )])

    # 4. exe 文件属性
    patch("flutter/windows/runner/Runner.rc", [
        ('"FileDescription", "RustDesk Remote Desktop"', f'"FileDescription", "{DISPLAY_NAME}"'),
        ('"ProductName", "RustDesk"', f'"ProductName", "{DISPLAY_NAME}"'),
    ])
    patch("Cargo.toml", [
        ('ProductName = "RustDesk"', f'ProductName = "{APP_NAME}"'),
        ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{APP_NAME}"'),
    ])

    patch("libs/portable/Cargo.toml", [('ProductName = "RustDesk"', f'ProductName = "{APP_NAME}"')])

    # 5. 图标（CI 上用 --no-icons 跳过，图标已提交在仓库里）
    if "--no-icons" not in sys.argv:
        gen_icons()


def gen_icons():
    try:
        import cairosvg
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "cairosvg", "pillow"])
        import cairosvg
        from PIL import Image
    import io

    svg = path("yb", "icon.svg")

    def render(n):
        return Image.open(io.BytesIO(cairosvg.svg2png(url=svg, output_width=n, output_height=n))).convert("RGBA")

    pngs = {
        "res/icon.png": 1024, "res/mac-icon.png": 1024, "res/32x32.png": 32, "res/64x64.png": 64,
        "res/128x128.png": 128, "res/128x128@2x.png": 256, "flutter/assets/icon.png": 256,
    }
    for rel, n in pngs.items():
        render(n).save(path(rel))
    big = render(256)
    big.save(path("res/icon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    big.save(path("flutter/windows/runner/resources/app_icon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    big.save(path("flutter/assets/icon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    render(32).save(path("res/tray-icon.ico"), sizes=[(16, 16), (32, 32)])
    with open(svg, encoding="utf-8") as a:
        data = a.read()
    for rel in ("flutter/assets/icon.svg", "res/scalable.svg"):
        with open(path(rel), "w", encoding="utf-8") as b:
            b.write(data)
    print("[branding] 已替换图标")


if __name__ == "__main__":
    main()
