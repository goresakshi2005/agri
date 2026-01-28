from django.db import models
from django.core.validators import FileExtensionValidator

class AnalysisHistory(models.Model):
    ANALYSIS_TYPES = [
        ('disease', 'Disease Detection'),
        ('price', 'Market Price'),
        ('health', 'Crop Health'),
    ]
    
    analysis_type = models.CharField(max_length=20, choices=ANALYSIS_TYPES)
    input_data = models.TextField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.analysis_type} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

class UploadedImage(models.Model):
    image = models.ImageField(upload_to='uploads/images/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Image {self.id}"