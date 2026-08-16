"""
Service de publication sur les réseaux sociaux
Data Engineering : APIs sociales
"""
import os
import json
import logging
from pathlib import Path
from django.conf import settings
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

logger = logging.getLogger(__name__)

class YouTubePublisher:
    """Publication sur YouTube"""
    
    SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
    
    def __init__(self, video):
        self.video = video
        self.credentials = None
        self.youtube = None
    
    def authenticate(self):
        """Authentification OAuth2 pour YouTube"""
        try:
            # Charger les credentials
            creds_path = Path(settings.BASE_DIR) / 'credentials' / 'youtube_credentials.json'
            
            if not creds_path.exists():
                logger.error("❌ Fichier de credentials YouTube manquant")
                return False
            
            # Charger les credentials existantes
            token_path = Path(settings.BASE_DIR) / 'credentials' / 'youtube_token.json'
            
            if token_path.exists():
                with open(token_path, 'r') as f:
                    creds_data = json.load(f)
                    self.credentials = Credentials.from_authorized_user_info(creds_data)
            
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
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur authentification YouTube : {e}")
            return False
    
    def publish(self, video_path, metadata):
        """Publie une vidéo sur YouTube"""
        try:
            if not self.youtube:
                if not self.authenticate():
                    return {'success': False, 'error': 'Authentification échouée'}
            
            body = {
                'snippet': {
                    'title': metadata.get('title', 'Vidéo sans titre'),
                    'description': metadata.get('description', ''),
                    'tags': metadata.get('hashtags', []),
                    'categoryId': '22'  # People & Blogs
                },
                'status': {
                    'privacyStatus': 'public',
                    'selfDeclaredMadeForKids': False
                }
            }
            
            media = MediaFileUpload(
                video_path,
                mimetype='video/mp4',
                resumable=True,
                chunksize=-1
            )
            
            request = self.youtube.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )
            
            response = request.execute()
            
            return {
                'success': True,
                'video_id': response['id'],
                'url': f"https://www.youtube.com/watch?v={response['id']}"
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur publication YouTube : {e}")
            return {'success': False, 'error': str(e)}
