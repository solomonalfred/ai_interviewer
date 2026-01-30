from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
import zipfile
import tarfile
import httpx


DEFAULT_MODELS = {
    "ru-small-0.22": ("vosk-model-small-ru-0.22", "https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip"),
    "ru-big-0.42":   ("vosk-model-ru-0.42", "https://alphacephei.com/vosk/models/vosk-model-ru-0.42.zip"),
}

def _sanitize_env_path(p: str) -> str:
    p = p.strip()
    if (p.startswith("'") and p.endswith("'")) or (p.startswith('"') and p.endswith('"')):
        p = p[1:-1]
    return p.strip()

def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)

def _download(url: str, dst: Path) -> None:
    _ensure_dir(dst.parent)
    with httpx.stream("GET", url, follow_redirects=True, timeout=180) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", "0") or "0")
        tmp = dst.with_suffix(dst.suffix + ".part")
        done = 0
        with tmp.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                f.write(chunk)
                done += len(chunk)
                if total > 0:
                    pct = int(done * 100 / total)
                    sys.stdout.write(f"\rСкачивание: {pct}% ({done//1024//1024} MiB/{total//1024//1024} MiB)")
                else:
                    sys.stdout.write(f"\rСкачивание: {done//1024//1024} MiB")
                sys.stdout.flush()
        sys.stdout.write("\n")
        sys.stdout.flush()
        tmp.replace(dst)

def _extract(archive: Path, dst_dir: Path) -> Path:
    _ensure_dir(dst_dir)
    if archive.suffix.lower() == ".zip":
        with zipfile.ZipFile(archive, "r") as z:
            z.extractall(dst_dir)
    elif archive.name.endswith(".tar.gz") or archive.suffix.lower() in {".tgz", ".gz"}:
        with tarfile.open(archive, "r:*") as tf:
            tf.extractall(dst_dir)
    else:
        raise RuntimeError(f"Неподдерживаемый архив: {archive}")

    # Находим корень модели: папка, где есть am/ и conf/
    candidates = []
    for p in dst_dir.rglob("am"):
        root = p.parent
        if (root / "conf").exists():
            candidates.append(root)

    if not candidates:
        raise RuntimeError(f"Не удалось найти корень модели (нет am/conf) после распаковки в {dst_dir}")

    candidates.sort(key=lambda x: len(str(x)))
    return candidates[0]

def _write_env(env_path: Path, key: str, value: str) -> None:
    lines = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    else:
        env_path.parent.mkdir(parents=True, exist_ok=True)

    pattern = re.compile(rf"^\s*{re.escape(key)}\s*=")
    replaced = False
    out = []
    for ln in lines:
        if pattern.match(ln):
            out.append(f"{key}={value}")
            replaced = True
        else:
            out.append(ln)
    if not replaced:
        out.append(f"{key}={value}")

    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")

def main() -> int:
    ap = argparse.ArgumentParser(description="Скачать и распаковать модель Vosk (RU) для голосового режима.")
    ap.add_argument("--model", default="ru-small-0.22", choices=sorted(DEFAULT_MODELS.keys()),
                    help="Какую модель скачать (по умолчанию ru-small-0.22).")
    ap.add_argument("--models-dir", default=None,
                    help="Куда распаковать модели (по умолчанию ./models).")
    ap.add_argument("--env", default=".env", help="Путь к .env (по умолчанию ./.env).")
    ap.add_argument("--write-env", action="store_true",
                    help="Если указано — записать VOSK_MODEL_PATH в .env.")
    args = ap.parse_args()

    model_name, url = DEFAULT_MODELS[args.model]
    base = Path(args.models_dir) if args.models_dir else Path("models")
    base = base.resolve()

    cache_dir = base / ".cache"
    _ensure_dir(cache_dir)
    archive = cache_dir / (model_name + (".zip" if url.endswith(".zip") else ".tar.gz"))

    print(f"Выбрана модель: {model_name}")
    print(f"URL: {url}")
    print(f"Папка моделей: {base}")

    existing = base / model_name
    if existing.exists() and (existing / "am").exists() and (existing / "conf").exists():
        model_root = existing
        print(f"Модель уже распакована: {model_root}")
    else:
        print("Скачиваем архив...")
        _download(url, archive)
        print(f"Архив скачан: {archive}")

        print("Распаковываем...")
        model_root = _extract(archive, base)
        print(f"Готово. Корень модели: {model_root}")

    if args.write_env:
        env_path = Path(args.env).resolve()
        _write_env(env_path, "VOSK_MODEL_PATH", str(model_root))
        print(f"Обновлён {env_path}: VOSK_MODEL_PATH={model_root}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
