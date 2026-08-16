"""
Service de génération d'embeddings pour les vidéos
Data Science : Vectorisation sémantique
"""
import numpy as np
import logging
from pathlib import Path
from django.conf import settings
from sentence_transformers import SentenceTransformer
import pickle

logger = logging.getLogger(__name__)

# Singleton pour éviter de recharger le modèle à chaque requête
_model_instance = None

class EmbeddingService:
    """Service pour générer et gérer les embeddings"""
    
    def __init__(self):
        global _model_instance
        
        if _model_instance is not None:
            self.model = _model_instance
            self.embedding_dim = 384
            return
        
        self.model_name = 'all-MiniLM-L6-v2'
        model_path = Path(settings.MODELS_DIR) / 'sentence-transformers' / 'all-MiniLM-L6-v2'
        
        if model_path.exists():
            logger.info(f"📥 Chargement du modèle depuis {model_path}")
            self.model = SentenceTransformer(str(model_path))
        else:
            logger.info("📥 Téléchargement du modèle all-MiniLM-L6-v2")
            self.model = SentenceTransformer(self.model_name)
        
        self.embedding_dim = 384
        
        # Stocker en singleton
        _model_instance = self.model
    
    def generate_text_embedding(self, text):
        """
        Génère un embedding à partir d'un texte
        
        Args:
            text (str): Texte à vectoriser
            
        Returns:
            np.ndarray: Vecteur de dimension 384
        """
        if not text or len(text.strip()) < 10:
            logger.warning("⚠️ Texte trop court pour générer un embedding")
            return np.zeros(self.embedding_dim)
        
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            # Normalisation L2
            embedding = embedding / np.linalg.norm(embedding)
            return embedding
        except Exception as e:
            logger.error(f"❌ Erreur génération embedding: {e}")
            return np.zeros(self.embedding_dim)
    
    def save_embedding(self, video, embedding, embedding_type='text'):
        """
        Sauvegarde l'embedding dans un fichier .npy
        
        Args:
            video: Instance de Video
            embedding: np.ndarray
            embedding_type: 'text' ou 'visual'
        """
        try:
            # Créer le dossier embeddings
            embed_dir = Path(settings.MEDIA_ROOT) / 'embeddings'
            embed_dir.mkdir(parents=True, exist_ok=True)
            
            # Chemin du fichier
            filename = embed_dir / f"{video.id}_{embedding_type}.npy"
            
            # Sauvegarder
            np.save(filename, embedding)
            
            # Mettre à jour le modèle
            if embedding_type == 'text':
                video.text_embedding_path = str(filename)
            else:
                video.visual_embedding_path = str(filename)
            
            video.save()
            logger.info(f"✅ Embedding {embedding_type} sauvegardé pour vidéo {video.id}")
            
        except Exception as e:
            logger.error(f"❌ Erreur sauvegarde embedding: {e}")
    
    def load_embedding(self, video, embedding_type='text'):
        """
        Charge un embedding depuis un fichier .npy
        
        Args:
            video: Instance de Video
            embedding_type: 'text' ou 'visual'
            
        Returns:
            np.ndarray or None
        """
        try:
            path_key = 'text_embedding_path' if embedding_type == 'text' else 'visual_embedding_path'
            path = getattr(video, path_key)
            
            if not path or not Path(path).exists():
                return None
            
            embedding = np.load(path)
            return embedding
            
        except Exception as e:
            logger.error(f"❌ Erreur chargement embedding: {e}")
            return None
    
    def find_similar_videos(self, query, top_k=5):
        """
        Trouve les vidéos les plus similaires à une requête
        
        Args:
            query (str): Texte de recherche
            top_k (int): Nombre de résultats
            
        Returns:
            list: Liste de (video_id, score) triés par similarité
        """
        from videos.models import Video
        
        try:
            # Générer l'embedding de la requête
            query_embedding = self.generate_text_embedding(query)
            
            if np.linalg.norm(query_embedding) == 0:
                return []
            
            # Récupérer toutes les vidéos avec embeddings
            videos = Video.objects.exclude(text_embedding_path__isnull=True)
            videos = videos.exclude(text_embedding_path='')
            
            if not videos:
                return []
            
            results = []
            for video in videos:
                embedding = self.load_embedding(video, 'text')
                if embedding is not None:
                    # Similarité cosinus
                    similarity = np.dot(query_embedding, embedding)
                    results.append((video.id, similarity, video.title))
            
            # Trier par similarité décroissante
            results.sort(key=lambda x: x[1], reverse=True)
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"❌ Erreur recherche similaire: {e}")
            return []
