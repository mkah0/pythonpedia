"""
Service de traitement vidéo
Extraction des frames, transcription audio, compression
"""
import os
import subprocess
import cv2
import whisper
import numpy as np
from pathlib import Path
from django.conf import settings
import json
import logging

logger = logging.getLogger(__name__)

class VideoProcessor:
    """Classe pour traiter les vidéos"""
    
    def __init__(self, video_instance):
        self.video = video_instance
        self.video_path = video_instance.file.path
        self.video_id = video_instance.id
        self.frames_dir = Path(settings.MEDIA_ROOT) / f"frames/{self.video_id}/"
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        
        # Charger Whisper (une seule fois pour toutes les vidéos)
        self.whisper_model = None
        
    def get_duration(self):
        """Extraire la durée de la vidéo avec FFprobe"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                self.video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            duration = float(result.stdout.strip())
            self.video.duration = duration
            self.video.save(update_fields=['duration'])
            return duration
        except Exception as e:
            logger.error(f"Erreur durée: {e}")
            return None
    
    def get_resolution(self):
        """Extraire la résolution avec OpenCV"""
        try:
            cap = cv2.VideoCapture(self.video_path)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
            resolution = f"{width}x{height}"
            self.video.resolution = resolution
            self.video.save(update_fields=['resolution'])
            return resolution
        except Exception as e:
            logger.error(f"Erreur résolution: {e}")
            return None
    
    def compress_video(self):
        """Compresser la vidéo avec FFmpeg"""
        try:
            # Créer le dossier compressé
            compress_dir = Path(settings.MEDIA_ROOT) / "videos/compressed/"
            compress_dir.mkdir(parents=True, exist_ok=True)
            
            input_path = self.video_path
            output_path = compress_dir / f"{self.video_id}_compressed.mp4"
            
            # Commande FFmpeg (compression légère)
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-c:v', 'libx264',
                '-crf', '28',  # Qualité (23 = bonne, 28 = plus légère)
                '-preset', 'fast',
                '-c:a', 'aac',
                '-b:a', '128k',
                '-movflags', '+faststart',
                str(output_path)
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            
            # Mettre à jour le champ compressed_file
            self.video.compressed_file = f"videos/compressed/{self.video_id}_compressed.mp4"
            self.video.save(update_fields=['compressed_file'])
            
            logger.info(f"✅ Compression réussie : {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"❌ Erreur compression: {e}")
            return None
    
    def extract_frames(self, interval=5, max_frames=30):
        """
        Extraire des frames de la vidéo
        interval : toutes les X secondes
        max_frames : nombre max de frames à extraire
        """
        try:
            cap = cv2.VideoCapture(self.video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0
            
            # Calculer le pas (en frames)
            frame_step = int(fps * interval)
            if frame_step == 0:
                frame_step = 1
            
            # Limiter le nombre de frames
            max_steps = min(max_frames, int(duration / interval) + 1)
            
            extracted = []
            frame_count = 0
            
            for i in range(0, total_frames, frame_step):
                if len(extracted) >= max_frames:
                    break
                    
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                
                if ret:
                    # Redimensionner pour économiser de l'espace
                    frame = cv2.resize(frame, (640, 360))
                    
                    # Sauvegarder
                    frame_path = self.frames_dir / f"frame_{len(extracted):04d}.jpg"
                    cv2.imwrite(str(frame_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    extracted.append(str(frame_path))
                    
                    # Libérer la mémoire
                    frame = None
            
            cap.release()
            cv2.destroyAllWindows()
            
            logger.info(f"✅ {len(extracted)} frames extraites")
            
            # Sauvegarder le chemin dans la base
            self.video.frames_folder = str(self.frames_dir)
            self.video.save(update_fields=['frames_folder'])
            
            return extracted
            
        except Exception as e:
            logger.error(f"❌ Erreur extraction frames: {e}")
            return []
    
    def transcribe_audio(self):
        """
        Transcrire l'audio avec Whisper
        """
        try:
            # Charger Whisper (si pas déjà chargé)
            if self.whisper_model is None:
                model_path = Path(settings.MODELS_DIR) / "whisper"
                self.whisper_model = whisper.load_model(
                    "tiny",
                    download_root=str(model_path)
                )
            
            # Extraire l'audio temporairement
            audio_path = Path(settings.MEDIA_ROOT) / f"temp/{self.video_id}.wav"
            audio_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Commande FFmpeg pour extraire l'audio
            cmd = [
                'ffmpeg',
                '-i', self.video_path,
                '-vn',
                '-acodec', 'pcm_s16le',
                '-ar', '16000',
                '-ac', '1',
                str(audio_path),
                '-y'  # Écraser si existe
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            
            # Transcrire avec Whisper
            result = self.whisper_model.transcribe(str(audio_path))
            transcript = result['text']
            
            # Nettoyer l'audio temporaire
            # audio_path.unlink(missing_ok=True)
            
            # Sauvegarder la transcription
            self.video.transcript = transcript
            self.video.save(update_fields=['transcript'])
            
            logger.info(f"✅ Transcription : {len(transcript)} caractères")
            return transcript
            
        except Exception as e:
            logger.error(f"❌ Erreur transcription: {e}")
            return ""
    
    def process(self):
        """
        Pipeline complet de traitement
        """
        logger.info(f"🚀 Début du traitement de la vidéo {self.video_id}")
        
        # Mise à jour du statut
        self.video.status = 'compressing'
        self.video.save(update_fields=['status'])
        
        # 1. Métadonnées
        self.get_duration()
        self.get_resolution()
        
        # 2. Compression
        self.compress_video()
        
        # 3. Extraction des frames
        self.video.status = 'processing'
        self.video.save(update_fields=['status'])
        frames = self.extract_frames()
        
        # 4. Transcription
        transcript = self.transcribe_audio()
        
        # 5. Prêt pour l'analyse
        self.video.status = 'ready'
        self.video.save(update_fields=['status'])
        
        logger.info(f"✅ Traitement terminé pour la vidéo {self.video_id}")
        
        return {
            'duration': self.video.duration,
            'resolution': self.video.resolution,
            'frames': len(frames),
            'transcript': transcript[:200] + '...' if len(transcript) > 200 else transcript
        }
