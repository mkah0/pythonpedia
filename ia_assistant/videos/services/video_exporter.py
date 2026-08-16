"""
Service d'export vidéo pour les plateformes
Data Engineering : Transformation et formatage
"""
import subprocess
import os
from pathlib import Path
from django.conf import settings
import logging
import shutil
import zipfile

logger = logging.getLogger(__name__)

class VideoExporter:
    """Service pour exporter les vidéos aux formats des plateformes"""
    
    def __init__(self, video):
        self.video = video
        self.video_path = video.file.path
        self.video_id = video.id
        self.export_dir = Path(settings.MEDIA_ROOT) / f'exports/{video.id}/'
        self.export_dir.mkdir(parents=True, exist_ok=True)
    
    def get_metadata_for_platform(self, platform):
        """Adapte les métadonnées pour une plateforme spécifique"""
        metadata = {
            'title': self.video.title or 'Vidéo sans titre',
            'description': self.video.description or '',
            'hashtags': self.video.hashtags or '',
        }
        
        if platform == 'youtube':
            # YouTube : description détaillée
            metadata['description'] = f"{metadata['description']}\n\n{metadata['hashtags']}"
            
        elif platform == 'tiktok':
            # TikTok : titre court
            metadata['title'] = metadata['title'][:50]
            metadata['hashtags'] = ' '.join(metadata['hashtags'].split()[:5])
            
        elif platform == 'instagram':
            # Instagram : description avec hastags en fin
            metadata['description'] = f"{metadata['description']}\n\n{metadata['hashtags']}"
            
        elif platform == 'linkedin':
            # LinkedIn : professionnel
            metadata['title'] = f"[PRO] {metadata['title']}"
        
        return metadata
    
    def export_for_youtube(self):
        """Export pour YouTube (16:9, 1920x1080)"""
        output_path = self.export_dir / 'youtube.mp4'
        
        cmd = [
            'ffmpeg',
            '-i', self.video_path,
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-vf', 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2',
            '-movflags', '+faststart',
            str(output_path),
            '-y'
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Générer le fichier de métadonnées
            metadata = self.get_metadata_for_platform('youtube')
            self._save_metadata('youtube', metadata)
            
            logger.info(f"✅ Export YouTube : {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"❌ Erreur export YouTube : {e}")
            return None
    
    def export_for_tiktok(self):
        """Export pour TikTok (9:16, 1080x1920)"""
        output_path = self.export_dir / 'tiktok.mp4'
        
        cmd = [
            'ffmpeg',
            '-i', self.video_path,
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2',
            '-movflags', '+faststart',
            str(output_path),
            '-y'
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Générer le fichier de métadonnées
            metadata = self.get_metadata_for_platform('tiktok')
            self._save_metadata('tiktok', metadata)
            
            logger.info(f"✅ Export TikTok : {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"❌ Erreur export TikTok : {e}")
            return None
    
    def export_for_instagram(self):
        """Export pour Instagram (1:1, 1080x1080)"""
        output_path = self.export_dir / 'instagram.mp4'
        
        cmd = [
            'ffmpeg',
            '-i', self.video_path,
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-vf', 'scale=1080:1080:force_original_aspect_ratio=decrease,pad=1080:1080:(ow-iw)/2:(oh-ih)/2',
            '-movflags', '+faststart',
            str(output_path),
            '-y'
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Générer le fichier de métadonnées
            metadata = self.get_metadata_for_platform('instagram')
            self._save_metadata('instagram', metadata)
            
            logger.info(f"✅ Export Instagram : {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"❌ Erreur export Instagram : {e}")
            return None
    
    def export_for_linkedin(self):
        """Export pour LinkedIn (16:9, 1280x720)"""
        output_path = self.export_dir / 'linkedin.mp4'
        
        cmd = [
            'ffmpeg',
            '-i', self.video_path,
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2',
            '-movflags', '+faststart',
            str(output_path),
            '-y'
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Générer le fichier de métadonnées
            metadata = self.get_metadata_for_platform('linkedin')
            self._save_metadata('linkedin', metadata)
            
            logger.info(f"✅ Export LinkedIn : {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"❌ Erreur export LinkedIn : {e}")
            return None
    
    def _save_metadata(self, platform, metadata):
        """Sauvegarde les métadonnées dans un fichier JSON"""
        import json
        
        metadata_file = self.export_dir / f'{platform}_metadata.json'
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    def export_all(self):
        """Export toutes les plateformes en une fois"""
        results = {
            'youtube': self.export_for_youtube(),
            'tiktok': self.export_for_tiktok(),
            'instagram': self.export_for_instagram(),
            'linkedin': self.export_for_linkedin(),
        }
        
        # Créer un ZIP
        zip_path = self.create_zip()
        if zip_path:
            results['zip'] = zip_path
        
        return results
    
    def create_zip(self):
        """Crée un fichier ZIP avec toutes les exports"""
        try:
            zip_path = self.export_dir / f'pack_{self.video_id}.zip'
            
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for file_path in self.export_dir.glob('*'):
                    if file_path.name != zip_path.name:
                        zipf.write(file_path, file_path.name)
            
            logger.info(f"✅ ZIP créé : {zip_path}")
            return str(zip_path)
            
        except Exception as e:
            logger.error(f"❌ Erreur création ZIP : {e}")
            return None
    
    def cleanup(self):
        """Nettoie les fichiers temporaires"""
        try:
            # Garder uniquement le ZIP
            for file_path in self.export_dir.glob('*.mp4'):
                file_path.unlink()
            for file_path in self.export_dir.glob('*.json'):
                file_path.unlink()
            logger.info(f"✅ Nettoyage terminé pour la vidéo {self.video_id}")
        except Exception as e:
            logger.error(f"❌ Erreur nettoyage : {e}")
