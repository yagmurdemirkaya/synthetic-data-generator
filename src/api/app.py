import base64
import json
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path

_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_root))

from flask import Flask, jsonify, request, send_from_directory, abort
from flask_cors import CORS
from flask_socketio import SocketIO

from config.settings import (
    FORMAT_CATEGORIES, FORMAT_COMPLEXITY_MAP, POSITIVE_DIR, NEGATIVE_DIR,
    EDGE_CASES_DIR, MANIFESTS_DIR, GROUND_TRUTH_SUFFIX, FILE_SIZE_PRESETS,
    TARGET_SIZE_PRESETS, OUTPUT_DIR,
)
from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.data_primitives import DataPrimitives
from src.core.scenario_engine import ScenarioEngine
from src.core.manifest_writer import ManifestWriter
from src.core.ground_truth import GroundTruthRecorder
from src.generators.text_generator import TextGenerator
from src.generators.structured_generator import StructuredGenerator
from src.generators.office_generator import OfficeGenerator
from src.generators.code_generator import CodeGenerator
from src.generators.image_generator import ImageGenerator
from src.generators.markup_generator import MarkupGenerator
from src.generators.data_generator import DataGenerator
from src.generators.presentation_generator import PresentationGenerator
from src.generators.archive_generator import ArchiveGenerator
from src.generators.email_generator import EmailGenerator
from src.generators.cad_generator import CadGenerator
from src.generators.ebook_generator import EbookGenerator

_STATIC_DIR = Path(__file__).parent / 'static'

app = Flask(__name__, static_folder=str(_STATIC_DIR), static_url_path='/static')
app.config['SECRET_KEY'] = 'sdg-secret-2024'
CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

_jobs: dict = {}
_jobs_lock = threading.Lock()

_FORMAT_TO_GEN_TYPE = {
    "txt": "text", "csv": "text", "log": "text",
    "json": "structured", "xml": "structured", "yaml": "structured",
    "py": "code", "js": "code", "sql": "code", "env": "code", "ini": "code",
    "docx": "office", "xlsx": "office", "pdf": "office",
    "png": "image", "jpeg": "image",
    "java": "markup", "html": "markup", "css": "markup", "md": "markup",
    "parquet": "data", "xls": "data", "odb": "data",
    "pptx": "presentation", "ppt": "presentation",
    "msg": "presentation", "pub": "presentation",
    "zip": "archive", "rar": "archive", "tar": "archive",
    "eml": "email",
    "dwg": "cad", "dxf": "cad",
    "epub": "ebook",
}

_NO_RECORD_COUNT = {
    "py", "js", "env", "ini", "css", "java", "html",
    "png", "jpeg", "dwg", "dxf", "zip", "rar", "tar",
}

_TEXT_EXTS = {
    "txt", "csv", "log", "json", "xml", "yaml", "yml",
    "py", "js", "sql", "env", "ini", "java", "html", "md", "css", "dxf",
}


def _format_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def _make_generators(seed):
    dp = DataPrimitives(seed=seed)
    se = ScenarioEngine(seed=seed)
    mw = ManifestWriter(MANIFESTS_DIR)
    gt = GroundTruthRecorder()
    return dp, se, mw, gt, {
        "text": TextGenerator(dp, se, mw, gt),
        "structured": StructuredGenerator(dp, se, mw, gt),
        "office": OfficeGenerator(dp, se, mw, gt),
        "code": CodeGenerator(dp, se, mw, gt),
        "image": ImageGenerator(dp, se, mw, gt),
        "markup": MarkupGenerator(dp, se, mw, gt),
        "data": DataGenerator(dp, se, mw, gt),
        "presentation": PresentationGenerator(dp, se, mw, gt),
        "archive": ArchiveGenerator(dp, se, mw, gt),
        "email": EmailGenerator(dp, se, mw, gt),
        "cad": CadGenerator(dp, se, mw, gt),
        "ebook": EbookGenerator(dp, se, mw, gt),
    }


def _build_gen_kwargs(fmt: str, record_count: int, scenarios: list) -> dict:
    if fmt == "log":
        return {"file_type": fmt, "line_count": record_count, "scenarios": scenarios}
    if fmt in _NO_RECORD_COUNT:
        return {"file_type": fmt, "scenarios": scenarios}
    return {"file_type": fmt, "record_count": record_count, "scenarios": scenarios}


def _run_generation(job_id: str, formats: list, output_name: str,
                    target_size: str, record_count: int,
                    scenario_ids: list, seed):
    with _jobs_lock:
        _jobs[job_id]['status'] = 'running'
        _jobs[job_id]['files_total'] = len(formats)

    files_generated = []
    total = len(formats)

    try:
        _, se, mw, _, gens = _make_generators(seed)
        specific_ids = scenario_ids if scenario_ids else None

        target_bytes = None
        if target_size:
            key = target_size.lower().replace(' ', '')
            target_bytes = TARGET_SIZE_PRESETS.get(key)

        for i, fmt in enumerate(formats):
            fname = f"{output_name}.{fmt}"
            with _jobs_lock:
                _jobs[job_id]['current_file'] = fname
                _jobs[job_id]['progress'] = int((i / total) * 85)

            socketio.emit('job_progress', {
                'job_id': job_id,
                'progress_pct': int((i / total) * 85),
                'current_step': f"Generating {fmt.upper()}",
                'message': f"[{datetime.now().strftime('%H:%M:%S')}] Başlatılıyor: {fname}",
            })

            sc = se.select_scenarios(fmt, specific_ids=specific_ids)
            gen = gens[_FORMAT_TO_GEN_TYPE[fmt]]
            out_path = POSITIVE_DIR / fname

            rc = record_count or FILE_SIZE_PRESETS.get('small', 25)
            if target_bytes:
                try:
                    from src.core.size_estimator import SizeEstimator
                    rc = SizeEstimator().effective_seed_count(target_bytes, fmt, sc)
                except Exception:
                    pass

            gen.generate(out_path, **_build_gen_kwargs(fmt, rc, sc))

            if target_bytes and out_path.exists():
                try:
                    from src.core.size_estimator import SizeEstimator
                    SizeEstimator().pad_file_to_target(out_path, target_bytes)
                except Exception:
                    pass

            pct_done = int(((i + 1) / total) * 85)
            socketio.emit('job_progress', {
                'job_id': job_id,
                'progress_pct': pct_done,
                'current_step': 'Ground truth yazılıyor',
                'message': f"[{datetime.now().strftime('%H:%M:%S')}] ✓ {fname}",
            })

            truth = POSITIVE_DIR / (fname + GROUND_TRUTH_SUFFIX)
            if truth.exists():
                socketio.emit('job_progress', {
                    'job_id': job_id,
                    'progress_pct': pct_done,
                    'current_step': 'Ground truth yazılıyor',
                    'message': f"[{datetime.now().strftime('%H:%M:%S')}] ✓ {truth.name}",
                })

            files_generated.append(str(out_path.relative_to(OUTPUT_DIR)).replace('\\', '/'))
            with _jobs_lock:
                _jobs[job_id]['files_done'] = i + 1

        socketio.emit('job_progress', {
            'job_id': job_id,
            'progress_pct': 95,
            'current_step': 'Manifest yazılıyor',
            'message': f"[{datetime.now().strftime('%H:%M:%S')}] Manifest oluşturuluyor...",
        })

        manifest_path = mw.write()

        with _jobs_lock:
            _jobs[job_id].update({
                'status': 'complete',
                'progress': 100,
                'finished_at': datetime.now().isoformat(),
            })

        socketio.emit('job_complete', {
            'job_id': job_id,
            'files_generated': files_generated,
            'manifest_path': str(manifest_path.relative_to(_root)).replace('\\', '/') if manifest_path else None,
        })

    except Exception as exc:
        with _jobs_lock:
            _jobs[job_id].update({'status': 'error', 'error': str(exc)})
        socketio.emit('job_error', {'job_id': job_id, 'error_message': str(exc)})


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory(str(_STATIC_DIR), 'index.html')


@app.route('/api/scenarios')
def api_scenarios():
    out = []
    for s in COMPLEXITY_CATALOG.values():
        item = dict(s)
        item['applicable_formats'] = list(s['applicable_formats'])
        out.append(item)
    return jsonify({'scenarios': out})


@app.route('/api/formats')
def api_formats():
    return jsonify({
        'categories': FORMAT_CATEGORIES,
        'format_map': FORMAT_COMPLEXITY_MAP,
    })


@app.route('/api/output/tree')
def api_output_tree():
    files = []
    roots = [('positive', POSITIVE_DIR), ('negative', NEGATIVE_DIR), ('edge_case', EDGE_CASES_DIR)]
    for category, root in roots:
        if not root.exists():
            continue
        for f in sorted(root.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if not f.is_file() or f.name.endswith('.truth.json'):
                continue
            truth = f.parent / (f.name + GROUND_TRUTH_SUFFIX)
            sz = f.stat().st_size
            rel = str(f.relative_to(OUTPUT_DIR)).replace('\\', '/')
            files.append({
                'name': f.name,
                'path': rel,
                'format': f.suffix.lstrip('.'),
                'size_bytes': sz,
                'size_human': _format_size(sz),
                'category': category,
                'has_truth': truth.exists(),
                'truth_path': str(truth.relative_to(OUTPUT_DIR)).replace('\\', '/') if truth.exists() else None,
                'modified': datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
            })
    return jsonify({'files': files})


@app.route('/api/output/file/<path:filepath>')
def api_output_file(filepath):
    full = OUTPUT_DIR / filepath
    if not full.is_file():
        abort(404)
    ext = full.suffix.lstrip('.').lower()
    if ext in _TEXT_EXTS:
        try:
            content = full.read_text(encoding='utf-8', errors='replace')
            return jsonify({'content': content, 'type': 'text', 'encoding': 'utf-8'})
        except Exception:
            pass
    encoded = base64.b64encode(full.read_bytes()).decode('ascii')
    return jsonify({'content': encoded, 'type': 'binary', 'encoding': 'base64'})


@app.route('/api/output/file/<path:filepath>', methods=['DELETE'])
def api_delete_file(filepath):
    full = OUTPUT_DIR / filepath
    if not full.is_file():
        abort(404)
    deleted = []
    truth = full.parent / (full.name + GROUND_TRUTH_SUFFIX)
    if truth.exists():
        truth.unlink()
        deleted.append(str(truth.relative_to(OUTPUT_DIR)).replace('\\', '/'))
    full.unlink()
    deleted.append(filepath)
    return jsonify({'deleted': deleted})


@app.route('/api/output/truth/<path:filepath>')
def api_output_truth(filepath):
    full = OUTPUT_DIR / filepath
    if not full.is_file():
        abort(404)
    try:
        return jsonify(json.loads(full.read_text(encoding='utf-8')))
    except Exception as e:
        abort(500, str(e))


@app.route('/api/generate', methods=['POST'])
def api_generate():
    body = request.get_json(force=True)
    fmt = body.get('format', 'csv')
    output_name = body.get('output_name') or f"sdg_{datetime.now().strftime('%H%M%S')}"
    target_size = body.get('target_size')
    record_count = body.get('record_count') or FILE_SIZE_PRESETS['small']
    scenario_ids = body.get('scenarios', [])
    seed = body.get('seed')

    job_id = str(uuid.uuid4())
    with _jobs_lock:
        _jobs[job_id] = {
            'job_id': job_id, 'status': 'queued', 'progress': 0,
            'current_file': None, 'files_done': 0, 'files_total': 1,
            'started_at': datetime.now().isoformat(), 'finished_at': None, 'error': None,
        }

    threading.Thread(
        target=_run_generation,
        args=(job_id, [fmt], output_name, target_size, record_count, scenario_ids, seed),
        daemon=True,
    ).start()
    return jsonify({'job_id': job_id})


@app.route('/api/generate/batch', methods=['POST'])
def api_generate_batch():
    body = request.get_json(force=True)
    formats = body.get('formats', ['csv'])
    output_name = body.get('output_name') or f"sdg_{datetime.now().strftime('%H%M%S')}"
    target_size = body.get('target_size')
    record_count = body.get('record_count') or FILE_SIZE_PRESETS['small']
    scenario_ids = body.get('scenarios', [])
    seed = body.get('seed')

    job_id = str(uuid.uuid4())
    with _jobs_lock:
        _jobs[job_id] = {
            'job_id': job_id, 'status': 'queued', 'progress': 0,
            'current_file': None, 'files_done': 0, 'files_total': len(formats),
            'started_at': datetime.now().isoformat(), 'finished_at': None, 'error': None,
        }

    threading.Thread(
        target=_run_generation,
        args=(job_id, formats, output_name, target_size, record_count, scenario_ids, seed),
        daemon=True,
    ).start()
    return jsonify({'job_id': job_id})


@app.route('/api/jobs/<job_id>')
def api_job_status(job_id):
    with _jobs_lock:
        job = _jobs.get(job_id)
    if not job:
        abort(404)
    return jsonify(job)


@app.route('/api/manifests')
def api_manifests():
    if not MANIFESTS_DIR.exists():
        return jsonify({'manifests': []})
    items = []
    for f in sorted(MANIFESTS_DIR.glob('manifest_*.json'), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            data = json.loads(f.read_text(encoding='utf-8'))
            items.append({
                'filename': f.name,
                'path': str(f.relative_to(_root)).replace('\\', '/'),
                'modified': datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                'summary': data,
            })
        except Exception:
            pass
    return jsonify({'manifests': items})


@app.route('/api/manifest/latest')
def api_manifest_latest():
    if not MANIFESTS_DIR.exists():
        return jsonify({})
    manifests = sorted(MANIFESTS_DIR.glob('manifest_*.json'), key=lambda f: f.stat().st_mtime, reverse=True)
    if not manifests:
        return jsonify({})
    try:
        return jsonify(json.loads(manifests[0].read_text(encoding='utf-8')))
    except Exception:
        return jsonify({})


@app.route('/api/stats')
def api_stats():
    total_files = 0
    total_size = 0
    files_with_truth = 0
    total_sensitive_values = 0
    by_format: dict = {}
    by_category: dict = {}

    roots = [('positive', POSITIVE_DIR), ('negative', NEGATIVE_DIR), ('edge_case', EDGE_CASES_DIR)]
    for category, root in roots:
        if not root.exists():
            continue
        for f in root.iterdir():
            if not f.is_file() or f.name.endswith('.truth.json'):
                continue
            total_files += 1
            sz = f.stat().st_size
            total_size += sz
            ext = f.suffix.lstrip('.')
            by_format[ext] = by_format.get(ext, 0) + 1
            by_category[category] = by_category.get(category, 0) + 1
            truth = f.parent / (f.name + GROUND_TRUTH_SUFFIX)
            if truth.exists():
                files_with_truth += 1
                try:
                    td = json.loads(truth.read_text(encoding='utf-8'))
                    total_sensitive_values += td.get('metadata', {}).get('total_sensitive_values', 0)
                except Exception:
                    pass

    return jsonify({
        'total_files': total_files,
        'total_size_bytes': total_size,
        'total_size_human': _format_size(total_size),
        'files_with_truth': files_with_truth,
        'total_sensitive_values': total_sensitive_values,
        'by_format': by_format,
        'by_category': by_category,
    })
