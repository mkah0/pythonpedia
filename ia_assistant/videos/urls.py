from django.urls import path
from . import views

urlpatterns = [
    path('publier/<int:video_id>/', views.publish_to_youtube, name='publier'),
    path('', views.video_list, name='video_list'),
    path('upload/', views.upload_video, name='upload_video'),
    path('video/<int:video_id>/', views.video_detail, name='video_detail'),
    path('search/', views.semantic_search, name='semantic_search'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('api/process/<int:video_id>/', views.process_video_api, name='process_api'),
    path('api/regenerate/<int:video_id>/', views.regenerate_metadata, name='regenerate_metadata'),
    path('api/update-metadata/<int:video_id>/', views.update_metadata, name='update_metadata'),
    path('export/<int:video_id>/<str:platform>/', views.export_platform, name='export_platform'),
    path('export-all/<int:video_id>/', views.export_all, name='export_all'),
    path('publish-now/<int:video_id>/', views.publish_to_youtube, name='publish_now'),

    path('analytics/', views.analytics, name='analytics'),
    path('publish/tiktok/<int:video_id>/', views.publish_to_tiktok, name='publish_tiktok'),
    path('publish/instagram/<int:video_id>/', views.publish_to_instagram, name='publish_instagram'),
    path('publish/linkedin/<int:video_id>/', views.publish_to_linkedin, name='publish_linkedin'),
]
