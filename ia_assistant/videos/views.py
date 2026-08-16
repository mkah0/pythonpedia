from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, FileResponse, Http404
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Avg
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta

from .models import Video
from .forms import VideoUploadForm
from .services.video_processor import VideoProcessor
from .services.metadata_generator import MetadataGenerator
from .services.embedding_service import EmbeddingService
from .services.video_exporter import VideoExporter
from .services.youtube_publisher import YouTubePublisher

from django.utils import timezone


logger = logging.getLogger(__name__)

# =============================================
# PUBLICATION MULTI-PLATEFORMES
# =============================================

from .services.tiktok_publisher import TikTokPublisher
from .services.instagram_publisher import InstagramPublisher
from .services.linkedin_publisher import LinkedInPublisher
from .services.notifications import NotificationService

@csrf_exempt
@login_required
def publish_to_tiktok(request, video_id):
    """Publie une vidéo sur TikTok"""
    try:
        video = Video.objects.get(id=video_id, user=request.user)
        
        if video.status != 'ready':
            return JsonResponse({'success': False, 'error': 'Vidéo non prête'})
        
        exporter = VideoExporter(video)
        video_path = exporter.export_for_tiktok()
        
        if not video_path:
            return JsonResponse({'success': False, 'error': 'Erreur export'})
        
        metadata = {
            'title': video.title or 'Vidéo sans titre',
            'description': video.description or '',
            'hashtags': video.hashtags.split() if video.hashtags else []
        }
        
        publisher = TikTokPublisher(video)
        result = publisher.publish(video_path, metadata)
        
        return JsonResponse(result)
        
    except Video.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
def publish_to_instagram(request, video_id):
    """Publie une vidéo sur Instagram"""
    # Similaire à TikTok
    pass

@csrf_exempt
@login_required
def publish_to_linkedin(request, video_id):
    """Publie une vidéo sur LinkedIn"""
    # Similaire à TikTok
    pass


# =============================================
# ANALYTIQUES
# =============================================

@login_required
def analytics(request):
    """Page d'analytiques avancées"""
    user_videos = Video.objects.filter(user=request.user)
    
    # Données pour les graphiques
    videos = user_videos.order_by('created_at')
    labels = [v.created_at.strftime('%d/%m/%Y') for v in videos]
    views_data = [v.views_count for v in videos]
    engagement_data = [min(100, (v.views_count / 10) * 100) for v in videos]
    
    context = {
        'total_views': user_videos.aggregate(Sum('views_count'))['views_count__sum'] or 0,
        'total_exports': user_videos.aggregate(Sum('export_count'))['export_count__sum'] or 0,
        'avg_engagement': round(sum(engagement_data) / len(engagement_data) if engagement_data else 0, 1),
        'labels': json.dumps(labels),
        'views_data': json.dumps(views_data),
        'engagement_data': json.dumps(engagement_data),
    }
    
    return render(request, 'videos/analytics.html', context)
# =============================================
# UPLOAD ET TRAITEMENT VIDÉO
# =============================================

def upload_video(request):
    """Uploader une vidéo et lancer le traitement complet"""
    if request.method == 'POST':
        form = VideoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save(commit=False)
            if request.user.is_authenticated:
                video.user = request.user
            video.file_size = video.file.size
            video.save()
            
            try:
                # 1. Traitement vidéo (extraction frames, transcription)
                processor = VideoProcessor(video)
                result = processor.process()
                
                # 2. Génération des métadonnées avec Phi-3
                if video.transcript and len(video.transcript.strip()) > 20:
                    generator = MetadataGenerator()
                    metadata = generator.generate_title_and_tags(
                        video.transcript,
                        video.duration or 0
                    )
                    
                    video.title = metadata.get('title', '')
                    video.description = metadata.get('description', '')
                    video.hashtags = ' '.join(metadata.get('hashtags', []))
                    video.save()
                    
                    # 3. Génération de l'embedding
                    embed_service = EmbeddingService()
                    embedding = embed_service.generate_text_embedding(video.transcript)
                    embed_service.save_embedding(video, embedding, 'text')
                    
                    messages.success(request, f"✅ Vidéo traitée ! Titre : {video.title}")
                else:
                    messages.warning(request, "⚠️ Vidéo traitée mais pas de transcription suffisante (audio trop court ou inaudible)")
                    
            except Exception as e:
                video.status = 'error'
                video.error_message = str(e)
                video.save()
                messages.error(request, f"❌ Erreur : {e}")
                logger.error(f"Erreur traitement vidéo {video.id}: {e}")
            
            return redirect('video_detail', video_id=video.id)
    else:
        form = VideoUploadForm()
    
    return render(request, 'videos/upload.html', {'form': form})


def video_detail(request, video_id):
    """Voir les détails d'une vidéo"""
    video = get_object_or_404(Video, id=video_id)
    
    # Récupérer les frames si elles existent
    frames = []
    if video.frames_folder:
        folder = Path(video.frames_folder)
        if folder.exists():
            frames = sorted([f.name for f in folder.glob("*.jpg")])
    
    return render(request, 'videos/detail.html', {
        'video': video,
        'frames': frames,
    })


def video_list(request):
    """Lister toutes les vidéos"""
    videos = Video.objects.all().order_by('-created_at')
    return render(request, 'videos/list.html', {'videos': videos})


# =============================================
# API
# =============================================

@csrf_exempt
def process_video_api(request, video_id):
    """API pour traiter une vidéo (pour les tests)"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)
    
    try:
        video = Video.objects.get(id=video_id)
        processor = VideoProcessor(video)
        result = processor.process()
        return JsonResponse({
            'success': True,
            'video_id': video_id,
            'result': result
        })
    except Video.DoesNotExist:
        return JsonResponse({'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def regenerate_metadata(request, video_id):
    """Régénère les métadonnées pour une vidéo existante"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)
    
    try:
        video = Video.objects.get(id=video_id)
        
        if not video.transcript or len(video.transcript.strip()) < 10:
            return JsonResponse({
                'success': False,
                'error': 'Pas de transcription suffisante'
            })
        
        generator = MetadataGenerator()
        metadata = generator.generate_title_and_tags(video.transcript, video.duration or 0)
        
        video.title = metadata.get('title', '')
        video.description = metadata.get('description', '')
        video.hashtags = ' '.join(metadata.get('hashtags', []))
        video.save()
        
        return JsonResponse({
            'success': True,
            'metadata': metadata
        })
        
    except Video.DoesNotExist:
        return JsonResponse({'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def update_metadata(request, video_id):
    """API pour mettre à jour les métadonnées"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)
    
    try:
        data = json.loads(request.body)
        video = Video.objects.get(id=video_id)
        
        if 'title' in data:
            video.title = data['title']
        if 'description' in data:
            video.description = data['description']
        if 'hashtags' in data:
            video.hashtags = data['hashtags']
        
        video.save()
        
        return JsonResponse({
            'success': True,
            'video_id': video_id
        })
        
    except Video.DoesNotExist:
        return JsonResponse({'error': 'Vidéo non trouvée'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON invalide'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# =============================================
# RECHERCHE SÉMANTIQUE
# =============================================

def semantic_search(request):
    """Page de recherche sémantique"""
    results = []
    query = ''
    
    if request.method == 'POST':
        query = request.POST.get('query', '').strip()
        if query:
            embed_service = EmbeddingService()
            results = embed_service.find_similar_videos(query, top_k=10)
    
    # Récupérer les vidéos pour l'affichage
    videos_data = []
    for video_id, score, title in results:
        try:
            video = Video.objects.get(id=video_id)
            videos_data.append({
                'video': video,
                'score': round(score * 100, 1),
                'similarity': score
            })
        except Video.DoesNotExist:
            pass
    
    return render(request, 'videos/search.html', {
        'query': query,
        'results': videos_data
    })


# =============================================
# EXPORT
# =============================================

def export_platform(request, video_id, platform):
    """Exporte une vidéo pour une plateforme spécifique"""
    try:
        video = Video.objects.get(id=video_id)
        exporter = VideoExporter(video)
        
        # Exporter selon la plateforme
        export_methods = {
            'youtube': exporter.export_for_youtube,
            'tiktok': exporter.export_for_tiktok,
            'instagram': exporter.export_for_instagram,
            'linkedin': exporter.export_for_linkedin,
        }
        
        if platform not in export_methods:
            return JsonResponse({'error': 'Plateforme non supportée'}, status=400)
        
        export_path = export_methods[platform]()
        
        if not export_path or not Path(export_path).exists():
            return JsonResponse({'error': 'Erreur lors de l\'export'}, status=500)
        
        return FileResponse(
            open(export_path, 'rb'),
            as_attachment=True,
            filename=f'{platform}_{video.id}.mp4'
        )
        
    except Video.DoesNotExist:
        return JsonResponse({'error': 'Vidéo non trouvée'}, status=404)


def export_all(request, video_id):
    """Exporte toutes les plateformes en un ZIP"""
    try:
        video = Video.objects.get(id=video_id)
        exporter = VideoExporter(video)
        results = exporter.export_all()
        
        if not results.get('zip'):
            return JsonResponse({'error': 'Erreur lors de l\'export'}, status=500)
        
        zip_path = results['zip']
        return FileResponse(
            open(zip_path, 'rb'),
            as_attachment=True,
            filename=f'pack_video_{video_id}.zip'
        )
        
    except Video.DoesNotExist:
        return JsonResponse({'error': 'Vidéo non trouvée'}, status=404)


# =============================================
# AUTHENTIFICATION
# =============================================

def register(request):
    """Inscription d'un nouvel utilisateur"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"✅ Bienvenue {user.username} !")
            return redirect('video_list')
        else:
            for error in form.errors.values():
                messages.error(request, f"❌ {error}")
    else:
        form = UserCreationForm()
    
    return render(request, 'videos/register.html', {'form': form})


def user_login(request):
    """Connexion utilisateur"""
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"✅ Connecté en tant que {username}")
                return redirect('video_list')
        else:
            messages.error(request, "❌ Nom d'utilisateur ou mot de passe incorrect")
    else:
        form = AuthenticationForm()
    
    return render(request, 'videos/login.html', {'form': form})


def user_logout(request):
    """Déconnexion"""
    logout(request)
    messages.info(request, "👋 Déconnecté")
    return redirect('login')


# =============================================
# DASHBOARD
# =============================================

@login_required
def dashboard(request):
    """Tableau de bord avec statistiques"""
    user_videos = Video.objects.filter(user=request.user)
    
    # Statistiques générales
    total_videos = user_videos.count()
    total_duration = user_videos.aggregate(Sum('duration'))['duration__sum'] or 0
    total_views = user_videos.aggregate(Sum('views_count'))['views_count__sum'] or 0
    total_exports = user_videos.aggregate(Sum('export_count'))['export_count__sum'] or 0
    
    # Vidéos par statut
    status_stats = user_videos.values('status').annotate(count=Count('id'))
    
    # Vidéos récentes (7 derniers jours)
    last_week = timezone.now() - timedelta(days=7)
    recent_videos = user_videos.filter(created_at__gte=last_week).count()
    
    # Top vidéos
    top_exported = user_videos.order_by('-export_count')[:5]
    top_viewed = user_videos.order_by('-views_count')[:5]
    
    context = {
        'total_videos': total_videos,
        'total_duration': total_duration,
        'total_views': total_views,
        'total_exports': total_exports,
        'status_stats': status_stats,
        'recent_videos': recent_videos,
        'top_exported': top_exported,
        'top_viewed': top_viewed,
    }
    
    return render(request, 'videos/dashboard.html', context)


# =============================================
# PUBLICATION YOUTUBE
# =============================================

@csrf_exempt
@login_required
def publish_to_youtube(request, video_id):
    """Publie une vidéo sur YouTube"""
    try:
        video = Video.objects.get(id=video_id, user=request.user)
        
        if video.status != 'ready':
            return JsonResponse({
                'success': False,
                'error': f'La vidéo n\'est pas prête (statut: {video.status})'
            })
        
        # Exporter la vidéo au format YouTube
        exporter = VideoExporter(video)
        video_path = exporter.export_for_youtube()
        
        if not video_path:
            return JsonResponse({
                'success': False,
                'error': 'Erreur lors de l\'export de la vidéo'
            })
        
        # Préparer les métadonnées
        metadata = {
            'title': video.title or 'Vidéo sans titre',
            'description': video.description or '',
            'hashtags': video.hashtags.split() if video.hashtags else []
        }
        
        # Publier sur YouTube
        publisher = YouTubePublisher(video)
        result = publisher.publish(video_path, metadata)
        
        # Mettre à jour les statistiques
        video.export_count += 1
        video.last_exported = timezone.now() 
        video.save()
        
        return JsonResponse(result)
        
    except Video.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def test_view(request):
    return JsonResponse({'message': 'Test OK'})


# =============================================
# PUBLICATION MULTI-PLATEFORMES
# =============================================


@csrf_exempt
@login_required
def publish_to_tiktok(request, video_id):
    """Publie une vidéo sur TikTok"""
    try:
        video = Video.objects.get(id=video_id, user=request.user)
        
        if video.status != 'ready':
            return JsonResponse({
                'success': False,
                'error': f'La vidéo n\'est pas prête (statut: {video.status})'
            })
        
        # Exporter la vidéo au format TikTok
        exporter = VideoExporter(video)
        video_path = exporter.export_for_tiktok()
        
        if not video_path:
            return JsonResponse({
                'success': False,
                'error': 'Erreur lors de l\'export de la vidéo'
            })
        
        # Préparer les métadonnées
        metadata = {
            'title': video.title or 'Vidéo sans titre',
            'description': video.description or '',
            'hashtags': video.hashtags.split() if video.hashtags else []
        }
        
        # Publier sur TikTok
        publisher = TikTokPublisher(video)
        result = publisher.publish(video_path, metadata)
        
        return JsonResponse(result)
        
    except Video.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
def publish_to_instagram(request, video_id):
    """Publie une vidéo sur Instagram"""
    try:
        video = Video.objects.get(id=video_id, user=request.user)
        
        if video.status != 'ready':
            return JsonResponse({
                'success': False,
                'error': f'La vidéo n\'est pas prête (statut: {video.status})'
            })
        
        exporter = VideoExporter(video)
        video_path = exporter.export_for_instagram()
        
        if not video_path:
            return JsonResponse({
                'success': False,
                'error': 'Erreur lors de l\'export de la vidéo'
            })
        
        metadata = {
            'title': video.title or 'Vidéo sans titre',
            'description': video.description or '',
            'hashtags': video.hashtags.split() if video.hashtags else []
        }
        
        publisher = InstagramPublisher(video)
        result = publisher.publish(video_path, metadata)
        
        return JsonResponse(result)
        
    except Video.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
def publish_to_linkedin(request, video_id):
    """Publie une vidéo sur LinkedIn"""
    try:
        video = Video.objects.get(id=video_id, user=request.user)
        
        if video.status != 'ready':
            return JsonResponse({
                'success': False,
                'error': f'La vidéo n\'est pas prête (statut: {video.status})'
            })
        
        exporter = VideoExporter(video)
        video_path = exporter.export_for_linkedin()
        
        if not video_path:
            return JsonResponse({
                'success': False,
                'error': 'Erreur lors de l\'export de la vidéo'
            })
        
        metadata = {
            'title': video.title or 'Vidéo sans titre',
            'description': video.description or '',
            'hashtags': video.hashtags.split() if video.hashtags else []
        }
        
        publisher = LinkedInPublisher(video)
        result = publisher.publish(video_path, metadata)
        
        return JsonResponse(result)
        
    except Video.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Vidéo non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
