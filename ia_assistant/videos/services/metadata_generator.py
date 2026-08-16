"""
Service de génération de métadonnées avec Phi-3 (Ollama)
Data Science : Prompt Engineering et Fine-tuning contextuel
"""
import subprocess
import json
import logging
import re
from django.conf import settings

logger = logging.getLogger(__name__)

class MetadataGenerator:
    """Générateur de métadonnées pour les vidéos"""
    
    def __init__(self):
        self.model = "phi3:3.8b-mini-4k-instruct-q4_K_M"
        self.temperature = 0.7
        self.max_tokens = 500
    
    def generate_title_and_tags(self, transcript, video_duration=0):
        """
        Génère un titre, une description et des hashtags à partir de la transcription
        
        Args:
            transcript (str): Transcription de la vidéo
            video_duration (float): Durée en secondes
            
        Returns:
            dict: {
                'title': str,
                'description': str,
                'hashtags': list,
                'category': str,
                'keywords': list
            }
        """
        if not transcript or len(transcript.strip()) < 10:
            return self._fallback_metadata()
        
        # Construction du prompt (Prompt Engineering)
        prompt = self._build_prompt(transcript, video_duration)
        
        try:
            # Appel à Ollama
            response = self._call_ollama(prompt)
            
            # Parsing du JSON
            metadata = self._parse_response(response)
            
            # Validation et correction
            metadata = self._validate_metadata(metadata)
            
            logger.info(f"✅ Métadonnées générées : {metadata['title']}")
            return metadata
            
        except Exception as e:
            logger.error(f"❌ Erreur génération métadonnées : {e}")
            return self._fallback_metadata()
    
    def _build_prompt(self, transcript, duration):
        """Construit le prompt optimisé pour Phi-3"""
        
        # Estimation du nombre de mots
        word_count = len(transcript.split())
        
        # Durée en minutes
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        
        prompt = f"""Tu es un expert en marketing vidéo et en création de contenu pour les réseaux sociaux.

Voici la transcription d'une vidéo de {minutes}m{seconds}s (environ {word_count} mots) :

---
{transcript}
---

Analyse cette vidéo et génère les métadonnées suivantes au format JSON strict (sans texte supplémentaire) :

{{
    "title": "Titre accrocheur pour YouTube (max 60 caractères)",
    "description": "Description détaillée (max 150 mots) qui résume le contenu",
    "hashtags": ["hashtag1", "hashtag2", "hashtag3", "hashtag4", "hashtag5"],
    "category": "Catégorie principale (ex: Technologie, Éducation, Divertissement, Lifestyle, Business)",
    "keywords": ["mot-clé1", "mot-clé2", "mot-clé3"]
}}

Règles importantes :
1. Le titre doit être engageant et inclure un nombre ou une promesse si possible
2. Les hashtags doivent être pertinents et populaires
3. La description doit donner envie de regarder la vidéo
4. Le format JSON doit être valide

Réponds UNIQUEMENT avec le JSON."""
        
        return prompt
    
    def _call_ollama(self, prompt):
        """Appelle Ollama avec le prompt"""
        cmd = [
            "ollama", "run",
            self.model,
            prompt
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120  # 2 minutes max
            )
            
            if result.returncode != 0:
                raise Exception(f"Ollama error: {result.stderr}")
            
            return result.stdout.strip()
            
        except subprocess.TimeoutExpired:
            raise Exception("Timeout lors de l'appel à Ollama")
        except FileNotFoundError:
            raise Exception("Ollama n'est pas installé. Exécutez 'ollama pull phi3:3.8b-mini-4k-instruct-q4_K_M'")
    
    def _parse_response(self, response):
        """Parse la réponse JSON de Ollama"""
        try:
            # Méthode 1: Supprimer les backticks et tout ce qui n'est pas JSON
            start = response.find('{')
            end = response.rfind('}') + 1
            
            if start != -1 and end > start:
                json_str = response[start:end]
                # Nettoyer les caractères invisibles
                json_str = json_str.replace('```json', '').replace('```', '').strip()
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        # Méthode 2: Utiliser regex pour trouver les paires clé-valeur
        try:
            title_match = re.search(r'"title"\s*:\s*"([^"]+)"', response)
            description_match = re.search(r'"description"\s*:\s*"([^"]+)"', response)
            hashtags_match = re.findall(r'"#([^"]+)"', response)
            
            if title_match:
                result = {
                    'title': title_match.group(1),
                    'description': description_match.group(1) if description_match else '',
                    'hashtags': [f"#{tag}" for tag in hashtags_match] if hashtags_match else ['#video']
                }
                return result
        except Exception:
            pass
        
        # Méthode 3: Si tout échoue, on essaie de parser la réponse comme un texte simple
        if response and len(response) < 100:
            return {
                'title': response[:60],
                'description': '',
                'hashtags': ['#video']
            }
        
        raise ValueError("Aucun JSON trouvé dans la réponse")
    
    def _validate_metadata(self, metadata):
        """Valide et corrige les métadonnées"""
        # Valeurs par défaut
        default = {
            'title': 'Vidéo sans titre',
            'description': '',
            'hashtags': ['#video', '#contenu'],
            'category': 'Général',
            'keywords': ['vidéo']
        }
        
        # Titre
        if not metadata.get('title') or len(metadata['title']) < 5:
            metadata['title'] = default['title']
        elif len(metadata['title']) > 60:
            metadata['title'] = metadata['title'][:57] + '...'
        
        # Description
        if not metadata.get('description'):
            metadata['description'] = default['description']
        
        # Hashtags
        if not metadata.get('hashtags') or not isinstance(metadata['hashtags'], list):
            metadata['hashtags'] = default['hashtags']
        else:
            # S'assurer que les hashtags commencent par #
            metadata['hashtags'] = [
                f"#{tag.strip('#')}" if not tag.startswith('#') else tag
                for tag in metadata['hashtags'][:10]
            ]
        
        # Catégorie
        if not metadata.get('category'):
            metadata['category'] = default['category']
        
        # Keywords
        if not metadata.get('keywords') or not isinstance(metadata['keywords'], list):
            metadata['keywords'] = default['keywords']
        
        return metadata
    
    def _fallback_metadata(self):
        """Métadonnées par défaut en cas d'échec"""
        return {
            'title': 'Vidéo sans titre',
            'description': 'Vidéo générée automatiquement',
            'hashtags': ['#video', '#contenu', '#creation'],
            'category': 'Général',
            'keywords': ['vidéo', 'contenu']
        }
    
    def generate_platform_specific(self, metadata, platform):
        """
        Adapte les métadonnées pour une plateforme spécifique
        
        Args:
            metadata (dict): Métadonnées générées
            platform (str): 'youtube', 'tiktok', 'instagram', 'linkedin'
            
        Returns:
            dict: Métadonnées adaptées
        """
        adapted = metadata.copy()
        
        if platform == 'youtube':
            # YouTube : titres longs, descriptions détaillées
            pass
            
        elif platform == 'tiktok':
            # TikTok : titres courts, hashtags nombreux
            adapted['title'] = metadata['title'][:50]
            adapted['hashtags'] = metadata['hashtags'][:8]
            
        elif platform == 'instagram':
            # Instagram : description engageante
            adapted['title'] = metadata['title'][:40]
            adapted['hashtags'] = metadata['hashtags'][:6]
            
        elif platform == 'linkedin':
            # LinkedIn : professionnel
            adapted['hashtags'] = [f"#{tag}" for tag in ['Business', 'Innovation']]
        
        return adapted
