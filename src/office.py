"""Optional local Office conversion in a disposable, offline container."""
import os
import subprocess
import tempfile
import uuid
from pathlib import Path

from .dto import InputFile
from .limits import MAX_INPUT_TOTAL_BYTES

EXTENSIONS = ("docx", "xlsx", "pptx")
ENABLED = os.getenv("KONBINI_OFFICE") == "1"


def office_pdf(src: InputFile) -> InputFile:
    ext = Path(src.name).suffix.lower()[1:]
    if ext not in EXTENSIONS or not src.data.startswith(b"PK\x03\x04"):
        raise ValueError("DOCX・XLSX・PPTX の形式を確認してください。")
    name = "konbini-" + uuid.uuid4().hex
    command = [
        "docker", "run", "--pull=never", "--rm", "--name", name, "-i",
        "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--memory=1g", "--cpus=1", "--pids-limit=128",
        "--tmpfs=/tmp:rw,nosuid,nodev,size=384m,mode=1777",
        "konbini-office:local", ext,
    ]
    with tempfile.TemporaryFile() as output:
        try:
            subprocess.run(command, input=src.data, stdout=output, stderr=subprocess.DEVNULL,
                           timeout=90, check=True)
        except subprocess.TimeoutExpired as exc:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=10)
            raise ValueError("Office 変換が時間切れになりました。") from exc
        except (OSError, subprocess.CalledProcessError) as exc:
            raise ValueError("Office 変換に失敗しました。Docker の起動・イメージ・文書の保護を確認してください。") from exc
        if output.tell() > MAX_INPUT_TOTAL_BYTES:
            raise ValueError("変換後の PDF が入力上限を超えています。")
        output.seek(0)
        data = output.read()
    if not data.startswith(b"%PDF-"):
        raise ValueError("Office 文書から PDF を生成できませんでした。")
    return InputFile(str(Path(src.name).with_suffix(".pdf")), data)
