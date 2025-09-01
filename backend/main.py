from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import os
import json
import random
import sqlite3
import google.generativeai as genai
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# Pydantic models
class MessageRequest(BaseModel):
    message: str
    user_id: Optional[str] = None

class MessageResponse(BaseModel):
    response: str

class UserProfileCreate(BaseModel):
    user_id: str
    name: str
    age: int
    gender: str
    medical_history: Optional[str] = None

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    medical_history: Optional[str] = None

class UserProfileResponse(BaseModel):
    id: int
    user_id: str
    name: str
    age: int
    gender: str
    medical_history: Optional[str] = None
    created_at: datetime

class ChatHistoryResponse(BaseModel):
    id: int
    user_id: str
    message: str
    response: str
    timestamp: datetime

# Initialize FastAPI app
app = FastAPI(title="Healthcare Chatbot API", version="1.0.0")

# AI client will be initialized in the HealthcareChatbot class

# Define allowed origins for CORS
# This is important for allowing the frontend to communicate with the backend,
# especially since the frontend sends credentials.
allowed_origins = [
    "http://localhost",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:8081",
    "http://127.0.0.1:8081",
    "http://localhost:8082",
    "http://127.0.0.1:8082",
    "http://localhost:8083",
    "http://127.0.0.1:8083",
    "http://localhost:8084",
    "http://127.0.0.1:8084",
]

# Configure CORS to allow all origins with more permissive settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=600,
)

# API Key configuration
API_KEY = os.environ.get("API_KEY", "default_api_key")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def verify_api_key(api_key: str = Depends(api_key_header)):
    if not api_key or api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API Key",
            headers={"WWW-Authenticate": "API Key"},
        )
    return api_key

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./healthcare_chatbot.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), unique=True, index=True)
    name = Column(String(100))
    age = Column(Integer)
    gender = Column(String(20))
    medical_history = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), index=True)
    message = Column(Text)
    response = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_context(user_id: str, db: Session):
    user = db.query(User).filter(User.user_id == user_id).first()
    if user:
        return f"Patient Context: Age: {user.age}, Gender: {user.gender}, Medical History: {user.medical_history}"
    return ""

# Healthcare chatbot logic
class HealthcareChatbot:
    def __init__(self):
        # Initialize Google Generative AI
        google_api_key = os.getenv("GOOGLE_API_KEY")
        self.use_ai = bool(google_api_key)
        
        if self.use_ai:
            try:
                genai.configure(api_key=google_api_key)
                self.model = genai.GenerativeModel('gemini-pro')
                # Test the connection
                self.model.generate_content("Test connection")
                print("Successfully connected to Google Generative AI")
            except Exception as e:
                print(f"Error initializing Google Generative AI: {str(e)}")
                self.use_ai = False
                self.model = None
        else:
            print("Warning: GOOGLE_API_KEY not set. AI features will be disabled.")
            self.model = None
            
        # Common health topics and responses
        self.health_data = {
            "headache": [
                "Headaches can have various causes including stress, dehydration, or eye strain.",
                "For tension headaches, try relaxation techniques, stay hydrated, and ensure adequate sleep.",
                "If you experience severe or persistent headaches, consult with a healthcare professional.",
                "Consider keeping a headache diary to identify potential triggers."
            ],
            "fever": [
                "A fever is usually a sign that your body is fighting an infection.",
                "Rest, stay hydrated, and monitor your temperature. Over-the-counter medications may help.",
                "Contact a doctor if your fever is above 103°F (39.4°C) or lasts more than 3 days.",
                "A low-grade fever (100.4°F-102.2°F) is generally not dangerous but should still be monitored."
            ],
            "cough": [
                "Coughs can be caused by感冒, allergies, or irritants in the air.",
                "Stay hydrated, use a humidifier, and consider honey for soothing throat irritation.",
                "See a doctor if your cough persists for more than 2-3 weeks or is accompanied by other symptoms.",
                "A dry cough may be due to allergies, while a wet cough may indicate an infection."
            ],
            "cold": [
                "Common cold symptoms include runny nose, sore throat, and sneezing.",
                "Rest, drink plenty of fluids, and use over-the-counter medications to manage symptoms.",
                "Most colds resolve within 7-10 days. See a doctor if symptoms worsen.",
                "Prevent colds by washing hands frequently and avoiding touching your face."
            ],
            "flu": [
                "Flu symptoms are typically more severe than cold symptoms and may include fever, body aches, and fatigue.",
                "Rest, stay hydrated, and consider antiviral medications if prescribed by a doctor.",
                "Get an annual flu vaccine to help prevent infection.",
                "Flu symptoms usually come on suddenly, while cold symptoms develop gradually."
            ],
            "allergy": [
                "Allergy symptoms include sneezing, itchy eyes, and runny nose.",
                "Identify and avoid triggers when possible. Antihistamines may provide relief.",
                "Consider seeing an allergist for testing and treatment options.",
                "Seasonal allergies are often triggered by pollen, mold, or grass."
            ],
            "sleep": [
                "Adults need 7-9 hours of sleep per night for optimal health.",
                "Maintain a consistent sleep schedule and create a relaxing bedtime routine.",
                "Avoid screens and caffeine before bedtime.",
                "Create a cool, dark, and quiet sleep environment for better rest."
            ],
            "diet": [
                "A balanced diet includes fruits, vegetables, whole grains, lean proteins, and healthy fats.",
                "Stay hydrated and limit processed foods, added sugars, and excessive sodium.",
                "Consider consulting a nutritionist for personalized dietary advice.",
                "Eating a variety of colorful fruits and vegetables ensures a range of nutrients."
            ],
            "exercise": [
                "Adults should aim for at least 150 minutes of moderate aerobic activity per week.",
                "Include strength training exercises at least twice per week.",
                "Start slowly and gradually increase intensity to avoid injury.",
                "Find activities you enjoy to maintain long-term exercise habits."
            ],
            "stress": [
                "Chronic stress can impact both physical and mental health.",
                "Practice relaxation techniques such as deep breathing, meditation, or yoga.",
                "Consider talking to a counselor or therapist if stress becomes overwhelming.",
                "Regular exercise and adequate sleep can help manage stress levels."
            ],
            "diabetes": [
                "Diabetes is a condition where blood sugar levels are too high.",
                "Type 1 diabetes requires insulin treatment, while Type 2 can often be managed with diet and medication.",
                "Monitor blood sugar levels regularly if you have diabetes.",
                "Maintain a healthy weight and exercise regularly to help prevent Type 2 diabetes."
            ],
            "hypertension": [
                "High blood pressure (hypertension) often has no symptoms but can lead to serious health problems.",
                "Reduce sodium intake, exercise regularly, and maintain a healthy weight to manage blood pressure.",
                "Regular monitoring of blood pressure is important for early detection.",
                "Limit alcohol consumption and avoid smoking to protect your heart health."
            ],
            "heart": [
                "Heart disease is the leading cause of death globally.",
                "Eat a heart-healthy diet rich in fruits, vegetables, and whole grains.",
                "Regular exercise and avoiding tobacco are key to heart health.",
                "Know the warning signs of a heart attack: chest pain, shortness of breath, and discomfort in arms or jaw."
            ],
            "mental": [
                "Mental health is just as important as physical health.",
                "If you're feeling overwhelmed, anxious, or depressed, reach out to a mental health professional.",
                "Regular exercise, adequate sleep, and social connections support mental wellbeing.",
                "Mindfulness and meditation can help manage stress and improve mental health."
            ],
            "vaccination": [
                "Vaccines help protect against serious diseases by building immunity.",
                "Follow the recommended vaccination schedule for children and adults.",
                "Stay up to date with flu shots and other recommended vaccines.",
                "Vaccines undergo rigorous testing to ensure safety and effectiveness."
            ],
            "hydration": [
                "Proper hydration is essential for maintaining bodily functions.",
                "Most adults need about 8 glasses (64 ounces) of water per day.",
                "Water needs may increase with exercise, hot weather, or illness.",
                "Thirst is not always a reliable indicator of hydration needs."
            ],
            "weight": [
                "Maintaining a healthy weight reduces the risk of chronic diseases.",
                "Focus on gradual, sustainable changes rather than quick fixes.",
                "Combine healthy eating with regular physical activity for weight management.",
                "Body mass index (BMI) can be a general indicator of healthy weight ranges."
            ],
            "smoking": [
                "Smoking is the leading cause of preventable disease and death.",
                "Quitting smoking has immediate and long-term health benefits.",
                "Nicotine replacement therapy and counseling can help with quitting.",
                "Within 20 minutes of quitting, heart rate and blood pressure begin to normalize."
            ],
            "sun": [
                "Protect your skin from UV rays to prevent skin cancer and premature aging.",
                "Use broad-spectrum sunscreen with at least SPF 30 when outdoors.",
                "Avoid direct sun exposure during peak hours (10 a.m. to 4 p.m.).",
                "Regular skin checks can help detect skin cancer early."
            ]
        }
        
        # Keywords for topic identification
        self.keywords = {
            "headache": ["headache", "head pain", "migraine", "head ache", "head ache"],
            "fever": ["fever", "temperature", "hot", "chills", "febrile"],
            "cough": ["cough", "coughing", "hack", "wheeze", "bronchitis"],
            "cold": ["cold", "感冒", "runny nose", "stuffy", "congestion"],
            "flu": ["flu", "influenza", "fever", "body ache", "influenza"],
            "allergy": ["allergy", "allergic", "sneeze", "itchy", "wheeze", "hay fever"],
            "sleep": ["sleep", "tired", "fatigue", "rest", "insomnia", "sleepy"],
            "diet": ["diet", "food", "eat", "nutrition", "hungry", "calories", "nutrients"],
            "exercise": ["exercise", "workout", "fitness", "gym", "physical activity", "work out"],
            "stress": ["stress", "anxiety", "worried", "tense", "overwhelm", "anxious"],
            "diabetes": ["diabetes", "blood sugar", "insulin", "glucose", "sugar"],
            "hypertension": ["hypertension", "blood pressure", "high blood pressure", "bp"],
            "heart": ["heart", "cardiac", "chest pain", "heart attack", "cardiovascular"],
            "mental": ["mental", "depression", "anxiety", "psychological", "emotional"],
            "vaccination": ["vaccination", "vaccine", "immunization", "shot", "inoculation"],
            "hydration": ["hydration", "water", "dehydrated", "thirst", "fluids"],
            "weight": ["weight", "obesity", "overweight", "underweight", "bmi", "body mass"],
            "smoking": ["smoking", "smoke", "cigarette", "tobacco", "quit smoking"],
            "sun": ["sun", "sunscreen", "uv", "skin cancer", "sunburn", " SPF"]
        }
        
    def process_query(self, query, user_context=""):
        """Process user query and return relevant health information"""
        query = query.lower()
        
        # Try to use Google's AI if available
        if self.use_ai and self.model:
            try:
                # Prepare the system prompt with user context if available
                system_prompt = """You are a helpful and compassionate healthcare assistant. 
                Provide accurate, helpful health information and advice.
                Always remind users that your advice is for informational purposes only and 
                they should consult with healthcare professionals for personalized medical advice.
                Do not diagnose conditions or prescribe treatments. Keep responses concise and clear."""
                
                # Create a prompt with context
                prompt = f"""{system_prompt}
                
                User Context:
                {user_context}
                
                Question: {query}
                
                Response:"""
                
                # Generate response using Google's AI
                response = self.model.generate_content(prompt)
                return response.text
                
            except Exception as e:
                print(f"Error generating AI response: {str(e)}")
                # Fall back to keyword matching if AI fails
                return self._get_keyword_response(query)
        else:
            # Use keyword matching if AI is not available
            return self._get_keyword_response(query)
    
    def _get_keyword_response(self, query):
        """Fallback method using keyword matching when AI is not available."""
        # Check for specific health topics
        for topic, keywords in self.keywords.items():
            if any(keyword in query for keyword in keywords):
                return random.choice(self.health_data[topic])
        
        # If no specific topic matched, provide a general response
        return "I'm here to help with health-related questions. Could you provide more details about your concern? Your health is important. For specific concerns, it's best to speak with a medical professional."

# Initialize chatbot
chatbot = HealthcareChatbot()

# API endpoints

@app.post("/chat", response_model=MessageResponse)
async def chat_endpoint(message_request: MessageRequest, request: Request, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    print(f"\n=== New Chat Request ===")
    print(f"Headers: {dict(request.headers)}")
    print(f"Request body: {message_request.dict()}")
    
    try:
        # Get user context if user_id is provided
        user_context = ""
        if message_request.user_id:
            print(f"Getting context for user: {message_request.user_id}")
            user_context = get_user_context(message_request.user_id, db)
        
        print(f"Processing query: {message_request.message}")
        response = chatbot.process_query(message_request.message, user_context)
        print(f"Generated response: {response[:100]}..." if len(response) > 100 else f"Generated response: {response}")
        
        # Save chat history if user_id is provided
        if message_request.user_id:
            print(f"Saving chat history for user: {message_request.user_id}")
            user = db.query(User).filter(User.user_id == message_request.user_id).first()
            if user:
                chat_history = ChatHistory(
                    user_id=message_request.user_id,
                    message=message_request.message,
                    response=response
                )
                db.add(chat_history)
                db.commit()
                print("Chat history saved successfully")
        
        # Save response to JSON file
        with open("response.json", "w") as f:
            json.dump({"response": response}, f)

        print("Response saved to response.json")


        return MessageResponse(response=response)
    
    except Exception as e:
        import traceback
        error_details = f"Error: {str(e)}\n\n{traceback.format_exc()}"
        print(f"\n=== ERROR in chat_endpoint ===\n{error_details}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/users/{user_id}", response_model=UserProfileResponse)
async def get_user_profile(user_id: str, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserProfileResponse(
        id=user.id,
        user_id=user.user_id,
        name=user.name,
        age=user.age,
        gender=user.gender,
        medical_history=user.medical_history,
        created_at=user.created_at
    )

@app.post("/users", response_model=UserProfileResponse, status_code=201)
async def create_user_profile(user_data: UserProfileCreate, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    # Check if user with this user_id already exists
    existing_user = db.query(User).filter(User.user_id == user_data.user_id).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Create new user
    new_user = User(
        user_id=user_data.user_id,
        name=user_data.name,
        age=user_data.age,
        gender=user_data.gender,
        medical_history=user_data.medical_history
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserProfileResponse(
        id=new_user.id,
        user_id=new_user.user_id,
        name=new_user.name,
        age=new_user.age,
        gender=new_user.gender,
        medical_history=new_user.medical_history,
        created_at=new_user.created_at
    )

@app.patch("/users/{user_id}", response_model=UserProfileResponse)
async def update_user_profile(user_id: str, user_data: UserProfileUpdate, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update user fields if provided
    if user_data.name is not None:
        user.name = user_data.name
    if user_data.age is not None:
        user.age = user_data.age
    if user_data.gender is not None:
        user.gender = user_data.gender
    if user_data.medical_history is not None:
        user.medical_history = user_data.medical_history
    
    db.commit()
    db.refresh(user)
    
    return UserProfileResponse(
        id=user.id,
        user_id=user.user_id,
        name=user.name,
        age=user.age,
        gender=user.gender,
        medical_history=user.medical_history,
        created_at=user.created_at
    )

@app.get("/chat_history/{user_id}", response_model=List[ChatHistoryResponse])
async def get_chat_history(user_id: str, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    chat_history = db.query(ChatHistory).filter(ChatHistory.user_id == user_id).order_by(ChatHistory.timestamp.desc()).all()
    return chat_history

@app.delete("/chat_history/{user_id}")
async def clear_chat_history(user_id: str, api_key: str = Depends(verify_api_key), db: Session = Depends(get_db)):
    db.query(ChatHistory).filter(ChatHistory.user_id == user_id).delete()
    db.commit()
    return {"message": "Chat history cleared successfully"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get('PORT', 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)