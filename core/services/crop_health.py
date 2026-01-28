import os
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image
import requests
from phi.agent import Agent
from phi.model.google import Gemini
from phi.tools.tavily import TavilyTools
from phi.tools.pubmed import PubmedTools
import json

load_dotenv()

class CropHealthService:
    def __init__(self):
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        self.openweather_key = os.getenv("OPENWEATHER_API_KEY")
        
        if self.google_api_key:
            try:
                genai.configure(api_key=self.google_api_key)
                self.gemini_available = True
            except Exception as e:
                print(f"Gemini configuration failed: {str(e)}")
                self.gemini_available = False
        else:
            self.gemini_available = False
        
        if self.tavily_api_key and self.google_api_key:
            try:
                self.research_model = Gemini(api_key=self.google_api_key, model="gemini-1.5-flash")
                tools = [TavilyTools(api_key=self.tavily_api_key), PubmedTools()]
                self.research_agent = Agent(tools=tools, model=self.research_model)
                self.research_available = True
            except Exception as e:
                print(f"Research agent setup failed: {str(e)}")
                self.research_available = False
        else:
            self.research_available = False
        
        self.weather_available = bool(self.openweather_key)
    
    def get_weather_data(self, location):
        """Get weather data for location"""
        if not self.weather_available:
            return {
                'temperature': 25,
                'humidity': 60,
                'rainfall': 0,
                'weather': 'Partly cloudy',
                'note': 'Sample weather data'
            }
        
        try:
            url = "http://api.openweathermap.org/data/2.5/weather"
            params = {
                'q': location,
                'appid': self.openweather_key,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if response.status_code == 200:
                return {
                    'temperature': data['main']['temp'],
                    'humidity': data['main']['humidity'],
                    'pressure': data['main']['pressure'],
                    'wind_speed': data['wind']['speed'],
                    'weather': data['weather'][0]['description'],
                    'rainfall': data.get('rain', {}).get('1h', 0),
                    'source': 'OpenWeatherMap'
                }
            else:
                return {
                    'error': f"Weather API error: {data.get('message', 'Unknown')}",
                    'temperature': 25,
                    'humidity': 60,
                    'weather': 'Data unavailable'
                }
        except Exception as e:
            return {
                'error': f"Weather request failed: {str(e)}",
                'temperature': 25,
                'humidity': 60,
                'weather': 'Sample data'
            }
    
    def analyze_plant_image(self, image_path):
        """Analyze plant image"""
        if not self.gemini_available:
            return "Image analysis unavailable. Please configure Google API key."
        
        try:
            img = Image.open(image_path)
            
            prompt = """Analyze this crop/plant image and provide health assessment.
            Consider:
            1. Plant health status
            2. Visible issues or diseases
            3. Growth stage
            4. General condition
            
            Provide concise, actionable feedback."""
            
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content([prompt, img])
            
            return response.text
            
        except Exception as e:
            return f"Image analysis failed: {str(e)}"
    
    def generate_health_report(self, location, image_analysis=None, symptoms=None):
        """Generate comprehensive health report"""
        try:
            # Get weather data
            weather_data = self.get_weather_data(location)
            
            # Prepare context
            context = f"""
            Location: {location}
            
            Environmental Conditions:
            - Weather: {weather_data.get('weather', 'N/A')}
            - Temperature: {weather_data.get('temperature', 'N/A')}°C
            - Humidity: {weather_data.get('humidity', 'N/A')}%
            - Rainfall: {weather_data.get('rainfall', 0)} mm
            
            Plant Analysis:
            {image_analysis if image_analysis else 'No image analysis provided'}
            
            Reported Symptoms:
            {symptoms if symptoms else 'No specific symptoms reported'}
            """
            
            if self.research_available:
                prompt = f"""As an expert agronomist, provide comprehensive crop health recommendations:
                
                {context}
                
                Include:
                1. Health assessment
                2. Recommended actions
                3. Preventive measures
                4. Treatment options if needed
                
                Format for easy reading with clear sections."""
                
                response = self.research_agent.run(prompt)
                
                if hasattr(response, 'content'):
                    report = response.content
                else:
                    report = str(response)
            else:
                # Fallback report
                report = f"""
                🌱 CROP HEALTH REPORT FOR: {location}
                
                ⚠️ NOTE: AI analysis is unavailable. This is a sample report.
                
                Based on typical conditions for this location:
                
                1. HEALTH ASSESSMENT:
                - Overall health: Requires monitoring
                - Common issues: Watch for pests and diseases
                
                2. RECOMMENDED ACTIONS:
                - Monitor plants regularly
                - Maintain proper watering schedule
                - Check for pest infestations
                
                3. PREVENTIVE MEASURES:
                - Use organic fertilizers
                - Practice crop rotation
                - Maintain soil health
                
                4. EXPERT ADVICE:
                - Consult local agricultural extension officer
                - Join farmer community groups
                - Attend agricultural workshops
                
                Weather Conditions (Sample):
                - Temperature: {weather_data.get('temperature', 25)}°C
                - Humidity: {weather_data.get('humidity', 60)}%
                - Conditions: {weather_data.get('weather', 'Moderate')}
                
                🔔 IMPORTANT: For accurate analysis, please provide clear images and specific symptoms.
                """
            
            return {
                'success': True,
                'report': report,
                'environmental_data': {
                    'weather': weather_data,
                    'soil': {
                        'soil_moisture': '30-40% (estimated)',
                        'soil_ph': '6.5-7.0 (estimated)',
                        'note': 'Soil data based on regional averages'
                    }
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'report': f"Health report generation failed: {str(e)}",
                'environmental_data': {}
            }