from __future__ import annotations

import argparse
import json
import logging
import os
import sqlite3
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TOPICS_FILE = DATA_DIR / "topics.json"
ANNUAIRE_FILE = DATA_DIR / "annuaire.json"
SQLITE_DIR = DATA_DIR / "sqlite"
SQLITE_JSON_DIR = DATA_DIR / "sqlite_json"
SQLITE_INDEX_FILE = DATA_DIR / "sqlite_index.json"

TIMEOUT = 3            # secondes
MAX_SERVEURS = 200     # garde-fou contre les boucles infinies

log = logging.getLogger("collecte")


# ----------------------------------------------------------------------
# E/S locales
# ----------------------------------------------------------------------
def charger(path: Path, default):
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def sauver(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def corriger_base_serveur(base: str) -> str:
    """Convertit une IP brute ou une URL incomplète en URL HTTP exploitable."""
    if not isinstance(base, str):
        return ""
    b = base.strip().rstrip("/")
    if not b:
        return ""
    if "://" not in b:
        b = "http://" + b
    parsed = urlparse(b)
    if not parsed.scheme or not parsed.netloc:
        return ""
    host = parsed.hostname
    if host and ":" not in parsed.netloc:
        port = parsed.port or 5000
        return f"{parsed.scheme}://{host}:{port}"
    return b


def est_fichier_sqlite(url: str) -> bool:
    """Vérifie s'il s'agit d'un lien vers une base SQLite."""
    if not url:
        return False
    lower = url.lower()
    return lower.endswith((".sqlite", ".sqlite3", ".db")) or "sqlite" in lower


def convertir_sqlite_en_json(db_path: Path) -> Path | None:
    """Exporte une base SQLite vers un fichier JSON."""
    if not db_path.exists():
        return None

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            )
        ]

        payload = {}
        for table in tables:
            rows = conn.execute(f"SELECT * FROM \"{table}\"").fetchall()
            payload[table] = [dict(row) for row in rows]

        SQLITE_JSON_DIR.mkdir(parents=True, exist_ok=True)
        json_path = SQLITE_JSON_DIR / f"{db_path.stem}.json"
        with json_path.open("w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)
            fp.write("\n")

        conn.close()
        log.info("Base SQLite convertie en JSON : %s", json_path)
        return json_path
    except sqlite3.DatabaseError as exc:
        log.warning("Impossible de convertir %s en JSON : %s", db_path, exc)
        return None


def telecharger_sqlite(url: str) -> str | None:
    """Télécharge un fichier SQLite distant, le convertit en JSON puis l'enregistre."""
    if not est_fichier_sqlite(url):
        return None

    parsed = urlparse(url)
    nom_fichier = Path(unquote(parsed.path)).name or "database.sqlite"
    if not nom_fichier:
        nom_fichier = "database.sqlite"

    SQLITE_DIR.mkdir(parents=True, exist_ok=True)
    destination = SQLITE_DIR / nom_fichier

    try:
        reponse = requests.get(url, timeout=TIMEOUT, stream=True)
        reponse.raise_for_status()
        with destination.open("wb") as fp:
            for morceau in reponse.iter_content(chunk_size=8192):
                if morceau:
                    fp.write(morceau)

        json_path = convertir_sqlite_en_json(destination)
        if json_path is None:
            return str(destination)
        return str(json_path)
    except requests.RequestException as exc:
        log.warning("Échec téléchargement SQLite %s : %s", url, exc)
        return None


# ----------------------------------------------------------------------
# Interrogation HTTP
# ----------------------------------------------------------------------
def get_json(base: str, chemin: str):
    """GET <base><chemin> et renvoie le JSON, ou None en cas d'échec."""
    base = corriger_base_serveur(base)
    if not base:
        return None
    url = f"{base}{chemin}"
    try:
        r = requests.get(url, timeout=TIMEOUT,
                         headers={"Accept": "application/json"})
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("Échec %s : %s", url, e)
        return None


# ----------------------------------------------------------------------
# Fusion
# ----------------------------------------------------------------------
def fusionner_topic(topics_locaux: dict, nom: str, distant: dict) -> bool:
    """Fusionne le contenu d'un topic distant en local.

    Renvoie True si la base locale a été modifiée.
    """
    if not isinstance(distant, dict):
        return False

    cible = topics_locaux.setdefault(nom, {})
    modifie = False

    for item, urls in distant.items():
        if not isinstance(urls, list):
            continue
        existantes = set(cible.get(item, []))
        nouvelles = set(urls) - existantes
        if nouvelles:
            cible[item] = sorted(existantes | nouvelles)
            modifie = True
    return modifie


def verifier_serveur(base: str) -> bool:
    """Vérifie qu'un serveur répond bien sur l'API minimale."""
    base = corriger_base_serveur(base)
    if not base:
        return False

    for chemin in ("/ws/topics", "/ws/annuaire"):
        data = get_json(base, chemin)
        if data is not None:
            return True
    return False


def fusionner_annuaire(annuaire: set[str], urls: list[str] | tuple[str, ...] | None) -> int:
    """Ajoute les URLs distantes validées à l'annuaire local."""
    if not urls:
        return 0

    ajoutes = 0
    for raw in urls:
        if not isinstance(raw, str):
            continue
        url = corriger_base_serveur(raw)
        if not url:
            continue
        if url in annuaire:
            continue
        if verifier_serveur(url):
            annuaire.add(url)
            ajoutes += 1
        else:
            log.warning("Annuaire ignoré : %s n'est pas un serveur valide", url)
    return ajoutes


def sauvegarder_annuaire(annuaire: set[str]) -> None:
    """Écrit immédiatement l'annuaire local sur disque."""
    sauver(ANNUAIRE_FILE, sorted(annuaire))


# ----------------------------------------------------------------------
# Collecte (BFS)
# ----------------------------------------------------------------------
def collecter(graines: list[str] | None = None) -> dict:
    graines = graines or []
    topics_locaux = charger(TOPICS_FILE, {})

    # On récupère d'abord les valeurs brutes, puis on les uniformise.
    annuaire_local_brut = charger(ANNUAIRE_FILE, [])
    annuaire = set()
    for raw in annuaire_local_brut:
        if not isinstance(raw, str):
            continue
        url = corriger_base_serveur(raw)
        if not url:
            continue
        if verifier_serveur(url):
            annuaire.add(url)

    for raw in graines:
        if not isinstance(raw, str):
            continue
        url = corriger_base_serveur(raw)
        if not url:
            continue
        if verifier_serveur(url):
            annuaire.add(url)

    if annuaire:
        sauvegarder_annuaire(annuaire)

    index_sqlite = charger(SQLITE_INDEX_FILE, {})

    a_visiter = sorted(annuaire)
    vus: set[str] = set()
    nb_modifs = 0
    serveurs_decouverts = 0

    while a_visiter and len(vus) < MAX_SERVEURS:
        base = a_visiter.pop(0)
        if base in vus:
            continue
        vus.add(base)

        # 1) Topics
        liste_topics = get_json(base, "/ws/topics")
        if not isinstance(liste_topics, list):
            continue

        # 2) Contenu de chaque topic / item
        for nom in liste_topics:
            if not isinstance(nom, str):
                continue
            contenu = get_json(base, f"/ws/topic/{requests.utils.quote(nom, safe='')}")
            if isinstance(contenu, dict) and fusionner_topic(topics_locaux, nom, contenu):
                nb_modifs += 1
                log.info("Topic '%s' enrichi depuis %s", nom, base)

                for item, urls in contenu.items():
                    if not isinstance(urls, list):
                        continue
                    for url in urls:
                        if not isinstance(url, str):
                            continue
                        fichier_sqlite = telecharger_sqlite(url)
                        if fichier_sqlite:
                            index_sqlite[url] = {
                                "topic": nom,
                                "item": item,
                                "fichier": fichier_sqlite,
                                "serveur": base,
                            }

        # 3) Annuaire distant
        distant = get_json(base, "/ws/annuaire")
        if isinstance(distant, list):
            nouveaux = fusionner_annuaire(annuaire, distant)
            serveurs_decouverts += nouveaux
            if nouveaux > 0:
                sauvegarder_annuaire(annuaire)
            for url in distant:
                if not isinstance(url, str):
                    continue
                u = corriger_base_serveur(url)
                if not u:
                    continue
                if not verifier_serveur(u):
                    continue
                if u in annuaire:
                    if u not in vus and u not in a_visiter:
                        a_visiter.append(u)
                    continue
                if u not in vus and u not in a_visiter:
                    annuaire.add(u)
                    a_visiter.append(u)

    # Sauvegarde finale : mets à jour les données locales
    sauver(TOPICS_FILE, topics_locaux)
    sauvegarder_annuaire(annuaire)
    sauver(SQLITE_INDEX_FILE, index_sqlite)

    log.info("Collecte terminée : %d serveurs visités, %d enrichissements, %d nouveaux serveurs.",
             len(vus), nb_modifs, serveurs_decouverts)
    return {
        "serveurs_vus": len(vus),
        "modifications": nb_modifs,
        "serveurs_decouverts": serveurs_decouverts,
        "topics": len(topics_locaux),
        "annuaire": sorted(annuaire),
        "fichiers_sqlite": len(index_sqlite),
    }


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collecte Pythonpédia")
    parser.add_argument("--seed", nargs="*", default=[],
                        help="URL(s) de serveur(s) de départ")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    stats = collecter(args.seed)
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
