import os
import subprocess
import sys
import torch
from pathlib import Path

# Configuration des dossiers
MODELS_DIR = Path("models")
WHISPER_DIR = MODELS_DIR / "whisper"
SENTENCE_DIR = MODELS_DIR / "sentence-transformers"
MOBILENET_DIR = MODELS_DIR / "mobilenet"
PHI3_DIR = MODELS_DIR / "phi3"

# Créer les dossiers
for d in [MODELS_DIR, WHISPER_DIR, SENTENCE_DIR, MOBILENET_DIR, PHI3_DIR]:
    d.mkdir(parents=True, exist_ok=True)

print("=== TÉLÉCHARGEMENT DES MODÈLES ===\n")

# 1. Whisper tiny (CORRECTION)
print("📥 Téléchargement de Whisper tiny...")
try:
    import whisper
    # La bonne syntaxe pour charger un modèle Whisper
    model = whisper.load_model("tiny", download_root=str(WHISPER_DIR))
    print("✅ Whisper tiny téléchargé avec succès")
    print(f"   📁 Emplacement : {WHISPER_DIR}")
except Exception as e:
    print(f"❌ Erreur Whisper : {e}")
    print("   💡 Alternative : installez whisper avec 'pip install openai-whisper'")
print()

# 2. Sentence Transformers (inchangé)
print("📥 Téléchargement de sentence-transformers (all-MiniLM-L6-v2)...")
try:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2', cache_folder=str(SENTENCE_DIR))
    print("✅ Sentence Transformers téléchargé avec succès")
    print(f"   📁 Emplacement : {SENTENCE_DIR}")
except Exception as e:
    print(f"❌ Erreur Sentence Transformers : {e}")
print()

# 3. MobileNetV2 (simplifié)
print("📥 Téléchargement de MobileNetV2 (vision)...")
try:
    import torchvision.models as models
    # On charge le modèle sans l'enregistrer (torch le met en cache)
    model = models.mobilenet_v2(pretrained=True)
    model.eval()
    # On le sauvegarde proprement
    torch.save(model.state_dict(), MOBILENET_DIR / "mobilenetv2.pth")
    print("✅ MobileNetV2 téléchargé avec succès")
    print(f"   📁 Emplacement : {MOBILENET_DIR}")
except Exception as e:
    print(f"❌ Erreur MobileNetV2 : {e}")
print()

# 4. Phi-3 via Ollama (vérification)
print("📥 Vérification de Phi-3 Mini via Ollama...")
print("   ⚠️  Téléchargement de 2.3 Go - peut prendre 10-15 minutes")
try:
    # Vérifier si Ollama est installé
    result = subprocess.run(["ollama", "--version"], capture_output=True, text=True)
    if result.returncode == 0:
        print("   ✅ Ollama est installé")
        
        # Vérifier si Phi-3 est déjà présent
        check = subprocess.run(["ollama", "list"], capture_output=True, text=True)
        if "phi3" in check.stdout:
            print("   ✅ Phi-3 est déjà installé")
        else:
            print("   ⬇️  Téléchargement de Phi-3...")
            subprocess.run(["ollama", "pull", "phi3:3.8b-mini-4k-instruct-q4_K_M"], check=True)
            print("   ✅ Phi-3 téléchargé avec succès")
    else:
        print("   ❌ Ollama n'est pas installé")
        print("   💡 Installez Ollama : https://ollama.com/download")
        print("   💡 Puis exécutez : ollama pull phi3:3.8b-mini-4k-instruct-q4_K_M")
except Exception as e:
    print(f"   ❌ Erreur : {e}")
print()

print("=" * 50)
print("📋 RÉSUMÉ DES MODÈLES INSTALLÉS")
print("=" * 50)

# Vérifier les fichiers installés
if WHISPER_DIR.exists():
    whisper_files = list(WHISPER_DIR.rglob("*"))
    print(f"✅ Whisper : {len(whisper_files)} fichiers trouvés")
else:
    print("❌ Whisper : Dossier non trouvé")

if SENTENCE_DIR.exists():
    sentence_files = list(SENTENCE_DIR.rglob("*"))
    print(f"✅ Sentence Transformers : {len(sentence_files)} fichiers trouvés")
else:
    print("❌ Sentence Transformers : Dossier non trouvé")

if MOBILENET_DIR.exists():
    mobilenet_files = list(MOBILENET_DIR.rglob("*"))
    print(f"✅ MobileNetV2 : {len(mobilenet_files)} fichiers trouvés")
else:
    print("❌ MobileNetV2 : Dossier non trouvé")

print("\n🎉 Téléchargement terminé !")
print("💡 Pour lancer le serveur : python manage.py runserver")
