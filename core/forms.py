from django import forms
from django.core.validators import FileExtensionValidator
from .models import UploadedImage

class DiseaseDetectionForm(forms.Form):
    image = forms.ImageField(
        label='Plant Image',
        help_text='Upload a clear image of the affected plant',
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])]
    )
    additional_symptoms = forms.CharField(
        label='Additional Symptoms (Optional)',
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe any additional symptoms...'}),
        required=False
    )

class MarketPriceForm(forms.Form):
    commodity = forms.CharField(
        label='Commodity Name',
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'e.g., Tomato, Wheat, Onion'})
    )
    quality_image = forms.ImageField(
        label='Quality Assessment Image (Optional)',
        required=False,
        help_text='Upload image for quality analysis'
    )

class CropHealthForm(forms.Form):
    location = forms.CharField(
        label='Location',
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'e.g., Ahmednagar, India'})
    )
    plant_image = forms.ImageField(
        label='Plant Image (Optional)',
        required=False,
        help_text='Upload plant image for analysis'
    )
    symptoms = forms.CharField(
        label='Symptoms Description',
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe plant symptoms...'}),
        required=False
    )