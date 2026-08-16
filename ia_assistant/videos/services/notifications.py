"""
Service de notifications par email
"""
import logging
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)

class NotificationService:
    """Service de notifications par email"""
    
    @staticmethod
    def send_video_processed_email(user, video):
        """Email quand une vidéo est traitée"""
        subject = f"✅ Vidéo traitée : {video.title or 'Sans titre'}"
        
        html_message = render_to_string('videos/emails/video_processed.html', {
            'user': user,
            'video': video,
            'site_url': settings.SITE_URL
        })
        
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=html_message,
                fail_silently=False
            )
            logger.info(f"📧 Email envoyé à {user.email} pour la vidéo {video.id}")
            return True
        except Exception as e:
            logger.error(f"❌ Erreur envoi email : {e}")
            return False
    
    @staticmethod
    def send_video_published_email(user, video, platform, url):
        """Email quand une vidéo est publiée"""
        subject = f"📤 Vidéo publiée sur {platform} : {video.title or 'Sans titre'}"
        
        html_message = render_to_string('videos/emails/video_published.html', {
            'user': user,
            'video': video,
            'platform': platform,
            'url': url,
            'site_url': settings.SITE_URL
        })
        
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=html_message,
                fail_silently=False
            )
            logger.info(f"📧 Email publié envoyé à {user.email}")
            return True
        except Exception as e:
            logger.error(f"❌ Erreur envoi email : {e}")
            return False
