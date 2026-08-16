"""
Service de publication sur TikTok
Documentation: https://developers.tiktok.com/
"""
import os
import json
import logging
import requests
from pathlib import Path
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

class TikTokPublisher:
    """Publication sur TikTok"""
    
    def __init__(self, video):
        self.video = video
        self.video_id = video.id
        
        # TikTok API endpoints
        self.api_base = "https://open-api.tiktok.com"
        self.upload_url = f"{self.api_base}/share/video/upload/"
        self.publish_url = f"{self.api_base}/share/video/publish/"
    
    def authenticate(self):
        """Authentification TikTok OAuth 2.0"""
        try:
            creds_path = Path(settings.BASE_DIR) / 'credentials' / 'tiktok_credentials.json'
            
            if not creds_path.exists():
                return {
                    'success': False,
                    'error': 'Credentials TikTok manquants',
                    'simulation': True
                }
            
            with open(creds_path, 'r') as f:
                creds = json.load(f)
            
            # Ici, on ferait un vrai appel OAuth
            # Pour l'instant, simulation
            return {
                'success': True,
                'access_token': 'SIMULATED_TOKEN',
                'simulation': True
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur auth TikTok : {e}")
            return {'success': False, 'error': str(e), 'simulation': True}
    
    def publish(self, video_path, metadata):
        """Publie une vidéo sur TikTok"""
        try:
            auth = self.authenticate()
            if not auth['success']:
                return self._simulate_publish(video_path, metadata)
            
            # Préparer les données
            title = metadata.get('title', 'Vidéo sans titre')[:150]
            hashtags = metadata.get('hashtags', [])
            if isinstance(hashtags, str):
                hashtags = [h.strip() for h in hashtags.split() if h.startswith('#')]
            
            # Construction du texte
            text = title
            if hashtags:
                text += '\n' + ' '.join(hashtags[:5])
            
            # Upload sur TikTok (simulé)
            logger.info(f"📤 Publication TikTok : {title}")
            
            fake_id = f"SIM_TIKTOK_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
            
            return {
                'success': True,
                'video_id': fake_id,
                'url': f"https://www.tiktok.com/@user/video/{fake_id}",
                'platform': 'tiktok',
                'simulation': True,
                'message': 'Simulation TikTok (API nécessite approbation entreprise)'
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur publication TikTok : {e}")
            return {
                'success': False,
                'error': str(e),
                'platform': 'tiktok'
            }
    
    def _simulate_publish(self, video_path, metadata):
        """Simulation de publication"""
        fake_id = f"SIM_TIKTOK_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
        return {
            'success': True,
            'video_id': fake_id,
            'url': f"https://www.tiktok.com/@user/video/{fake_id}",
            'platform': 'tiktok',
            'simulation': True,
            'message': '✅ Publication TikTok simulée'
        }
