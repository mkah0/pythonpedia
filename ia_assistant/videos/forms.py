from django import forms
from .models import Video

class VideoUploadForm(forms.ModelForm):
    class Meta:
        model = Video
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'accept': 'video/*',
                'class': 'form-control',
                'id': 'video-upload'
            })
        }
