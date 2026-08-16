# Dockerfile pour IA Assistant Vidéo
FROM python:3.11-slim

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

# Installer FFmpeg et dépendances système
RUN apt-get update && apt-get install -y \
    ffmpeg \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Installer Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Créer le dossier de travail
WORKDIR /app

# Copier les fichiers de dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code
COPY . .

# Télécharger les modèles
RUN python download_models.py

# Exposer le port
EXPOSE 8000

# Commande de démarrage
CMD ["sh", "-c", "ollama serve & sleep 5 && python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
