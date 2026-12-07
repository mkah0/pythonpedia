"""
Pythonpédia — service web REST.
Expose les endpoints /ws/topics, /ws/topic/<nom>, /ws/annuaire et la doc /.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TOPICS_FILE = DATA_DIR / "topics.json"
ANNUAIRE_FILE = DATA_DIR / "annuaire.json"

# Verrou pour éviter les écritures concurrentes sur les fichiers JSON
_lock = threading.Lock()


app = Flask(__name__)


# ----------------------------------------------------------------------
# Utilitaires de persistance
# ----------------------------------------------------------------------
def _load_json(path: Path, default):
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)

def _save_json(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def load_topics() -> dict:
    return _load_json(TOPICS_FILE, {})


def load_annuaire() -> list[str]:
    return _load_json(ANNUAIRE_FILE, [])


# ----------------------------------------------------------------------
# API publique
# ----------------------------------------------------------------------
@app.get("/ws/topics")
def ws_topics():
    """Liste des topics disponibles localement."""
    return jsonify(sorted(load_topics().keys()))


@app.get("/ws/topic/<path:nom>")
def ws_topic(nom: str):
    """Dictionnaire {item: [urls]} pour un topic donné."""
    topics = load_topics()
    if nom not in topics:
        abort(404, description=f"Topic '{nom}' inconnu")
    return jsonify(topics[nom])


@app.get("/ws/annuaire")
def ws_annuaire():
    """Liste des serveurs connus du projet."""
    return jsonify(load_annuaire())


# ----------------------------------------------------------------------
# Documentation publique
# ----------------------------------------------------------------------
@app.get("/")
def index():
    """Page d'accueil : documentation de l'API."""
    base = request.host_url.rstrip("/")
    return render_template("index.html", base=base,
                           topics=sorted(load_topics().keys()))


# ----------------------------------------------------------------------
# Gestion des erreurs (JSON homogène)
# ----------------------------------------------------------------------
@app.errorhandler(404)
def not_found(err):
    return jsonify({"erreur": "not found", "detail": str(err.description)}), 404


@app.errorhandler(500)
def server_error(err):
    return jsonify({"erreur": "internal error"}), 500


# ----------------------------------------------------------------------
# Entrée de programme
# ----------------------------------------------------------------------
if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    print(f"Pythonpédia démarré sur http://{host}:{port}")
    app.run(host=host, port=port, debug=False)

