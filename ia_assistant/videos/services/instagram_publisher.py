"""
Service de publication sur Instagram
Documentation: https://developers.facebook.com/docs/instagram-api/
"""
import os
import json
import logging
import requests
from pathlib import Path
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

class InstagramPublisher:
    """Publication sur Instagram"""
    
    def __init__(self, video):
        self.video = video
        self.video_id = video.id
        self.api_base = "https://graph.facebook.com/v18.0"
    
    def authenticate(self):
        """Authentification Instagram Graph API"""
        try:
            creds_path = Path(settings.BASE_DIR) / 'credentials' / 'instagram_credentials.json'
            
            if not creds_path.exists():
                return {
                    'success': False,
                    'error': 'Credentials Instagram manquants',
                    'simulation': True
                }
            
            with open(creds_path, 'r') as f:
                creds = json.load(f)
            
            return {
                'success': True,
                'access_token': creds.get('access_token'),
                'instagram_business_id': creds.get('instagram_business_id'),
                'simulation': True
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur auth Instagram : {e}")
            return {'success': False, 'error': str(e), 'simulation': True}
    
    def publish(self, video_path, metadata):
        """Publie une vidéo sur Instagram"""
        try:
            auth = self.authenticate()
            if not auth['success']:
                return self._simulate_publish(video_path, metadata)
            
            # Préparer les données
            caption = metadata.get('description', '')
            hashtags = metadata.get('hashtags', [])
            if isinstance(hashtags, str):
                hashtags = [h.strip() for h in hashtags.split() if h.startswith('#')]
            
            if hashtags:
                caption += '\n\n' + ' '.join(hashtags[:10])
            
            logger.info(f"📤 Publication Instagram : {caption[:50]}...")
            
            fake_id = f"SIM_INSTAGRAM_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
            
            return {
                'success': True,
                'video_id': fake_id,
                'url': f"https://www.instagram.com/p/{fake_id}",
                'platform': 'instagram',
                'simulation': True,
                'message': 'Simulation Instagram (API nécessite approbation Facebook)'
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur publication Instagram : {e}")
            return {
                'success': False,
                'error': str(e),
                'platform': 'instagram'
            }
    
    def _simulate_publish(self, video_path, metadata):
        """Simulation de publication"""
        fake_id = f"SIM_INSTAGRAM_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
        return {
            'success': True,
            'video_id': fake_id,
            'url': f"https://www.instagram.com/p/{fake_id}",
            'platform': 'instagram',
            'simulation': True,
            'message': '✅ Publication Instagram simulée'
        }
