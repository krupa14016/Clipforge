import shutil
import subprocess
import sys


def check_python():
    v = sys.version_info
    ok = (v.major, v.minor) in [(3, 11), (3, 12)]
    status = "OK" if ok else "WRONG VERSION (use 3.11 or 3.12)"
    print(f"Python {v.major}.{v.minor}.{v.micro}: {status}")
    return ok


def check_ffmpeg():
    if shutil.which("ffmpeg") is None:
        print("ffmpeg: NOT FOUND (install it and restart PowerShell)")
        return False
    result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
    print("ffmpeg: OK ->", result.stdout.splitlines()[0])
    return True


def check_ollama():
    if shutil.which("ollama") is None:
        print("Ollama: NOT FOUND (install it from ollama.com)")
        return False
    result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
    if result.returncode != 0:
        print("Ollama: installed but not running (open the Ollama app)")
        return False
    if "qwen2.5:3b" not in result.stdout:
        print("Ollama: model missing -> run: ollama pull qwen2.5:3b")
        return False
    print("Ollama: OK (qwen2.5:3b found)")
    return True


if __name__ == "__main__":
    results = [check_python(), check_ffmpeg(), check_ollama()]
    print()
    print("ALL CHECKS PASSED" if all(results) else "Fix the items above, then run again")