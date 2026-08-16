"""
Service de publication sur LinkedIn
Documentation: https://learn.microsoft.com/en-us/linkedin/
"""
import os
import json
import logging
import requests
from pathlib import Path
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

class LinkedInPublisher:
    """Publication sur LinkedIn"""
    
    def __init__(self, video):
        self.video = video
        self.video_id = video.id
        self.api_base = "https://api.linkedin.com/v2"
    
    def authenticate(self):
        """Authentification LinkedIn OAuth 2.0"""
        try:
            creds_path = Path(settings.BASE_DIR) / 'credentials' / 'linkedin_credentials.json'
            
            if not creds_path.exists():
                return {
                    'success': False,
                    'error': 'Credentials LinkedIn manquants',
                    'simulation': True
                }
            
            with open(creds_path, 'r') as f:
                creds = json.load(f)
            
            return {
                'success': True,
                'access_token': creds.get('access_token'),
                'person_id': creds.get('person_id'),
                'simulation': True
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur auth LinkedIn : {e}")
            return {'success': False, 'error': str(e), 'simulation': True}
    
    def publish(self, video_path, metadata):
        """Publie une vidéo sur LinkedIn"""
        try:
            auth = self.authenticate()
            if not auth['success']:
                return self._simulate_publish(video_path, metadata)
            
            # Préparer les données
            title = metadata.get('title', 'Vidéo sans titre')
            description = metadata.get('description', '')
            
            logger.info(f"📤 Publication LinkedIn : {title}")
            
            fake_id = f"SIM_LINKEDIN_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
            
            return {
                'success': True,
                'video_id': fake_id,
                'url': f"https://www.linkedin.com/feed/update/{fake_id}",
                'platform': 'linkedin',
                'simulation': True,
                'message': 'Simulation LinkedIn (API nécessite approbation)'
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur publication LinkedIn : {e}")
            return {
                'success': False,
                'error': str(e),
                'platform': 'linkedin'
            }
    
    def _simulate_publish(self, video_path, metadata):
        """Simulation de publication"""
        fake_id = f"SIM_LINKEDIN_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
        return {
            'success': True,
            'video_id': fake_id,
            'url': f"https://www.linkedin.com/feed/update/{fake_id}",
            'platform': 'linkedin',
            'simulation': True,
            'message': '✅ Publication LinkedIn simulée'
        }
