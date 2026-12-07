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
```
## Lancement du serveur
```bash
PORT=8888 python app.py
```
## Client de collecte
```bash
python collecte.py --seed http://autre-serveur:8888
```
## Licence
Projet pédagogique, Master Data Science 2.

---

## Étape 3 : Initialiser Git et effectuer le premier commit

Ouvre un terminal et place-toi dans le répertoire du projet :

```bash
cd /chemin/vers/pythonpedia
```

### Vérifie que Git est installé
git --version

### Initialise le dépôt local
git init

### Ajoute tous les fichiers (le .gitignore prendra effet automatiquement)
git add .

### Vérifie ce qui va être commité (assure-toi que .env, venv etc. n'apparaissent pas)
git status

### Premier commit
git commit -m "Initial commit: Pythonpédia REST API and collection client"
