r"""D-06 修正：把原版 Miora-Chrome*.cmd 确定性补丁为适配本机便携 Chrome 的版本。
输入：原版 .cmd（GBK 读取），输出按 GBK + CRLF 写回。
实测验证：对 launcher-originals 原版运行后，与 C:\Users\ccc\five-port-mcp\Miora-Chrome*.cmd 逐字节一致。
用法：
  python apply_launcher_patch.py --src-dir <原版启动器目录> --dst-dir <输出目录>
  加 --check-only 则对输出文件执行 --check 自检（只探测路径，不拉起浏览器）。
"""
import argparse
import pathlib
import subprocess

PORTABLE_LINE = 'if not defined browser if exist "E:\\软件\\Chrome\\App\\chrome.exe" set "browser=E:\\软件\\Chrome\\App\\chrome.exe"'
CHECK_BLOCK = 'if /i "%~1"=="--check" (\n  echo Chrome found: %browser% (Check only, not started)\n  exit /b 0\n)'

FILES = [
    "Miora-Chrome.cmd",
    "Miora-Chrome-CDP.cmd",
    "Miora-Chrome-Env2.cmd",
    "Miora-Chrome-Env3.cmd",
    "Miora-Chrome-Env4.cmd",
]
ANCHOR_BROWSER = 'if not defined browser if exist "%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe" set "browser=%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"'
ANCHOR_PROFILE = 'set "profile=%LOCALAPPDATA%\\FivePortMCP\\'


def patch_text(text: str, is_main: bool) -> str:
    t = text.replace("\r\n", "\n")
    if PORTABLE_LINE not in t:
        assert ANCHOR_BROWSER in t, "browser anchor not found"
        t = t.replace(ANCHOR_BROWSER, ANCHOR_BROWSER + "\n" + PORTABLE_LINE, 1)
    if not is_main and "--check" not in t:
        lines = t.split("\n")
        out_lines = []
        inserted = False
        for ln in lines:
            out_lines.append(ln)
            if ln.startswith("set \"profile=%LOCALAPPDATA%\\FivePortMCP\\") and not inserted:
                out_lines.append(CHECK_BLOCK)
                inserted = True
        assert inserted, "profile line not found for inserting --check after it"
        t = "\n".join(out_lines)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-dir", required=True, help="原版启动器所在目录")
    ap.add_argument("--dst-dir", required=True, help="输出目录")
    ap.add_argument("--check-only", action="store_true", help="对输出文件执行 --check 验证")
    args = ap.parse_args()
    src, dst = pathlib.Path(args.src_dir), pathlib.Path(args.dst_dir)
    dst.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        text = (src / name).read_bytes().decode("gbk")
        patched = patch_text(text, is_main=(name == "Miora-Chrome.cmd")).replace("\n", "\r\n")
        out = dst / name
        out.write_bytes(patched.encode("gbk"))
        print("patched:", out)
    if args.check_only:
        comspec = "cmd"
        for name in FILES:
            r = subprocess.run([comspec, "/c", str((dst / name).resolve()), "--check"], capture_output=True)
            print(name, "--check rc=", r.returncode, r.stdout.decode("gbk", errors="replace").strip())
            assert r.returncode == 0


if __name__ == "__main__":
    main()
