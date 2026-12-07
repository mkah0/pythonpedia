# Pythonpédia

Encyclopédie distribuée de références Python, exposant les données via une API REST et synchronisant les données entre serveurs par un client de collecte.

## Fonctionnalités

- `GET /ws/topics` : liste les topics disponibles sur ce serveur
- `GET /ws/topic/<nom>` : retourne les items et URL du topic spécifié
- `GET /ws/annuaire` : liste les serveurs connus du projet
- `GET /` : documentation de l'API

## Installation

```bash
pip install -r requirements.txt

PORT=8888 python app.py
