import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
import os
from datetime import datetime
import logging

from .forms import DiseaseDetectionForm, MarketPriceForm, CropHealthForm
from .models import AnalysisHistory, UploadedImage
from .services.disease_detection import DiseaseDetectionService
from .services.market_price import MarketPriceService
from .services.crop_health import CropHealthService

# Setup logger
logger = logging.getLogger(__name__)

def home(request):
    """Home page view"""
    context = {
        'page_title': 'Agri Assistant',
        'page_subtitle': 'AI-powered Agricultural Intelligence Platform',
        'page_icon': 'fas fa-leaf',
        'recent_analyses': AnalysisHistory.objects.all().order_by('-created_at')[:5] if AnalysisHistory.objects.exists() else []
    }
    return render(request, 'home.html', context)

def disease_detection(request):
    """Disease detection view"""
    if request.method == 'POST':
        form = DiseaseDetectionForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                # Save uploaded image
                image = request.FILES['image']
                fs = FileSystemStorage()
                
                # Generate unique filename
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = fs.save(f'disease_{timestamp}_{image.name}', image)
                image_path = fs.path(filename)
                
                # Log the upload
                logger.info(f"Image uploaded: {filename}, size: {image.size} bytes")
                
                # Analyze image
                service = DiseaseDetectionService()
                image_analysis = service.analyze_image(image_path)
                
                if not image_analysis.get('success', False):
                    messages.error(request, f"Image analysis failed: {image_analysis.get('error', 'Unknown error')}")
                    return render(request, 'disease_detection.html', {'form': form})
                
                # Combine with additional symptoms
                additional_symptoms = form.cleaned_data['additional_symptoms']
                symptoms_from_image = image_analysis.get('analysis', {}).get('symptoms', [])
                
                symptoms = list(symptoms_from_image)
                if additional_symptoms:
                    symptoms.append(additional_symptoms)
                
                # Research disease based on symptoms
                symptoms_text = ', '.join(symptoms) if symptoms else 'No specific symptoms identified'
                research_result = service.research_disease(symptoms_text)
                
                if not research_result.get('success', False):
                    messages.warning(request, f"Disease research incomplete: {research_result.get('error', 'Unknown error')}")
                    # Continue with partial results
                
                # Save to history
                try:
                    history = AnalysisHistory.objects.create(
                        analysis_type='disease',
                        input_data=json.dumps({
                            'image': filename,
                            'image_size': image.size,
                            'additional_symptoms': additional_symptoms,
                            'symptoms_count': len(symptoms)
                        }),
                        result={
                            'image_analysis': image_analysis,
                            'research_result': research_result
                        },
                        ip_address=get_client_ip(request)
                    )
                    
                    logger.info(f"Disease analysis created: ID {history.id}")
                    
                    return redirect('disease_result', analysis_id=history.id)
                    
                except Exception as e:
                    logger.error(f"Error saving analysis history: {str(e)}")
                    messages.error(request, "Error saving analysis. Please try again.")
                    return render(request, 'disease_detection.html', {'form': form})
                    
            except Exception as e:
                logger.error(f"Error in disease detection: {str(e)}")
                messages.error(request, f"An error occurred: {str(e)}")
                return render(request, 'disease_detection.html', {'form': form})
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = DiseaseDetectionForm()
    
    context = {
        'form': form,
        'page_title': 'Disease Detection',
        'page_subtitle': 'Upload plant image for AI-powered disease detection',
        'page_icon': 'fas fa-bug'
    }
    return render(request, 'disease_detection.html', context)

def disease_result(request, analysis_id):
    """Disease detection results view"""
    try:
        analysis = get_object_or_404(AnalysisHistory, id=analysis_id)
        
        # Parse input_data if it's a string
        if isinstance(analysis.input_data, str):
            try:
                analysis.input_data = json.loads(analysis.input_data)
            except json.JSONDecodeError:
                analysis.input_data = {}
        
        context = {
            'analysis': analysis,
            'result': analysis.result,
            'page_title': 'Disease Detection Results',
            'page_subtitle': f'Analysis ID: {analysis_id}',
            'page_icon': 'fas fa-bug',
            'breadcrumbs': [
                {'name': 'Home', 'url': '/'},
                {'name': 'Disease Detection', 'url': '/disease-detection/'},
                {'name': 'Results', 'url': '#'}
            ]
        }
        
        return render(request, 'results/disease_result.html', context)
        
    except Exception as e:
        logger.error(f"Error loading disease result {analysis_id}: {str(e)}")
        messages.error(request, f"Error loading results: {str(e)}")
        return redirect('disease_detection')

def market_price(request):
    """Market price analysis view"""
    if request.method == 'POST':
        form = MarketPriceForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                commodity = form.cleaned_data['commodity'].strip()
                quality_image = form.cleaned_data.get('quality_image')
                
                if not commodity:
                    messages.error(request, "Please enter a commodity name.")
                    return render(request, 'market_price.html', {
                        'form': form,
                        'common_commodities': MarketPriceService.COMMON_COMMODITIES
                    })
                
                service = MarketPriceService()
                quality_data = {}
                
                if quality_image:
                    try:
                        # Save image
                        fs = FileSystemStorage()
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        filename = fs.save(f'price_{timestamp}_{quality_image.name}', quality_image)
                        image_path = fs.path(filename)
                        
                        logger.info(f"Quality image uploaded: {filename}, size: {quality_image.size} bytes")
                        
                        # Analyze quality
                        quality_data = service.analyze_commodity_image(image_path)
                        
                        if "error" in quality_data:
                            messages.warning(request, f"Quality analysis warning: {quality_data['error']}")
                            # Continue without quality data
                            quality_data = {}
                            
                    except Exception as e:
                        logger.error(f"Error processing quality image: {str(e)}")
                        messages.warning(request, "Quality image analysis failed. Proceeding without quality data.")
                        quality_data = {}
                
                # Fetch price
                logger.info(f"Fetching price for commodity: {commodity}")
                price_result = service.fetch_price(commodity, quality_data)
                
                # Ensure price_result is a dict
                if isinstance(price_result, str):
                    # If service returns string (error), convert to dict
                    price_result = {
                        'success': False,
                        'error': price_result,
                        'commodity': commodity
                    }
                elif not isinstance(price_result, dict):
                    price_result = {
                        'success': False,
                        'error': 'Invalid response format',
                        'commodity': commodity
                    }
                
                # Save to history
                try:
                    history = AnalysisHistory.objects.create(
                        analysis_type='price',
                        input_data=json.dumps({
                            'commodity': commodity,
                            'has_image': bool(quality_image),
                            'quality_image': filename if quality_image else None
                        }),
                        result={
                            'price_result': price_result,
                            'quality_data': quality_data
                        },
                        ip_address=get_client_ip(request)
                    )
                    
                    logger.info(f"Price analysis created: ID {history.id} for commodity: {commodity}")
                    
                    if not price_result.get('success', False):
                        messages.warning(request, f"Price analysis completed with warnings: {price_result.get('error', 'Unknown error')}")
                    
                    return redirect('price_result', analysis_id=history.id)
                    
                except Exception as e:
                    logger.error(f"Error saving price analysis: {str(e)}")
                    messages.error(request, "Error saving analysis. Please try again.")
                    
            except Exception as e:
                logger.error(f"Error in market price analysis: {str(e)}")
                messages.error(request, f"An error occurred: {str(e)}")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = MarketPriceForm()
    
    context = {
        'form': form,
        'common_commodities': MarketPriceService.COMMON_COMMODITIES,
        'page_title': 'Market Price Analysis',
        'page_subtitle': 'Check agricultural commodity prices with quality assessment',
        'page_icon': 'fas fa-chart-line'
    }
    return render(request, 'market_price.html', context)

def price_result(request, analysis_id):
    """Market price results view"""
    try:
        analysis = get_object_or_404(AnalysisHistory, id=analysis_id)
        
        # Parse input_data if it's a string
        if isinstance(analysis.input_data, str):
            try:
                analysis.input_data = json.loads(analysis.input_data)
            except json.JSONDecodeError:
                analysis.input_data = {}
        
        # Ensure result is properly formatted
        result = analysis.result or {}
        
        # Handle legacy format where price_result might be a string
        if 'price_result' in result and isinstance(result['price_result'], str):
            result['price_result'] = {
                'success': False,
                'error': result['price_result'],
                'commodity': analysis.input_data.get('commodity', 'Unknown')
            }
        
        context = {
            'analysis': analysis,
            'result': result,
            'page_title': 'Market Price Results',
            'page_subtitle': f'Analysis ID: {analysis_id}',
            'page_icon': 'fas fa-chart-line',
            'breadcrumbs': [
                {'name': 'Home', 'url': '/'},
                {'name': 'Market Price', 'url': '/market-price/'},
                {'name': 'Results', 'url': '#'}
            ]
        }
        
        return render(request, 'results/price_result.html', context)
        
    except Exception as e:
        logger.error(f"Error loading price result {analysis_id}: {str(e)}")
        messages.error(request, f"Error loading results: {str(e)}")
        return redirect('market_price')

def crop_health(request):
    """Crop health analysis view"""
    if request.method == 'POST':
        form = CropHealthForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                location = form.cleaned_data['location'].strip()
                plant_image = form.cleaned_data.get('plant_image')
                symptoms = form.cleaned_data.get('symptoms', '').strip()
                
                if not location:
                    messages.error(request, "Please enter a location.")
                    return render(request, 'crop_health.html', {'form': form})
                
                service = CropHealthService()
                image_analysis = None
                
                if plant_image:
                    try:
                        # Save image
                        fs = FileSystemStorage()
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        filename = fs.save(f'health_{timestamp}_{plant_image.name}', plant_image)
                        image_path = fs.path(filename)
                        
                        logger.info(f"Plant health image uploaded: {filename}, size: {plant_image.size} bytes")
                        
                        # Analyze image
                        image_analysis = service.analyze_plant_image(image_path)
                        
                    except Exception as e:
                        logger.error(f"Error processing plant image: {str(e)}")
                        messages.warning(request, "Plant image analysis failed. Proceeding without image analysis.")
                
                # Generate health report
                logger.info(f"Generating health report for location: {location}")
                health_result = service.generate_health_report(
                    location=location,
                    image_analysis=image_analysis,
                    symptoms=symptoms
                )
                
                # Ensure health_result is a dict
                if isinstance(health_result, str):
                    health_result = {
                        'success': False,
                        'error': health_result
                    }
                elif not isinstance(health_result, dict):
                    health_result = {
                        'success': False,
                        'error': 'Invalid response format'
                    }
                
                # Save to history
                try:
                    history = AnalysisHistory.objects.create(
                        analysis_type='health',
                        input_data=json.dumps({
                            'location': location,
                            'has_image': bool(plant_image),
                            'plant_image': filename if plant_image else None,
                            'symptoms': symptoms,
                            'symptoms_length': len(symptoms) if symptoms else 0
                        }),
                        result={
                            'health_result': health_result
                        },
                        ip_address=get_client_ip(request)
                    )
                    
                    logger.info(f"Crop health analysis created: ID {history.id} for location: {location}")
                    
                    if not health_result.get('success', False):
                        messages.warning(request, f"Health analysis completed with warnings: {health_result.get('error', 'Unknown error')}")
                    
                    return redirect('health_result', analysis_id=history.id)
                    
                except Exception as e:
                    logger.error(f"Error saving health analysis: {str(e)}")
                    messages.error(request, "Error saving analysis. Please try again.")
                    
            except Exception as e:
                logger.error(f"Error in crop health analysis: {str(e)}")
                messages.error(request, f"An error occurred: {str(e)}")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = CropHealthForm()
    
    context = {
        'form': form,
        'page_title': 'Crop Health Analysis',
        'page_subtitle': 'Get comprehensive crop health report with environmental data',
        'page_icon': 'fas fa-heartbeat'
    }
    return render(request, 'crop_health.html', context)

def health_result(request, analysis_id):
    """Crop health results view"""
    try:
        analysis = get_object_or_404(AnalysisHistory, id=analysis_id)
        
        # Parse input_data if it's a string
        if isinstance(analysis.input_data, str):
            try:
                analysis.input_data = json.loads(analysis.input_data)
            except json.JSONDecodeError:
                analysis.input_data = {}
        
        context = {
            'analysis': analysis,
            'result': analysis.result,
            'page_title': 'Crop Health Results',
            'page_subtitle': f'Analysis ID: {analysis_id}',
            'page_icon': 'fas fa-heartbeat',
            'breadcrumbs': [
                {'name': 'Home', 'url': '/'},
                {'name': 'Crop Health', 'url': '/crop-health/'},
                {'name': 'Results', 'url': '#'}
            ]
        }
        
        return render(request, 'results/health_result.html', context)
        
    except Exception as e:
        logger.error(f"Error loading health result {analysis_id}: {str(e)}")
        messages.error(request, f"Error loading results: {str(e)}")
        return redirect('crop_health')

def analysis_history(request):
    """View analysis history"""
    try:
        # Get filter parameters
        analysis_type = request.GET.get('type', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        search_query = request.GET.get('q', '')
        
        # Start with all analyses
        analyses = AnalysisHistory.objects.all().order_by('-created_at')
        
        # Apply filters
        if analysis_type:
            analyses = analyses.filter(analysis_type=analysis_type)
        
        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
                analyses = analyses.filter(created_at__date__gte=date_from_obj.date())
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
                analyses = analyses.filter(created_at__date__lte=date_to_obj.date())
            except ValueError:
                pass
        
        if search_query:
            analyses = analyses.filter(
                Q(input_data__icontains=search_query) |
                Q(result__icontains=search_query)
            )
        
        # Paginate results
        paginator = Paginator(analyses, 10)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Get counts for each analysis type
        type_counts = {
            'disease': AnalysisHistory.objects.filter(analysis_type='disease').count(),
            'price': AnalysisHistory.objects.filter(analysis_type='price').count(),
            'health': AnalysisHistory.objects.filter(analysis_type='health').count(),
            'total': AnalysisHistory.objects.count()
        }
        
        context = {
            'page_obj': page_obj,
            'type_counts': type_counts,
            'analysis_type': analysis_type,
            'date_from': date_from,
            'date_to': date_to,
            'search_query': search_query,
            'page_title': 'Analysis History',
            'page_subtitle': 'View your previous analyses',
            'page_icon': 'fas fa-history',
            'breadcrumbs': [
                {'name': 'Home', 'url': '/'},
                {'name': 'History', 'url': '#'}
            ]
        }
        
        return render(request, 'history.html', context)
        
    except Exception as e:
        logger.error(f"Error loading analysis history: {str(e)}")
        messages.error(request, f"Error loading history: {str(e)}")
        return redirect('home')

def delete_analysis(request, analysis_id):
    """Delete an analysis"""
    if request.method == 'POST':
        try:
            analysis = get_object_or_404(AnalysisHistory, id=analysis_id)
            
            # Parse input_data to check for image files
            input_data = {}
            if isinstance(analysis.input_data, str):
                try:
                    input_data = json.loads(analysis.input_data)
                except:
                    pass
            
            # Delete associated image files if they exist
            if 'image' in input_data:
                try:
                    fs = FileSystemStorage()
                    if fs.exists(input_data['image']):
                        fs.delete(input_data['image'])
                except Exception as e:
                    logger.warning(f"Could not delete image file {input_data.get('image')}: {str(e)}")
            
            # Delete the analysis record
            analysis.delete()
            
            messages.success(request, "Analysis deleted successfully.")
            logger.info(f"Analysis {analysis_id} deleted")
            
        except Exception as e:
            logger.error(f"Error deleting analysis {analysis_id}: {str(e)}")
            messages.error(request, f"Error deleting analysis: {str(e)}")
    
    return redirect('analysis_history')

# API Views
@csrf_exempt
@require_POST
def api_detect_disease(request):
    """API endpoint for disease detection"""
    try:
        if not request.FILES.get('image'):
            return JsonResponse({
                'success': False,
                'error': 'No image provided'
            }, status=400)
        
        image = request.FILES['image']
        additional_symptoms = request.POST.get('symptoms', '')
        
        # Save image temporarily
        fs = FileSystemStorage()
        filename = fs.save(f'temp_disease_{datetime.now().timestamp()}.jpg', image)
        image_path = fs.path(filename)
        
        # Analyze image
        service = DiseaseDetectionService()
        image_analysis = service.analyze_image(image_path)
        
        if not image_analysis.get('success', False):
            # Clean up temp file
            try:
                fs.delete(filename)
            except:
                pass
            
            return JsonResponse({
                'success': False,
                'error': image_analysis.get('error', 'Image analysis failed')
            }, status=500)
        
        # Research disease
        symptoms_text = ', '.join(image_analysis.get('analysis', {}).get('symptoms', []))
        if additional_symptoms:
            symptoms_text += f', {additional_symptoms}'
        
        research_result = service.research_disease(symptoms_text)
        
        # Clean up temp file
        try:
            fs.delete(filename)
        except:
            pass
        
        return JsonResponse({
            'success': True,
            'image_analysis': image_analysis,
            'research_result': research_result
        })
        
    except Exception as e:
        logger.error(f"API disease detection error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
@require_POST
def api_get_price(request):
    """API endpoint for price checking"""
    try:
        data = json.loads(request.body)
        commodity = data.get('commodity', '').strip()
        
        if not commodity:
            return JsonResponse({
                'success': False,
                'error': 'Commodity name required'
            }, status=400)
        
        quality_data = data.get('quality_data', {})
        
        service = MarketPriceService()
        price_result = service.fetch_price(commodity, quality_data)
        
        # Ensure consistent response format
        if isinstance(price_result, str):
            price_result = {
                'success': False,
                'error': price_result,
                'commodity': commodity
            }
        
        return JsonResponse({
            'success': True,
            'price_result': price_result
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        logger.error(f"API price check error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
@require_POST
def api_get_health_report(request):
    """API endpoint for health reports"""
    try:
        data = json.loads(request.body)
        location = data.get('location', '').strip()
        
        if not location:
            return JsonResponse({
                'success': False,
                'error': 'Location required'
            }, status=400)
        
        symptoms = data.get('symptoms', '')
        image_data = data.get('image_data', None)  # Base64 encoded image
        
        service = CropHealthService()
        image_analysis = None
        
        # Handle image if provided
        if image_data:
            # In a real implementation, you would decode and save the image
            # For now, we'll skip image analysis in API
            pass
        
        health_result = service.generate_health_report(
            location=location,
            image_analysis=image_analysis,
            symptoms=symptoms
        )
        
        # Ensure consistent response format
        if isinstance(health_result, str):
            health_result = {
                'success': False,
                'error': health_result
            }
        
        return JsonResponse({
            'success': True,
            'health_result': health_result
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        logger.error(f"API health report error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
def api_commodity_suggestions(request):
    """API endpoint for commodity suggestions"""
    try:
        query = request.GET.get('q', '').lower().strip()
        
        if not query:
            return JsonResponse({
                'success': True,
                'suggestions': MarketPriceService.COMMON_COMMODITIES[:10]
            })
        
        suggestions = [
            commodity for commodity in MarketPriceService.COMMON_COMMODITIES
            if query in commodity.lower()
        ][:10]
        
        return JsonResponse({
            'success': True,
            'suggestions': suggestions
        })
        
    except Exception as e:
        logger.error(f"API commodity suggestions error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

def export_analysis(request, analysis_id, format='json'):
    """Export analysis data in different formats"""
    try:
        analysis = get_object_or_404(AnalysisHistory, id=analysis_id)
        
        if format == 'json':
            response_data = {
                'id': analysis.id,
                'analysis_type': analysis.analysis_type,
                'created_at': analysis.created_at.isoformat(),
                'input_data': analysis.input_data,
                'result': analysis.result
            }
            
            response = JsonResponse(response_data, json_dumps_params={'indent': 2})
            response['Content-Disposition'] = f'attachment; filename="analysis_{analysis_id}.json"'
            return response
            
        elif format == 'csv':
            # CSV export logic would go here
            pass
            
        else:
            messages.error(request, f"Unsupported export format: {format}")
            return redirect('analysis_history')
            
    except Exception as e:
        logger.error(f"Error exporting analysis {analysis_id}: {str(e)}")
        messages.error(request, f"Error exporting analysis: {str(e)}")
        return redirect('analysis_history')

# Helper functions
def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def handle_uploaded_file(file):
    """Helper to handle uploaded files"""
    fs = FileSystemStorage()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    filename = fs.save(f'{timestamp}_{file.name}', file)
    return fs.path(filename), filename

def cleanup_temp_files():
    """Clean up temporary files older than 24 hours"""
    try:
        fs = FileSystemStorage()
        temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp')
        
        if os.path.exists(temp_dir):
            for filename in os.listdir(temp_dir):
                filepath = os.path.join(temp_dir, filename)
                file_age = timezone.now() - datetime.fromtimestamp(os.path.getmtime(filepath))
                
                if file_age.days > 0:  # Files older than 1 day
                    os.remove(filepath)
                    logger.info(f"Cleaned up temp file: {filename}")
    except Exception as e:
        logger.error(f"Error cleaning up temp files: {str(e)}")