'''
unsvg-chat/
├── app.py
├── requirements.txt
└── templates/
    └── index.html

uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1 python app.py
   


#########################################################################################################



cd ~/Документы/unsvg-chat
deactivate                          # если старый venv активен
rm -rf .venv

# uv (если уже стоит — пропусти эти две строки):
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

uv venv .venv --python 3.12         # uv скачает свой CPython 3.12
source .venv/bin/activate
uv pip install -r requirements.txt  # теперь все пины встанут как в карточке
###############################################################################################################
cd unsvg-chat
python3 -m venv .venv && source .venv/bin/activate
pip install -U pip && pip install -r requirements.txt
pip install matplotlib
hf download baidu/Unlimited-SVG
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1 python app.py
# → http://127.0.0.1:5000
'''

# -*- coding: utf-8 -*-
"""
Unlimited SVG Chat v2 — локальный Flask-чат «картинка → SVG» на baidu/Unlimited-SVG.
Модель: MoE 3.3B (активны ~0.5B), BF16-веса ~6.2 GiB, KV-кэш ~60 KiB/токен.
VRAM: ~9–11 ГБ при 30k токенов → на 16 ГБ комфортно. Нужна NVIDIA Ampere+ (bf16).
Проверено на RTX 4060 Ti 16 ГБ (Ada, sm_89; cu124-сборка torch содержит sm_86,
бинарно совместимый внутри мажора 8 — всё работает без cu128).

════════════════════════════════════════════════════════════════════════════
 УСТАНОВКА НА POP!_OS
════════════════════════════════════════════════════════════════════════════
ШАГ 0. Драйвер (в NVIDIA-ISO Pop!_OS уже установлен):
    nvidia-smi                                        # проверка: драйвер >= 550
    # если команды нет:
    sudo apt update && sudo apt install system76-driver-nvidia && reboot
    # ноутбук с гибридной графикой — перевести на дискретную:
    sudo system76-power graphics nvidia && reboot

ШАГ 1. Окружение (Python 3.10–3.12; Pop 22.04 = 3.10, Pop 24.04 = 3.12):
    sudo apt install python3-venv python3-pip         # при необходимости
    cd unsvg-chat
    python3 -m venv .venv && source .venv/bin/activate
    pip install -U pip

ШАГ 2. Зависимости — ВАРИАНТ ПОД СВОЮ КАРТУ:
  ── Вариант A: RTX 30xx / 40xx / A-серия (в т.ч. 4060 Ti 16G) ──
    pip install -r requirements.txt
    # torch 2.6.0 с PyPI собран под CUDA 12.4 — то, что нужно для sm_89.

  ── Вариант B: RTX 50xx (Blackwell, sm_120: 5060 Ti 16G / 5080) ──
    # torch 2.6.0 НЕ содержит sm_120-ядер → нужен cu128-билд (драйвер >= 570):
    pip install torch==2.7.1 torchvision==0.22.1 \
        --index-url https://download.pytorch.org/whl/cu128
    grep -vE '^torch(vision)?==' requirements.txt > req-rest.txt
    pip install -r req-rest.txt        # остальные пины из карточки, без torch

  ── Вариант C: uv, как в карточке модели (сам поставит Python 3.12) ──
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv venv .venv --python 3.12 && source .venv/bin/activate
    uv pip install -r requirements.txt                # для RTX 30/40

ШАГ 3. Веса модели (~6.2 ГБ, один safetensors):
    hf download baidu/Unlimited-SVG                   # CLI из huggingface_hub>=0.34
    # кэш: ~/.cache/huggingface (перенести: export HF_HOME=/data/hf)

Самопроверка (ожидаем: 2.6.0+cu124 | NVIDIA GeForce RTX 4060 Ti | True):
    python -c "import torch; print(torch.__version__, '|', torch.cuda.get_device_name(0), '|', torch.cuda.is_bf16_supported())"

════════════════════════════════════════════════════════════════════════════
 ЗАПУСК — ВАРИАНТЫ
════════════════════════════════════════════════════════════════════════════
  1) Обычный (dev-сервер Flask, всё в одном процессе):
       PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True python app.py
       → http://127.0.0.1:5000

  2) Продакшн-сервер waitress (стабильнее для долгих сессий):
       pip install waitress
       UNSVG_SERVER=waitress python app.py
       # либо: waitress-serve --host=127.0.0.1 --port=5000 --threads=8 app:app

  3) gunicorn — ТОЛЬКО 1 воркер и БЕЗ --preload (CUDA не переживает fork):
       pip install gunicorn
       gunicorn -w 1 --threads 8 -t 120 -b 127.0.0.1:5000 app:app

  4) Полностью офлайн (после шага 3):
       HF_HUB_OFFLINE=1 python app.py
       # или явный снапшот:
       UNSVG_MODEL_PATH=/data/models/Unlimited-SVG HF_HUB_OFFLINE=1 python app.py

  5) Доступ из локальной сети (осторожно: авторизации нет!):
       UNSVG_HOST=0.0.0.0 UNSVG_PORT=5000 python app.py

  6) systemd-сервис пользователя (~/.config/systemd/user/unsvg.service):
       [Unit]
       Description=Unlimited SVG Chat
       [Service]
       WorkingDirectory=%h/unsvg-chat
       Environment=PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
       Environment=HF_HUB_OFFLINE=1
       ExecStart=%h/unsvg-chat/.venv/bin/python app.py
       Restart=on-failure
       [Install]
       WantedBy=default.target
     затем:
       systemctl --user daemon-reload && systemctl --user enable --now unsvg
       loginctl enable-linger $USER        # чтобы жил после выхода из сессии

ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ:
    UNSVG_MODEL=baidu/Unlimited-SVG   UNSVG_MODEL_PATH=/путь/к/снапшоту
    UNSVG_HOST=127.0.0.1              UNSVG_PORT=5000
    UNSVG_SERVER=waitress             UNSVG_JOB_TTL_HOURS=24   UNSVG_MAX_QUEUE=8
    HF_HUB_OFFLINE=1                  CUDA_VISIBLE_DEVICES=0
    PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True   # против фрагментации VRAM

СОВЕТЫ ДЛЯ 16 ГБ (4060 Ti):
    • Логотипы/схемы: 8–12k токенов, temperature 0–0.3; фото: 0.5–0.8, до 30k.
    • Узкое место 4060 Ti — ПСП 288 ГБ/с; MoE (~0.5B активных) это смягчает.
      30k токенов могут занять 10+ минут — есть кнопка «Стоп».
    • VRAM видна в /api/health (vram.used_mb / vram.total_mb) и в nvidia-smi.
    • Альтернатива для скорости — отдельное vLLM-окружение по карточке модели.
════════════════════════════════════════════════════════════════════════════
"""
import os
import re
import time
import uuid
import queue
import threading
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from flask import Flask, jsonify, render_template, request, send_from_directory
from PIL import Image, ImageOps

import logging
class _Benign(logging.Filter):
    def filter(self, record):
        m = record.getMessage()
        return not ("newly initialized" in m or "You should probably TRAIN" in m
                    or "to instantiate a model of type" in m)
for _h in logging.getLogger("transformers").handlers:
    _h.addFilter(_Benign())

Image.MAX_IMAGE_PIXELS = 200_000_000  # защита от decompression-bomb PNG

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
UPLOADS_DIR = RESULTS_DIR / "uploads"
RESULTS_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

MODEL_ID = os.environ.get("UNSVG_MODEL", "baidu/Unlimited-SVG")
MODEL_PATH_ENV = os.environ.get("UNSVG_MODEL_PATH")
HOST = os.environ.get("UNSVG_HOST", "127.0.0.1")
PORT = int(os.environ.get("UNSVG_PORT", "5000"))
JOB_TTL = float(os.environ.get("UNSVG_JOB_TTL_HOURS", "24")) * 3600
MAX_QUEUE = int(os.environ.get("UNSVG_MAX_QUEUE", "8"))

MAX_UPLOAD_MB = 25
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
TOKENS_MIN, TOKENS_MAX, TOKENS_DEFAULT = 1024, 30000, 30000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# ----------------------------- состояние модели -----------------------------
STATE = {"status": "loading", "detail": "Загружаем модель…", "device": None}
READY = threading.Event()               # взводится после попытки загрузки (успех/ошибка)
MODEL = TOKENIZER = TORCH = None
GEN_SETTINGS = {"max_new_tokens": TOKENS_DEFAULT, "temperature": 0.0}
CANCEL = threading.Event()              # флаг отмены ТЕКУЩЕЙ генерации (воркер один)
JOBS = {}                               # job_id -> dict
JOB_QUEUE = queue.Queue()               # одна GPU → одна очередь → один воркер


def flatten_alpha(image: Image.Image) -> Image.Image:
    """Прозрачные пиксели композитим на белый, чтобы они не стали чёрными."""
    if image.mode not in ("RGBA", "LA", "PA") and "transparency" not in image.info:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    white = Image.new("RGB", rgba.size, (255, 255, 255))
    white.paste(rgba, mask=rgba.getchannel("A"))
    return white


def load_model():
    """Загрузка в фоне по официальному рецепту из карточки модели."""
    global MODEL, TOKENIZER, TORCH
    try:
        import torch
        from huggingface_hub import snapshot_download
        from safetensors import safe_open
        from safetensors.torch import load_file
        from transformers import AutoModel, AutoTokenizer, StoppingCriteria

        if not torch.cuda.is_available():
            raise RuntimeError("Не найдена CUDA-GPU. Проверь драйвер: nvidia-smi. "
                               "Pop!_OS: sudo apt install system76-driver-nvidia.")
        if not torch.cuda.is_bf16_supported():
            raise RuntimeError("GPU без bfloat16. Нужна Ampere и новее (RTX 30xx/40xx/50xx, A/H-серия).")
        props = torch.cuda.get_device_properties(0)

        def _arch_ok():
            """cubin совместим внутри мажора (sm_86 → sm_89), PTX (compute_*) — вперёд."""
            for a in torch.cuda.get_arch_list():
                m = re.match(r"(sm|compute)_(\d+)(\d+)", a)
                if not m:
                    continue
                kind, ma, mi = m.group(1), int(m.group(2)), int(m.group(3))
                if kind == "sm" and ma == props.major and mi <= props.minor:
                    return True
                if kind == "compute" and (ma, mi) <= (props.major, props.minor):
                    return True
            return False

        if not _arch_ok():
            raise RuntimeError(
                f"{props.name} (sm_{props.major}{props.minor}) не поддерживается сборкой "
                f"torch {torch.__version__} (ядра: {', '.join(torch.cuda.get_arch_list())}). "
                "Для RTX 50xx нужен cu128-билд: pip install torch==2.7.1 torchvision==0.22.1 "
                "--index-url https://download.pytorch.org/whl/cu128 (см. шапку файла).")
        TORCH = torch

        model_path = MODEL_PATH_ENV or snapshot_download(MODEL_ID)
        tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)

        # Обход из карточки: единственный шард safetensors без метаданных
        options = {"low_cpu_mem_usage": True}
        weights = list(Path(model_path).glob("model*.safetensors"))
        if len(weights) == 1:
            with safe_open(weights[0], framework="pt", device="cpu") as shard:
                metadata = shard.metadata()
            if metadata is None:
                options = {"low_cpu_mem_usage": False, "state_dict": load_file(weights[0])}

        model = AutoModel.from_pretrained(
            model_path, trust_remote_code=True, use_safetensors=True,
            torch_dtype=torch.bfloat16, attn_implementation="eager", **options,
        ).eval().cuda()

        class CancelCriteria(StoppingCriteria):
            def __call__(self, input_ids, scores, **kwargs):
                return CANCEL.is_set()

        cancel_criteria = CancelCriteria()
        original_generate = model.generate

        def generate(*args, **kwargs):
            # Настройки берутся из UI перед каждой задачей (воркер один)
            kwargs.pop("temperature", None)
            temp = GEN_SETTINGS["temperature"]
            kwargs.update(max_new_tokens=GEN_SETTINGS["max_new_tokens"],
                          no_repeat_ngram_size=0, repetition_penalty=1,
                          do_sample=temp > 0)
            if temp > 0:
                kwargs["temperature"] = temp
            kwargs.setdefault("pad_token_id", tokenizer.eos_token_id)
            sc = kwargs.get("stopping_criteria")
            kwargs["stopping_criteria"] = (list(sc) if sc else []) + [cancel_criteria]
            return original_generate(*args, **kwargs)

        model.generate = generate
        MODEL, TOKENIZER = model, tokenizer
        STATE.update(status="ready", detail="Модель готова",
                     device=f"{props.name} · {props.total_memory // 2**30} ГБ · torch {torch.__version__}")
        print(f"✓ Модель готова: {STATE['device']}")
    except Exception as exc:
        traceback.print_exc()
        STATE.update(status="error", detail=f"Не удалось загрузить модель: {exc}")
    finally:
        READY.set()


def generate_svg(image_file: str, max_new_tokens: int, temperature: float) -> str:
    """Инференс (только в воркере). Возвращает сырой текст модели."""
    GEN_SETTINGS.update(max_new_tokens=max_new_tokens, temperature=temperature)
    with TemporaryDirectory() as tmp:
        prepared = Path(tmp) / "input.png"
        with Image.open(image_file) as image:
            image.draft("RGB", (2048, 2048))   # быстрый декод JPEG в уменьшенном виде
            ImageOps.pad(
                flatten_alpha(ImageOps.exif_transpose(image)), (2048, 2048),
                method=Image.Resampling.BICUBIC, color=(127, 127, 127),
            ).save(prepared)
        with TORCH.inference_mode():
            raw = MODEL.infer(
                TOKENIZER, prompt="<image> SVG:", image_file=str(prepared),
                output_path=tmp, base_size=2048, image_size=2048,
                crop_mode=False, eval_mode=True,
            )
    return raw


def extract_svg(raw: str):
    """Все полные <svg>…</svg> из вывода; берём самый длинный."""
    matches = re.findall(r"<svg\b.*?</svg>", raw, re.DOTALL | re.IGNORECASE)
    return max(matches, key=len) if matches else None


def sanitize_svg(svg: str) -> str:
    """Грубая зачистка активных элементов. Основная защита — CSP sandbox на /files."""
    svg = re.sub(r"<script\b.*?</script\s*>", "", svg, flags=re.DOTALL | re.IGNORECASE)
    svg = re.sub(r"<foreignObject\b.*?</foreignObject\s*>", "", svg, flags=re.DOTALL | re.IGNORECASE)
    svg = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg, flags=re.IGNORECASE)
    svg = re.sub(r"(href\s*=\s*[\"'])\s*javascript:[^\"']*", r"\1#", svg, flags=re.IGNORECASE)
    return svg


def save_raw(job_id: str, raw: str) -> str:
    name = f"{job_id}.txt"
    (RESULTS_DIR / name).write_text(raw, encoding="utf-8")
    return f"/files/{name}"


def worker_loop():
    """Единственный воркер: очередь → GPU. Никаких гонок за видеопамять."""
    READY.wait()
    while True:
        job_id = JOB_QUEUE.get()
        job = JOBS.get(job_id)
        if job is None or job["status"] != "queued":
            continue                                   # отменена в очереди
        if STATE["status"] != "ready":
            job.update(status="error", error=STATE["detail"], finished=time.time())
            continue
        CANCEL.clear()
        job.update(status="running", started=time.time())
        try:
            raw = generate_svg(job["image"], job["max_new_tokens"], job["temperature"])
            job["raw_url"] = save_raw(job_id, raw)

            if CANCEL.is_set():
                raise KeyboardInterrupt("Генерация остановлена пользователем.")

            svg = extract_svg(raw)
            if svg is None:
                raise RuntimeError("SVG не завершён (нет закрывающего </svg>). "
                                   "Увеличьте лимит токенов или упростите изображение. "
                                   "Сырой вывод модели доступен по ссылке ниже.")
            svg = sanitize_svg(svg)
            try:
                ElementTree.fromstring(svg)
            except ElementTree.ParseError as exc:
                job["warning"] = f"SVG сохранён, но XML парсится с предупреждением: {exc}"

            svg_name = f"{job_id}.svg"
            (RESULTS_DIR / svg_name).write_text(svg, encoding="utf-8")
            job.update(status="done", finished=time.time(),
                       svg_url=f"/files/{svg_name}", download_url=f"/download/{svg_name}",
                       size=len(svg.encode("utf-8")))
        except KeyboardInterrupt as exc:               # отмена пользователем
            job.update(status="error", error=str(exc), finished=time.time())
        except Exception as exc:
            if TORCH is not None and isinstance(exc, TORCH.cuda.OutOfMemoryError):
                TORCH.cuda.empty_cache()
                job.update(status="error", finished=time.time(),
                           error="Не хватило видеопамяти (OOM). Уменьшите лимит токенов "
                                 "(например, до 8–12k), закройте другие CUDA-приложения "
                                 "и повторите. Помогает PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True.")
            else:
                traceback.print_exc()
                job.update(status="error", error=str(exc), finished=time.time())
        finally:
            if TORCH is not None:
                TORCH.cuda.empty_cache()               # против фрагментации между задачами


def cleaner_loop():
    """TTL-уборка: старые задачи и их файлы не копятся вечно."""
    while True:
        time.sleep(600)
        cutoff = time.time() - JOB_TTL
        for jid, j in list(JOBS.items()):
            if j["status"] in ("queued", "running"):
                continue
            if (j.get("finished") or j["created"]) < cutoff:
                JOBS.pop(jid, None)
                for p in (RESULTS_DIR / f"{jid}.svg", RESULTS_DIR / f"{jid}.txt", Path(j["image"])):
                    p.unlink(missing_ok=True)


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


# ---------------------------------- маршруты ---------------------------------
@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    info = dict(STATE)
    info["queue"] = sum(1 for j in list(JOBS.values()) if j["status"] == "queued")
    if TORCH is not None and STATE["status"] == "ready":
        try:
            free, total = TORCH.cuda.mem_get_info()
            info["vram"] = {"used_mb": (total - free) // 2**20, "total_mb": total // 2**20}
        except Exception:
            pass
    return jsonify(info)


@app.post("/api/generate")
def api_generate():
    if STATE["status"] == "error":
        return jsonify(error=STATE["detail"]), 503
    if sum(1 for j in list(JOBS.values()) if j["status"] == "queued") >= MAX_QUEUE:
        return jsonify(error="Очередь переполнена — дождитесь текущих задач."), 429
    file = request.files.get("image")
    if file is None or not file.filename:
        return jsonify(error="Прикрепите изображение."), 400
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        return jsonify(error=f"Формат {ext or '?'} не поддерживается. Нужны PNG/JPG/WebP/BMP/GIF/TIFF."), 400
    try:
        max_new_tokens = clamp(int(request.form.get("max_new_tokens", TOKENS_DEFAULT)), TOKENS_MIN, TOKENS_MAX)
        temperature = clamp(float(request.form.get("temperature", 0.0)), 0.0, 0.8)
    except ValueError:
        return jsonify(error="Некорректные настройки генерации."), 400

    job_id = uuid.uuid4().hex
    upload_path = UPLOADS_DIR / f"{job_id}{ext}"
    file.save(upload_path)
    try:
        with Image.open(upload_path) as im:
            im.verify()
    except Exception:
        upload_path.unlink(missing_ok=True)
        return jsonify(error="Файл не является корректным изображением (или слишком большое разрешение)."), 400

    JOBS[job_id] = {"status": "queued", "created": time.time(), "started": None,
                    "finished": None, "image": str(upload_path),
                    "max_new_tokens": max_new_tokens, "temperature": temperature}
    JOB_QUEUE.put(job_id)
    return jsonify(job_id=job_id, input_url=f"/files/uploads/{upload_path.name}")


@app.get("/api/jobs/<job_id>")
def api_job(job_id):
    job = JOBS.get(job_id)
    if job is None:
        return jsonify(error="Задача не найдена."), 404
    now = time.time()
    if job["status"] == "queued":
        elapsed = now - job["created"]
    elif job["status"] == "running":
        elapsed = now - job["started"]
    else:
        elapsed = job["finished"] - (job["started"] or job["created"])
    keys = ("status", "error", "warning", "svg_url", "download_url", "raw_url", "size")
    return jsonify({k: job.get(k) for k in keys} | {"elapsed": round(elapsed, 1)})


@app.post("/api/jobs/<job_id>/cancel")
def api_cancel(job_id):
    job = JOBS.get(job_id)
    if job is None:
        return jsonify(error="Задача не найдена."), 404
    if job["status"] == "queued":
        job.update(status="error", error="Отменено до запуска.", finished=time.time())
        return jsonify(ok=True)
    if job["status"] == "running":
        CANCEL.set()                                   # воркер один → флаг для текущей задачи
        return jsonify(ok=True)
    return jsonify(ok=False, error="Задача уже завершена.")


@app.get("/files/<path:name>")
def files(name):
    resp = send_from_directory(RESULTS_DIR, name,
                               mimetype="image/svg+xml" if name.endswith(".svg") else None)
    # SVG открыт напрямую как документ — запрещаем скрипты и внешние ресурсы
    resp.headers["Content-Security-Policy"] = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.get("/download/<name>")
def download(name):
    if Path(name).suffix not in {".svg", ".txt"}:
        return jsonify(error="Недопустимый файл."), 400
    return send_from_directory(RESULTS_DIR, name, as_attachment=True,
                               download_name=f"unlimited-svg-{name[:8]}{Path(name).suffix}")


# потоки стартуют при импорте — работает и под waitress/gunicorn (1 воркер, без preload)
threading.Thread(target=load_model, daemon=True, name="model-loader").start()
threading.Thread(target=worker_loop, daemon=True, name="gpu-worker").start()
threading.Thread(target=cleaner_loop, daemon=True, name="cleaner").start()

if __name__ == "__main__":
    print(f"→ http://{HOST}:{PORT}  (модель: {MODEL_PATH_ENV or MODEL_ID})")
    if os.environ.get("UNSVG_SERVER", "").lower() == "waitress":
        from waitress import serve
        serve(app, host=HOST, port=PORT, threads=8)
    else:
        app.run(host=HOST, port=PORT, threaded=True, debug=False)