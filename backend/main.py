import os
import json
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Initialize FastAPI
app = FastAPI(title="Vitals.AI Backend API")

# Configure CORS so your frontend can communicate with FastAPI smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fetch API Key securely
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("CRITICAL ERROR: GEMINI_API_KEY is missing from environment variables!")

genai.configure(api_key=API_KEY)

# Load custom prompts from prompts.json file
PROMPTS_FILE = Path(__file__).parent / "prompts.json"
try:
    with open(PROMPTS_FILE, "r", encoding="utf-8") as f:
        prompts = json.load(f)
except Exception as e:
    # Fallback to robust default instructions if JSON loading fails
    prompts = {
        "diet_system_instruction": "Act as a professional clinical nutritionist. Create a clean, structural diet plan. Provide an 'Example Day' breakdown and key focus points. Keep the language highly structural, direct, and clear. Avoid conversational fluff. Output clean HTML list items (<li>) or clean plain paragraphs.",
        "fitness_system_instruction": "Act as an expert personal physical trainer. Write a tailored exercise routine plan. Structure the routine with a Warm-up section, Main Routine exercises with distinct sets/reps, and a Cool-down phase. Keep instructions direct, practical, and highly structural. Output clean HTML list items (<li>) or clean plain paragraphs.",
        "mind_system_instruction": "You are a compassionate, non-diagnostic student mental health and coping skills coach. Provide a warm, supportive, and safe response. Offer 2 or 3 small, concrete, immediate actions they can try right now to navigate stress or anxiety. Remind them gently at the end that this is educational coaching and not crisis or clinical medical support."
    }

# Instantiate dedicated models for each agent role with their respective system instructions
diet_model = genai.GenerativeModel(
    model_name="gemini-3.1-flash-lite",
    system_instruction=prompts.get("diet_system_instruction")
)
fitness_model = genai.GenerativeModel(
    model_name="gemini-3.1-flash-lite",
    system_instruction=prompts.get("fitness_system_instruction")
)
mind_model = genai.GenerativeModel(
    model_name="gemini-3.1-flash-lite",
    system_instruction=prompts.get("mind_system_instruction")
)

class DietRequest(BaseModel):
    preference: str
    budget: str
    goal: str
    bmiContext: str = "None"

class FitnessRequest(BaseModel):
    level: str
    focus: str

class ChatRequest(BaseModel):
    message: str

async def stream_gemini_response(model, prompt_text: str):
    try:
        # Call generate_content_async to run non-blocking network request
        response = await model.generate_content_async(prompt_text, stream=True)
        # Iterate asynchronously over the streaming chunks
        async for chunk in response:
            try:
                if chunk.text:
                    yield chunk.text
                    await asyncio.sleep(0.01)
            except Exception:
                # Handle/skip safety-blocked or empty chunks without crashing the stream
                pass
    except Exception as e:
        yield f"\n[Backend Error occurred: {str(e)}]"

@app.post("/api/diet")
async def generate_diet(request: DietRequest):
    prompt = (
        f"Create a personalized diet plan for a person with a dietary preference of '{request.preference}', "
        f"a budget track of '{request.budget}', and the following health goal: '{request.goal}'. "
        f"Current calculated BMI context: {request.bmiContext}."
    )
    return StreamingResponse(stream_gemini_response(diet_model, prompt), media_type="text/plain")

@app.post("/api/fitness")
async def generate_fitness(request: FitnessRequest):
    prompt = (
        f"Write a tailored exercise routine plan optimized for a '{request.level}' fitness level, "
        f"focusing exclusively on a target focus of '{request.focus}'."
    )
    return StreamingResponse(stream_gemini_response(fitness_model, prompt), media_type="text/plain")

@app.post("/api/mind")
async def mind_coach_chat(request: ChatRequest):
    prompt = f"The student shares the following concern: '{request.message}'."
    return StreamingResponse(stream_gemini_response(mind_model, prompt), media_type="text/plain")