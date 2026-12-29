"""Check the staged snapshot against reviewed evidence digests before committing."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = "config/reviewed_exports.json"
TEXT = {".csv", ".json", ".jsonl", ".ipynb", ".svg", ".drawio"}
BINARY = {".png", ".pdf", ".pkl"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check(name, data, approved):
    path = Path(name.lower())
    if name == LIST:
        return
    if (path.suffix in {".zip", ".jpeg", ".jpg", ".mp4", ".avi", ".pt", ".pth",
                        ".safetensors", ".joblib", ".npy", ".npz", ".parquet"}
            or path.name.startswith((".env", "smartpark_t4_private"))
            or set(path.parts) & {"private", "runs", "raw"}):
        raise ValueError("Private input or output")
    if (path.suffix in TEXT | BINARY or path.parts[0] in {"data", "evaluation", "notebooks"}
            and path.suffix != ".md"):
        if path.suffix in TEXT:
            data = data.replace(b"\r\n", b"\n")
        if approved.get(name) != hashlib.sha256(data).hexdigest():
            raise ValueError("Unreviewed evidence file")


def main():
    approved = json.loads(git("show", ":" + LIST))
    names = git("ls-files", "-z").decode("utf8").split("\0")
    failed = 0
    for name in filter(None, names):
        try:
            check(name, git("show", ":" + name), approved)
        except ValueError as exc:
            print(f"{name!r} - {exc}")
            failed += 1
    if failed:
        raise SystemExit("Review flagged files before publishing. See docs/public_evidence.md.")
    print("Staged evidence matches the reviewed exports.")


if __name__ == "__main__":
    main()
