import os
from typing import Dict, Optional, List
from phi.agent import Agent
from phi.model.google import Gemini
from phi.tools.tavily import TavilyTools
import google.generativeai as genai
from PIL import Image
import requests
from io import BytesIO
import re
import json
from dotenv import load_dotenv

load_dotenv()

class MarketPriceService:
    SYSTEM_PROMPT = """You are a specialized agricultural price analyst for Indian markets.
    Your task is to search for current agricultural commodity prices and provide accurate information.
    
    Follow these guidelines:
    1. Search for current/latest wholesale/mandi prices for the commodity
    2. Look for official sources: eNAM, Agmarknet, APMC data, government reports
    3. If price is in INR per Quintal (100 kg), convert to INR per kg (divide by 100)
    4. If multiple prices are found, provide the average
    5. Always mention the source and date if available
    6. If no current data is found, say "Price information not available"
    
    Return your response in this format:
    Price: [price] INR/kg
    Source: [source_name]
    Date: [date_if_available]
    Note: [any_additional_information]
    """
    
    QUALITY_PROMPT = """Analyze this agricultural commodity image and provide quality assessment.
    Look for:
    1. Grade (A/B/C): Based on uniformity, defects, freshness
    2. Moisture Content: Low/Medium/High
    3. Visible Defects: None/Minor/Significant
    4. Overall Quality: Excellent/Good/Average/Poor
    
    Return your assessment in JSON format:
    {
        "grade": "A/B/C",
        "moisture": "Low/Medium/High",
        "defects": "None/Minor/Significant",
        "overall_quality": "Excellent/Good/Average/Poor"
    }
    """
    
    QUALITY_PRICE_FACTORS = {'A': 1.15, 'B': 1.0, 'C': 0.85}
    
    COMMON_COMMODITIES = [
        "Onion", "Potato", "Tomato", "Wheat", "Paddy (Rice)", "Maize", "Soybean",
        "Cotton", "Sugarcane", "Gram (Chana)", "Turmeric", "Ginger", "Garlic",
        "Coriander", "Mustard", "Apple", "Banana", "Mango", "Grapes", "Orange",
        "Cabbage", "Cauliflower", "Brinjal", "Ladyfinger", "Cucumber", "Carrot",
        "Radish", "Spinach", "Fenugreek", "Mint", "Basmati Rice", "Jowar", "Bajra",
        "Groundnut", "Sunflower", "Castor", "Black Pepper", "Cardamom", "Clove",
        "Cinnamon", "Tea", "Coffee", "Cashew", "Almond", "Walnut"
    ]
    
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
        
        self.tavily_available = bool(self.tavily_api_key)
    
    def analyze_commodity_image(self, image_path: str) -> Dict:
        """Analyze commodity image for quality assessment"""
        if not self.gemini_available:
            return {
                "grade": "B",
                "moisture": "Medium",
                "defects": "None",
                "overall_quality": "Average",
                "note": "Image analysis unavailable"
            }
        
        try:
            img = self._load_image(image_path)
            if isinstance(img, dict) and "error" in img:
                return img
            
            # Use correct model name - gemini-1.5-flash or gemini-1.5-pro
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            response = model.generate_content([
                self.QUALITY_PROMPT,
                img
            ])
            
            # Parse the response
            response_text = response.text.strip()
            
            # Try to extract JSON from response
            try:
                # Look for JSON in the response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start != -1 and json_end != 0:
                    json_str = response_text[json_start:json_end]
                    quality_data = json.loads(json_str)
                else:
                    # Try to parse as plain text
                    quality_data = self._parse_quality_text(response_text)
            except json.JSONDecodeError:
                # Fallback parsing
                quality_data = self._parse_quality_text(response_text)
            
            # Ensure all required fields are present
            required_fields = ['grade', 'moisture', 'defects', 'overall_quality']
            for field in required_fields:
                if field not in quality_data:
                    quality_data[field] = "Unknown"
            
            return quality_data
            
        except Exception as e:
            return {
                "error": f"Image analysis failed: {str(e)}",
                "grade": "B",
                "moisture": "Medium",
                "defects": "Unknown",
                "overall_quality": "Average"
            }
    
    def _load_image(self, image_path):
        """Load image from path or URL"""
        try:
            if image_path.startswith(('http://', 'https://')):
                response = requests.get(image_path, timeout=10)
                response.raise_for_status()
                img = Image.open(BytesIO(response.content))
            else:
                if not os.path.exists(image_path):
                    return {"error": f"Image file not found: {image_path}"}
                img = Image.open(image_path)
            return img.convert("RGB")
        except Exception as e:
            return {"error": f"Image loading failed: {str(e)}"}
    
    def _parse_quality_text(self, text: str) -> Dict:
        """Parse quality assessment from text response"""
        result = {
            "grade": "B",
            "moisture": "Medium",
            "defects": "None",
            "overall_quality": "Average"
        }
        
        text_lower = text.lower()
        
        # Parse grade
        if 'grade a' in text_lower or 'excellent' in text_lower:
            result["grade"] = "A"
        elif 'grade c' in text_lower or 'poor' in text_lower:
            result["grade"] = "C"
        
        # Parse moisture
        if 'low moisture' in text_lower or 'dry' in text_lower:
            result["moisture"] = "Low"
        elif 'high moisture' in text_lower or 'wet' in text_lower:
            result["moisture"] = "High"
        
        # Parse defects
        if 'significant defect' in text_lower or 'major defect' in text_lower:
            result["defects"] = "Significant"
        elif 'minor defect' in text_lower or 'some defect' in text_lower:
            result["defects"] = "Minor"
        
        # Parse overall quality
        if 'excellent' in text_lower:
            result["overall_quality"] = "Excellent"
        elif 'good' in text_lower:
            result["overall_quality"] = "Good"
        elif 'poor' in text_lower or 'bad' in text_lower:
            result["overall_quality"] = "Poor"
        
        return result
    
    def fetch_price(self, commodity_name: str, quality_data: Optional[Dict] = None) -> Dict:
        """Fetch market price for commodity"""
        if not self.tavily_available:
            return {
                'success': False,
                'error': 'Tavily API key not configured',
                'commodity': commodity_name,
                'suggested_action': 'Configure TAVILY_API_KEY in .env file'
            }
        
        try:
            # Create price agent with correct model name
            price_agent = Agent(
                model=Gemini(model="gemini-1.5-flash"),  # Use correct model name
                system_prompt=self.SYSTEM_PROMPT,
                tools=[TavilyTools(api_key=self.tavily_api_key)],
            )
            
            # Build search query
            query = f"Current wholesale price for {commodity_name} in India today"
            if quality_data and quality_data.get('grade'):
                query += f" for {quality_data.get('grade')} quality"
            
            print(f"Searching for: {query}")
            
            # Execute search
            response = price_agent.run(query)
            
            # Extract response text
            if hasattr(response, 'content'):
                response_text = str(response.content)
            else:
                response_text = str(response)
            
            print(f"Raw response: {response_text[:500]}...")
            
            # Parse the response
            price_info = self._parse_price_response(response_text, commodity_name)
            
            # Apply quality adjustment if quality data is available
            if price_info['success'] and quality_data and 'grade' in quality_data:
                adjustment_factor = self.QUALITY_PRICE_FACTORS.get(quality_data['grade'], 1.0)
                if 'average_price' in price_info:
                    price_info['average_price'] = round(price_info['average_price'] * adjustment_factor, 2)
                if 'min_price' in price_info:
                    price_info['min_price'] = round(price_info['min_price'] * adjustment_factor, 2)
                if 'max_price' in price_info:
                    price_info['max_price'] = round(price_info['max_price'] * adjustment_factor, 2)
                price_info['quality_adjusted'] = True
                price_info['quality_grade'] = quality_data.get('grade')
            
            return price_info
            
        except Exception as e:
            error_msg = str(e)
            print(f"Error fetching price: {error_msg}")
            
            # Check if it's a model not found error
            if "not found for API version" in error_msg or "is not supported" in error_msg:
                return {
                    'success': False,
                    'error': 'Model configuration error. Please check model names.',
                    'commodity': commodity_name,
                    'suggested_action': 'Use gemini-1.5-flash or gemini-1.5-pro model names'
                }
            
            return {
                'success': False,
                'error': f'Error fetching price: {error_msg}',
                'commodity': commodity_name
            }
    
    def _parse_price_response(self, response_text: str, commodity_name: str) -> Dict:
        """Parse price information from response text"""
        try:
            # Initialize result
            result = {
                'success': False,
                'commodity': commodity_name,
                'unit': 'INR/kg'
            }
            
            # Check if price information is available
            if 'not available' in response_text.lower() or 'not found' in response_text.lower():
                result['error'] = 'Price information not available for this commodity'
                return result
            
            # Extract price using regex patterns
            price_patterns = [
                r'Price:\s*₹?\s*([\d,.]+)\s*INR/kg',  # Price: ₹50 INR/kg
                r'₹\s*([\d,.]+)\s*per\s*kg',  # ₹50 per kg
                r'([\d,.]+)\s*INR/kg',  # 50 INR/kg
                r'Rs\.?\s*([\d,.]+)\s*per\s*kg',  # Rs.50 per kg
                r'Price:\s*([\d,.]+)\s*',  # Price: 50
                r'₹\s*([\d,.]+)',  # ₹50
                r'Rs\.?\s*([\d,.]+)',  # Rs.50
            ]
            
            prices = []
            for pattern in price_patterns:
                matches = re.findall(pattern, response_text, re.IGNORECASE)
                for match in matches:
                    try:
                        # Clean the price string
                        price_str = match.replace(',', '')
                        price = float(price_str)
                        
                        # Check if this might be a quintal price (usually > 1000)
                        if price > 1000 and price < 100000:  # Likely quintal price
                            price = price / 100  # Convert to per kg
                        
                        prices.append(price)
                    except ValueError:
                        continue
            
            if not prices:
                # Try to extract any number that looks like a price
                all_numbers = re.findall(r'[\d,]+\.?\d*', response_text)
                for num_str in all_numbers:
                    try:
                        price = float(num_str.replace(',', ''))
                        if 1 < price < 1000:  # Reasonable price per kg range
                            prices.append(price)
                    except ValueError:
                        continue
            
            if prices:
                # Calculate statistics
                avg_price = sum(prices) / len(prices)
                min_price = min(prices)
                max_price = max(prices)
                
                result.update({
                    'success': True,
                    'average_price': round(avg_price, 2),
                    'min_price': round(min_price, 2),
                    'max_price': round(max_price, 2),
                    'sources_count': len(prices),
                    'raw_prices': prices[:5]  # Store first 5 prices for reference
                })
                
                # Try to extract source and date
                source_match = re.search(r'Source:\s*(.+)', response_text, re.IGNORECASE)
                date_match = re.search(r'Date:\s*(.+)', response_text, re.IGNORECASE)
                
                if source_match:
                    result['source'] = source_match.group(1).strip()
                if date_match:
                    result['date'] = date_match.group(1).strip()
            else:
                result['error'] = 'Could not extract price information from response'
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error parsing price response: {str(e)}',
                'commodity': commodity_name
            }
    
    def get_sample_prices(self, commodity_name: str) -> Dict:
        """Get sample prices for testing when API fails"""
        # Sample prices for common commodities (for testing/demo)
        sample_prices = {
            "tomato": {"avg": 40, "min": 30, "max": 50},
            "potato": {"avg": 25, "min": 20, "max": 30},
            "onion": {"avg": 35, "min": 25, "max": 45},
            "wheat": {"avg": 22, "min": 20, "max": 24},
            "rice": {"avg": 40, "min": 35, "max": 45},
            "apple": {"avg": 120, "min": 80, "max": 160},
            "banana": {"avg": 30, "min": 20, "max": 40},
            "mango": {"avg": 80, "min": 50, "max": 120},
            "default": {"avg": 50, "min": 40, "max": 60}
        }
        
        commodity_lower = commodity_name.lower()
        for key, price_data in sample_prices.items():
            if key in commodity_lower:
                return {
                    'success': True,
                    'commodity': commodity_name,
                    'average_price': price_data['avg'],
                    'min_price': price_data['min'],
                    'max_price': price_data['max'],
                    'unit': 'INR/kg',
                    'sources_count': 1,
                    'note': 'Sample data for demonstration',
                    'is_sample': True
                }
        
        # Default sample
        return {
            'success': True,
            'commodity': commodity_name,
            'average_price': 50,
            'min_price': 40,
            'max_price': 60,
            'unit': 'INR/kg',
            'sources_count': 1,
            'note': 'Sample data for demonstration',
            'is_sample': True
        }