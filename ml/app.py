"""
Servicio de analítica (Flask) - Elegant Men Barber
==================================================
Expone los resultados de minería de datos al sistema web (Node los reenvía en /api/analitica).

  GET  /health       -> estado del servicio y de la conexión a MySQL
  GET  /resumen      -> resultados de los modelos. Si la BD cambió desde el último
                        entrenamiento (huella de la tabla auditoria) reentrena automáticamente.
  POST /reentrenar   -> fuerza el reentrenamiento

Ejecutar:   python ml/app.py      (puerto 8000, o ML_PORT del .env)
"""
import json
import math
import os
import threading
import traceback

import numpy as np
from flask import Flask, Response, jsonify

import pipeline

app = Flask(__name__)
_candado = threading.Lock()
_cache = {'resultado': None, 'huella': None, 'error': None}


def _limpio(o):
    """Convierte tipos numpy/NaN a JSON válido."""
    if isinstance(o, dict):
        return {k: _limpio(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_limpio(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def _json(obj, status=200):
    return Response(json.dumps(_limpio(obj), ensure_ascii=False), status=status,
                    mimetype='application/json; charset=utf-8')


def _obtener(forzar=False):
    with _candado:                                   # un solo entrenamiento a la vez
        huella = pipeline.huella_bd()
        if forzar or _cache['resultado'] is None or _cache['huella'] != huella:
            res = pipeline.ejecutar_todo()
            _cache.update(resultado=res, huella=huella, error=None)
            res['recalculado'] = True
        else:
            res = dict(_cache['resultado'])
            res['recalculado'] = False
        return res


@app.get('/health')
def health():
    try:
        return jsonify(ok=True, huella=pipeline.huella_bd(), modelo_en_cache=_cache['resultado'] is not None)
    except Exception as e:                           # noqa: BLE001
        return jsonify(ok=False, error=str(e)), 500


@app.get('/resumen')
def resumen():
    try:
        return _json(_obtener())
    except ValueError as e:                          # datos insuficientes
        return _json({'error': str(e)}, 422)
    except Exception as e:                           # noqa: BLE001
        traceback.print_exc()
        return _json({'error': f'No se pudo ejecutar la analítica: {e}'}, 500)


@app.post('/reentrenar')
def reentrenar():
    try:
        return _json(_obtener(forzar=True))
    except ValueError as e:
        return _json({'error': str(e)}, 422)
    except Exception as e:                           # noqa: BLE001
        traceback.print_exc()
        return _json({'error': f'No se pudo reentrenar: {e}'}, 500)


if __name__ == '__main__':
    puerto = int(os.getenv('ML_PORT', 8000))
    print(f'Servicio de analítica en http://localhost:{puerto}')
    app.run(host='127.0.0.1', port=puerto, debug=False, threaded=True)
