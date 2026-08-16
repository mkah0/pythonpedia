from django.db import models
from django.contrib.auth.models import User
import os

class Video(models.Model):

    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        related_name='videos',
        null=True,
        blank=True
    )

    STATUS_CHOICES = [
        ('uploaded', 'Uploadée'),
        ('compressing', 'Compression en cours'),
        ('processing', 'Analyse en cours'),
        ('analyzing', 'Génération des métadonnées'),
        ('ready', 'Prête'),
        ('error', 'Erreur'),
    ]
    
    # Fichier vidéo original
    file = models.FileField(upload_to='videos/original/', verbose_name="Vidéo source")
    compressed_file = models.FileField(upload_to='videos/compressed/', null=True, blank=True)
    
    # Métadonnées techniques
    duration = models.FloatField(null=True, blank=True, verbose_name="Durée (secondes)")
    resolution = models.CharField(max_length=20, null=True, blank=True, verbose_name="Résolution")
    file_size = models.BigIntegerField(null=True, blank=True, verbose_name="Taille (octets)")
    
    # Métadonnées générées par l'IA
    title = models.CharField(max_length=255, null=True, blank=True, verbose_name="Titre proposé")
    description = models.TextField(null=True, blank=True, verbose_name="Description")
    hashtags = models.CharField(max_length=500, null=True, blank=True, verbose_name="Hashtags")
    transcript = models.TextField(null=True, blank=True, verbose_name="Transcription")
    
    # Embeddings (stockés en fichiers .npy)
    text_embedding_path = models.CharField(max_length=255, null=True, blank=True)
    visual_embedding_path = models.CharField(max_length=255, null=True, blank=True)
    
    # Dossier des frames extraites
    frames_folder = models.CharField(max_length=255, null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='uploaded')
    error_message = models.TextField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    #
    exported_platforms = models.JSONField(default=list, blank=True)
    export_zip_path = models.CharField(max_length=255, null=True, blank=True)

    views_count = models.IntegerField(default=0)
    export_count = models.IntegerField(default=0)
    last_exported = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Vidéo {self.id} - {self.user.username if self.user else 'Anonyme'}"
    
    def get_frames_folder(self):
        """Retourne le chemin du dossier des frames"""
        return f"media/frames/{self.id}/"
    
    def get_exports_folder(self):
        """Retourne le chemin du dossier des exports"""
        return f"media/exports/{self.id}/"
    
    class Meta:
        ordering = ['-created_at']
