import subprocess
from pathlib import Path


BASE = Path(__file__).resolve().parent.parent


def run_browser_script(script_name: str):
    script = BASE / "browser" / script_name

    if not script.is_file():
        raise FileNotFoundError(script)

    windows_path = subprocess.check_output(
        ["wslpath", "-w", str(script)],
        text=True,
    ).strip()

    file_url = "file:///" + windows_path.replace("\\", "/")

    javascript = f"await import('{file_url}')"

    command = [
        "powershell.exe",
        "-NoProfile",
        "-Command",
        f'ego-browser nodejs -e "{javascript}"; exit $LASTEXITCODE',
    ]

    print(f"\nExecuting browser script: {script_name}", flush=True)

    subprocess.run(
        command,
        cwd=BASE,
        check=True,
    )
