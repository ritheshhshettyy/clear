from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import aiohttp
import random
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class SkinPrediction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    condition: str
    confidence: float
    image_data: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PreventionTip(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    condition: str
    tip: str
    source: str = "Medical Database"

class Medicine(BaseModel):
    name: str
    description: str
    usage: str
    
class SkincareProduct(BaseModel):
    name: str
    brand: str
    product_type: str
    description: str
    price_range: Optional[str] = None

class Recommendations(BaseModel):
    condition: str
    prevention_tips: List[PreventionTip]
    medicines: List[Medicine]
    skincare_products: List[SkincareProduct]

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    message: str
    response: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

# Mock CNN Prediction System
async def predict_skin_condition(image_data: bytes) -> SkinPrediction:
    """Mock CNN prediction - replace with actual trained model"""
    conditions = ["Acne", "Eczema", "Psoriasis", "Rosacea"]
    confidence_scores = [0.85, 0.78, 0.92, 0.74]
    
    # Simulate model prediction
    predicted_condition = random.choice(conditions)
    confidence = random.uniform(0.7, 0.95)
    
    return SkinPrediction(
        condition=predicted_condition,
        confidence=round(confidence, 2),
        image_data=base64.b64encode(image_data).decode()
    )

# Prevention Tips Database
PREVENTION_TIPS = {
    "Acne": [
        PreventionTip(condition="Acne", tip="Cleanse your face twice daily with a gentle, non-comedogenic cleanser", source="American Academy of Dermatology"),
        PreventionTip(condition="Acne", tip="Avoid touching or picking at your face throughout the day", source="AAD"),
        PreventionTip(condition="Acne", tip="Use oil-free, non-comedogenic moisturizers and makeup", source="AAD"),
        PreventionTip(condition="Acne", tip="Change pillowcases regularly and avoid over-washing", source="Medical Guidelines")
    ],
    "Eczema": [
        PreventionTip(condition="Eczema", tip="Moisturize daily with fragrance-free, hypoallergenic lotions", source="National Eczema Association"),
        PreventionTip(condition="Eczema", tip="Take short, lukewarm baths and avoid hot water", source="AAD"),
        PreventionTip(condition="Eczema", tip="Identify and avoid personal triggers like stress, allergens, and harsh fabrics", source="Medical Guidelines"),
        PreventionTip(condition="Eczema", tip="Use gentle, fragrance-free soaps and detergents", source="NEA")
    ],
    "Psoriasis": [
        PreventionTip(condition="Psoriasis", tip="Keep skin moisturized with thick creams or ointments", source="National Psoriasis Foundation"),
        PreventionTip(condition="Psoriasis", tip="Avoid skin injuries, cuts, and scrapes that can trigger flares", source="NPF"),
        PreventionTip(condition="Psoriasis", tip="Manage stress through relaxation techniques and regular exercise", source="Medical Research"),
        PreventionTip(condition="Psoriasis", tip="Limit alcohol consumption and avoid smoking", source="NPF")
    ],
    "Rosacea": [
        PreventionTip(condition="Rosacea", tip="Use broad-spectrum sunscreen daily with SPF 30 or higher", source="National Rosacea Society"),
        PreventionTip(condition="Rosacea", tip="Identify and avoid personal triggers like spicy foods, hot beverages, and stress", source="NRS"),
        PreventionTip(condition="Rosacea", tip="Use gentle skincare products and avoid harsh scrubbing", source="AAD"),
        PreventionTip(condition="Rosacea", tip="Protect your face from wind and extreme temperatures", source="Medical Guidelines")
    ]
}

# Medicines Database
MEDICINES = {
    "Acne": [
        Medicine(name="Benzoyl Peroxide", description="Topical treatment that kills acne bacteria", usage="Apply thin layer to affected areas once daily"),
        Medicine(name="Salicylic Acid", description="Helps unclog pores and reduce inflammation", usage="Use 2% concentration cleanser or spot treatment"),
        Medicine(name="Retinoids", description="Prescription treatment for moderate to severe acne", usage="Apply as directed by dermatologist"),
        Medicine(name="Antibiotics", description="For inflammatory acne when prescribed", usage="Take as prescribed by healthcare provider")
    ],
    "Eczema": [
        Medicine(name="Topical Corticosteroids", description="Reduce inflammation and itching", usage="Apply thin layer to affected areas as prescribed"),
        Medicine(name="Moisturizing Creams", description="Maintain skin barrier function", usage="Apply liberally multiple times daily"),
        Medicine(name="Antihistamines", description="Reduce itching and improve sleep", usage="Take as directed for symptom relief"),
        Medicine(name="Calcineurin Inhibitors", description="Non-steroid anti-inflammatory option", usage="Use as prescribed by dermatologist")
    ],
    "Psoriasis": [
        Medicine(name="Topical Corticosteroids", description="First-line treatment for psoriasis plaques", usage="Apply to affected areas as prescribed"),
        Medicine(name="Vitamin D Analogues", description="Slow down skin cell growth", usage="Apply as directed, often combined with steroids"),
        Medicine(name="Coal Tar", description="Reduces scaling and inflammation", usage="Use shampoos or creams with 0.5-5% concentration"),
        Medicine(name="Methotrexate", description="Systemic treatment for severe cases", usage="Prescription only - follow doctor's instructions")
    ],
    "Rosacea": [
        Medicine(name="Metronidazole Gel", description="Topical antibiotic for inflammatory rosacea", usage="Apply thin layer twice daily as prescribed"),
        Medicine(name="Azelaic Acid", description="Reduces inflammation and redness", usage="Apply to affected areas as directed"),
        Medicine(name="Oral Antibiotics", description="For moderate to severe inflammatory rosacea", usage="Take as prescribed by healthcare provider"),
        Medicine(name="Brimonidine Gel", description="Reduces persistent facial redness", usage="Apply once daily as prescribed")
    ]
}

# Skincare Products Database
SKINCARE_PRODUCTS = {
    "Acne": [
        SkincareProduct(name="CeraVe Foaming Facial Cleanser", brand="CeraVe", product_type="Cleanser", description="Gentle foaming cleanser with ceramides for acne-prone skin", price_range="$10-15"),
        SkincareProduct(name="The Ordinary Niacinamide", brand="The Ordinary", product_type="Serum", description="10% Niacinamide + 1% Zinc serum for blemish-prone skin", price_range="$5-8"),
        SkincareProduct(name="Paula's Choice BHA", brand="Paula's Choice", product_type="Exfoliant", description="2% Salicylic Acid liquid exfoliant", price_range="$30-35"),
        SkincareProduct(name="Neutrogena Oil-Free Moisturizer", brand="Neutrogena", product_type="Moisturizer", description="Lightweight, non-comedogenic daily moisturizer", price_range="$8-12")
    ],
    "Eczema": [
        SkincareProduct(name="Cetaphil Daily Facial Cleanser", brand="Cetaphil", product_type="Cleanser", description="Gentle, fragrance-free cleanser for sensitive skin", price_range="$8-12"),
        SkincareProduct(name="Aveeno Eczema Therapy Moisturizing Cream", brand="Aveeno", product_type="Moisturizer", description="Colloidal oatmeal cream for eczema-prone skin", price_range="$12-18"),
        SkincareProduct(name="Eucerin Advanced Repair Cream", brand="Eucerin", product_type="Moisturizer", description="Rich cream for very dry, compromised skin", price_range="$15-20"),
        SkincareProduct(name="Vanicream Gentle Facial Cleanser", brand="Vanicream", product_type="Cleanser", description="Free of dyes, fragrance, and harsh preservatives", price_range="$10-15")
    ],
    "Psoriasis": [
        SkincareProduct(name="CeraVe Psoriasis Moisturizing Cream", brand="CeraVe", product_type="Moisturizer", description="With salicylic acid and ceramides for psoriasis relief", price_range="$15-20"),
        SkincareProduct(name="Neutrogena T/Gel Shampoo", brand="Neutrogena", product_type="Shampoo", description="Coal tar shampoo for scalp psoriasis", price_range="$8-12"),
        SkincareProduct(name="Gold Bond Psoriasis Relief Cream", brand="Gold Bond", product_type="Treatment", description="2% salicylic acid cream for thick, scaly skin", price_range="$10-15"),
        SkincareProduct(name="Eucerin Roughness Relief Cream", brand="Eucerin", product_type="Moisturizer", description="Urea-enriched cream for rough, scaly patches", price_range="$12-18")
    ],
    "Rosacea": [
        SkincareProduct(name="Cetaphil Redness Relieving Cleanser", brand="Cetaphil", product_type="Cleanser", description="Gentle cleanser specifically for rosacea-prone skin", price_range="$10-15"),
        SkincareProduct(name="La Roche-Posay Rosaliac AR", brand="La Roche-Posay", product_type="Moisturizer", description="Anti-redness moisturizer with thermal spring water", price_range="$25-30"),
        SkincareProduct(name="Aveeno Ultra-Calming Moisturizer", brand="Aveeno", product_type="Moisturizer", description="With feverfew extract to calm sensitive skin", price_range="$12-18"),
        SkincareProduct(name="EltaMD UV Clear Sunscreen", brand="EltaMD", product_type="Sunscreen", description="Zinc oxide sunscreen safe for rosacea-prone skin", price_range="$35-40")
    ]
}

# API Routes
@api_router.get("/")
async def root():
    return {"message": "ClearSkin Compass API - Your AI Skin Health Companion"}

@api_router.post("/predict", response_model=SkinPrediction)
async def predict_condition(file: UploadFile = File(...)):
    """Upload image and predict skin condition"""
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Read image data
        image_data = await file.read()
        
        # Get prediction from mock CNN
        prediction = await predict_skin_condition(image_data)
        
        # Store prediction in database
        prediction_dict = prediction.dict()
        await db.predictions.insert_one(prediction_dict)
        
        return prediction
        
    except Exception as e:
        logging.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process image")

@api_router.get("/recommendations/{condition}", response_model=Recommendations)
async def get_recommendations(condition: str):
    """Get prevention tips, medicines, and skincare products for a condition"""
    try:
        condition = condition.title()
        
        if condition not in PREVENTION_TIPS:
            raise HTTPException(status_code=404, detail="Condition not found")
        
        recommendations = Recommendations(
            condition=condition,
            prevention_tips=PREVENTION_TIPS[condition],
            medicines=MEDICINES[condition],
            skincare_products=SKINCARE_PRODUCTS[condition]
        )
        
        return recommendations
        
    except Exception as e:
        logging.error(f"Recommendations error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get recommendations")

@api_router.post("/chat", response_model=Dict[str, Any])
async def chat_with_bot(chat_request: ChatRequest):
    """Chat with AI dermatology assistant"""
    try:
        # Generate session ID if not provided
        session_id = chat_request.session_id or str(uuid.uuid4())
        
        # Initialize LLM Chat with Emergent key
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            raise HTTPException(status_code=500, detail="LLM service not configured")
        
        # Create chat instance with dermatology-focused system message
        chat = LlmChat(
            api_key=emergent_key,
            session_id=session_id,
            system_message="""You are Dr. SkinBot, a knowledgeable AI dermatology assistant for ClearSkin Compass. 
            You specialize in providing helpful information about common skin conditions like Acne, Eczema, Psoriasis, and Rosacea.
            
            Guidelines:
            - Provide helpful, accurate information about skin health
            - Always recommend consulting a dermatologist for serious concerns
            - Be empathetic and supportive
            - Focus on general skincare advice and education
            - Never provide specific medical diagnoses or prescriptions
            - Keep responses concise but informative"""
        ).with_model("openai", "gpt-4o-mini")
        
        # Create user message
        user_message = UserMessage(text=chat_request.message)
        
        # Get AI response
        response = await chat.send_message(user_message)
        
        # Store chat message in database
        chat_message = ChatMessage(
            session_id=session_id,
            message=chat_request.message,
            response=response
        )
        
        chat_dict = chat_message.dict()
        await db.chat_messages.insert_one(chat_dict)
        
        return {
            "response": response,
            "session_id": session_id,
            "timestamp": chat_message.timestamp.isoformat()
        }
        
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process chat message")

@api_router.get("/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session"""
    try:
        messages = await db.chat_messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).to_list(100)
        
        return {"messages": messages}
        
    except Exception as e:
        logging.error(f"Chat history error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get chat history")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()