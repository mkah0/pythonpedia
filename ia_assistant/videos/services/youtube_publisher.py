"""
Service de publication réelle sur YouTube avec OAuth 2.0
"""
import os
import json
import logging
from pathlib import Path
from datetime import datetime
from django.conf import settings
from django.utils import timezone

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

logger = logging.getLogger(__name__)

class YouTubePublisher:
    """Publication réelle sur YouTube avec OAuth 2.0"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/youtube.upload',
        'https://www.googleapis.com/auth/youtube.readonly'
    ]
    
    def __init__(self, video):
        self.video = video
        self.video_id = video.id
        self.credentials = None
        self.youtube = None
    
    def authenticate(self):
        """Authentification OAuth 2.0 pour YouTube"""
        try:
            # Chemins des fichiers
            creds_dir = Path(settings.BASE_DIR) / 'credentials'
            creds_dir.mkdir(exist_ok=True)
            
            creds_path = creds_dir / 'youtube_credentials.json'
            token_path = creds_dir / 'youtube_token.json'
            
            if not creds_path.exists():
                return {
                    'success': False,
                    'error': f'Fichier credentials manquant: {creds_path}',
                    'simulation': True
                }
            
            # Charger les credentials existantes
            if token_path.exists():
                with open(token_path, 'r') as f:
                    creds_data = json.load(f)
                    self.credentials = Credentials.from_authorized_user_info(
                        creds_data, self.SCOPES
                    )
            
            # Si pas de credentials ou invalides
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(creds_path), self.SCOPES
                    )
                    self.credentials = flow.run_local_server(port=0)
                
                # Sauvegarder le token
                with open(token_path, 'w') as f:
                    json.dump({
                        'token': self.credentials.token,
                        'refresh_token': self.credentials.refresh_token,
                        'token_uri': self.credentials.token_uri,
                        'client_id': self.credentials.client_id,
                        'client_secret': self.credentials.client_secret,
                        'scopes': self.credentials.scopes
                    }, f)
            
            self.youtube = build('youtube', 'v3', credentials=self.credentials)
            logger.info("✅ Authentification YouTube réussie")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"❌ Erreur authentification YouTube : {e}")
            return {'success': False, 'error': str(e), 'simulation': True}
    
    def publish(self, video_path, metadata, privacy='unlisted'):
        """
        Publie une vidéo sur YouTube
        
        Args:
            video_path (str): Chemin de la vidéo
            metadata (dict): Métadonnées (titre, description, hashtags)
            privacy (str): 'public', 'unlisted', 'private'
        
        Returns:
            dict: {'success': bool, 'video_id': str, 'url': str}
        """
        try:
            # Authentification
            auth_result = self.authenticate()
            if not auth_result['success']:
                # Mode simulation si credentials manquants
                return self._simulate_publish(video_path, metadata, privacy)
            
            # Nettoyer les hashtags
            hashtags = metadata.get('hashtags', [])
            if isinstance(hashtags, str):
                hashtags = [h.strip() for h in hashtags.split() if h.startswith('#')]
            hashtags = [h.strip('#') for h in hashtags][:15]
            
            # Construire la description
            description = metadata.get('description', '')
            if hashtags:
                description += '\n\n' + ' '.join([f'#{h}' for h in hashtags])
            
            # Corps de la requête
            body = {
                'snippet': {
                    'title': metadata.get('title', 'Vidéo sans titre')[:100],
                    'description': description[:5000],
                    'tags': hashtags,
                    'categoryId': metadata.get('categoryId', '22')
                },
                'status': {
                    'privacyStatus': privacy,
                    'selfDeclaredMadeForKids': False
                }
            }
            
            # Upload du fichier
            media = MediaFileUpload(
                video_path,
                mimetype='video/mp4',
                resumable=True,
                chunksize=-1
            )
            
            logger.info(f"📤 Publication YouTube : {body['snippet']['title']}")
            
            request = self.youtube.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )
            
            response = request.execute()
            
            video_id = response['id']
            url = f"https://www.youtube.com/watch?v={video_id}"
            
            # Mettre à jour les statistiques
            self.video.export_count += 1
            self.video.last_exported = timezone.now()
            self.video.save()
            
            logger.info(f"✅ Vidéo publiée : {url}")
            
            return {
                'success': True,
                'video_id': video_id,
                'url': url,
                'platform': 'youtube',
                'message': 'Vidéo publiée avec succès sur YouTube'
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur publication YouTube : {e}")
            return {
                'success': False,
                'error': str(e),
                'platform': 'youtube'
            }
    
    def _simulate_publish(self, video_path, metadata, privacy):
        """Simulation de publication (fallback)"""
        logger.info(f"📤 SIMULATION YouTube")
        logger.info(f"   Titre : {metadata.get('title', 'Sans titre')}")
        logger.info(f"   Visibilité : {privacy}")
        
        fake_id = f"SIM_YOUTUBE_{self.video_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
        
        return {
            'success': True,
            'video_id': fake_id,
            'url': f"https://www.youtube.com/watch?v={fake_id}",
            'platform': 'youtube',
            'simulation': True,
            'message': '✅ Publication simulée (credentials manquants)'
        }
