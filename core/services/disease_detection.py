import os
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image
from phi.agent import Agent
from phi.model.google import Gemini
from phi.tools.tavily import TavilyTools
from phi.tools.pubmed import PubmedTools
import json

load_dotenv()

class DiseaseDetectionService:
    def __init__(self):
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        
        if self.google_api_key:
            try:
                genai.configure(api_key=self.google_api_key)
                self.gemini_available = True
            except Exception as e:
                print(f"Gemini configuration failed: {str(e)}")
                self.gemini_available = False
        else:
            self.gemini_available = False
        
        if self.tavily_api_key:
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
    
    def analyze_image(self, image_path):
        """Analyze plant image and extract symptoms"""
        if not self.gemini_available:
            return {
                'success': False,
                'error': 'Google API key not configured',
                'analysis': {
                    'plant_name': 'Unknown',
                    'symptoms': ['Image analysis unavailable'],
                    'possible_causes': ['API configuration required']
                }
            }
        
        try:
            img = Image.open(image_path)
            
            prompt = """Analyze this plant image for disease symptoms.
            Provide information in this JSON format:
            {
                "plant_name": "Name of plant if identifiable",
                "symptoms": ["symptom1", "symptom2", ...],
                "possible_causes": ["cause1", "cause2", ...],
                "confidence": "High/Medium/Low"
            }
            
            If you cannot identify the plant, use "Unknown plant".
            List specific symptoms like yellowing, spots, curling, etc.
            Suggest possible causes like fungal, bacterial, nutrient deficiency, etc."""
            
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content([prompt, img])
            
            # Parse response
            response_text = response.text.strip()
            
            try:
                # Extract JSON from response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start != -1 and json_end != 0:
                    json_str = response_text[json_start:json_end]
                    analysis = json.loads(json_str)
                else:
                    analysis = self._parse_image_text(response_text)
            except json.JSONDecodeError:
                analysis = self._parse_image_text(response_text)
            
            return {
                'success': True,
                'analysis': analysis,
                'raw_response': response_text[:500]  # Store first 500 chars
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'analysis': {
                    'plant_name': 'Unknown',
                    'symptoms': ['Analysis failed'],
                    'possible_causes': ['Technical error']
                }
            }
    
    def _parse_image_text(self, text: str):
        """Parse analysis from text response"""
        analysis = {
            'plant_name': 'Unknown',
            'symptoms': [],
            'possible_causes': [],
            'confidence': 'Medium'
        }
        
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            if 'plant' in line_lower and 'name' in line_lower:
                parts = line.split(':')
                if len(parts) > 1:
                    analysis['plant_name'] = parts[1].strip()
            elif 'symptom' in line_lower:
                analysis['symptoms'].append(line.strip())
            elif 'cause' in line_lower or 'possible' in line_lower:
                analysis['possible_causes'].append(line.strip())
        
        # If no symptoms found, add generic ones
        if not analysis['symptoms']:
            analysis['symptoms'] = ['Requires expert examination']
        
        return analysis
    
    def research_disease(self, symptoms):
        """Get disease information based on symptoms"""
        if not self.research_available:
            return {
                'success': False,
                'error': 'Research tools not available',
                'result': {
                    'likely_diseases': ['Research unavailable'],
                    'preventive_measures': ['Configure API keys'],
                    'treatments': ['Contact agricultural expert']
                }
            }
        
        try:
            prompt = f"""As a plant disease expert, analyze these symptoms: "{symptoms}"
            
            Provide information in this JSON format:
            {{
                "likely_diseases": [
                    {{"name": "Disease1", "probability": "High/Medium/Low", "description": "Brief description"}},
                    {{"name": "Disease2", "probability": "High/Medium/Low", "description": "Brief description"}}
                ],
                "preventive_measures": ["measure1", "measure2", ...],
                "treatments": [
                    {{"type": "Organic", "name": "Treatment1", "application": "How to apply"}},
                    {{"type": "Chemical", "name": "Treatment2", "application": "How to apply"}}
                ]
            }}
            
            Be practical and provide actionable advice."""
            
            response = self.research_agent.run(prompt)
            
            if hasattr(response, 'content'):
                response_text = response.content
            else:
                response_text = str(response)
            
            # Parse response
            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start != -1 and json_end != 0:
                    json_str = response_text[json_start:json_end]
                    result = json.loads(json_str)
                else:
                    result = self._parse_research_text(response_text)
            except json.JSONDecodeError:
                result = self._parse_research_text(response_text)
            
            return {
                'success': True,
                'result': result,
                'raw_response': response_text[:500]
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'result': {
                    'likely_diseases': [{'name': 'Analysis failed', 'probability': 'Unknown', 'description': 'Technical error'}],
                    'preventive_measures': ['Consult with expert'],
                    'treatments': [{'type': 'General', 'name': 'Expert consultation', 'application': 'Contact agricultural department'}]
                }
            }
    
    def _parse_research_text(self, text: str):
        """Parse research response from text"""
        result = {
            'likely_diseases': [],
            'preventive_measures': [],
            'treatments': []
        }
        
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            line_lower = line.lower().strip()
            if 'disease' in line_lower:
                current_section = 'diseases'
            elif 'prevent' in line_lower:
                current_section = 'prevention'
            elif 'treat' in line_lower:
                current_section = 'treatment'
            elif line.strip() and current_section:
                if current_section == 'diseases' and line.strip():
                    result['likely_diseases'].append({
                        'name': line.strip(),
                        'probability': 'Medium',
                        'description': 'Requires expert confirmation'
                    })
                elif current_section == 'prevention' and line.strip():
                    result['preventive_measures'].append(line.strip())
                elif current_section == 'treatment' and line.strip():
                    result['treatments'].append({
                        'type': 'General',
                        'name': line.strip(),
                        'application': 'Follow recommended guidelines'
                    })
        
        # Add defaults if empty
        if not result['likely_diseases']:
            result['likely_diseases'] = [{'name': 'Unknown disease', 'probability': 'Unknown', 'description': 'Consult expert'}]
        
        if not result['preventive_measures']:
            result['preventive_measures'] = ['Maintain proper plant hygiene', 'Monitor regularly']
        
        if not result['treatments']:
            result['treatments'] = [{'type': 'General', 'name': 'Expert consultation', 'application': 'Contact agricultural extension office'}]
        
        return result