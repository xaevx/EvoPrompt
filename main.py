import os
import json
import asyncio
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="EvoPrompt API", description="Evolutionary & Adversarial Prompt Intelligence Engine")

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com; connect-src 'self';"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
client = genai.Client(api_key=GEMINI_API_KEY)

# -----------------
# Pydantic Models
# -----------------

class EvolveRequest(BaseModel):
    seed: str = Field(..., min_length=5, max_length=2000, description="The seed prompt to evolve")

class PromptsSchema(BaseModel):
    prompts: list[str] = Field(description="A list of exactly 3 improved prompt variations.")

class ScoresSchema(BaseModel):
    clarity: int = Field(description="Score from 1 to 10 for clarity.")
    robustness: int = Field(description="Score from 1 to 10 for robustness.")
    resistance: int = Field(description="Score from 1 to 10 for resistance to adversarial critique.")
    practicality: int = Field(description="Score from 1 to 10 for practical usage.")
    explanation: str = Field(description="A short explanation of why these scores were given.")

# -----------------
# Core AI Functions
# -----------------

async def call_gemini(
    prompt: str, 
    system_instruction: Optional[str] = None, 
    response_schema: Optional[Any] = None, 
    max_retries: int = 3
) -> str:
    for attempt in range(max_retries):
        try:
            config = types.GenerateContentConfig(temperature=0.7)
            if system_instruction:
                config.system_instruction = system_instruction
            if response_schema:
                config.response_mime_type = "application/json"
                config.response_schema = response_schema

            response = await client.aio.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=config
            )
            return response.text
        except Exception as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt + 1)
                continue
            print(f"Gemini API Error (Attempt {attempt+1}/{max_retries}):", str(e))
            raise HTTPException(status_code=502, detail=f"AI Provider Error: {str(e)}")

# -----------------
# API Endpoints
# -----------------

@app.post("/api/evolve")
async def evolve(req: EvolveRequest):
    async def event_generator():
        try:
            def yield_msg(status: str, progress: float):
                return f"data: {json.dumps({'status': status, 'progress': progress})}\n\n"

            yield yield_msg("Mutating seed prompt into variations...", 5)
            
            prompt_mutate = f"""The user has provided a seed prompt: "{req.seed}". 
Generate 3 improved variations of this prompt. Each variation must increase specificity, add constraints, improve clarity, and introduce structured formatting."""
            
            res_mutate = await call_gemini(
                prompt=prompt_mutate,
                system_instruction="You are an expert prompt engineer.",
                response_schema=PromptsSchema
            )
            
            try:
                mutated = json.loads(res_mutate)
                prompts = mutated.get("prompts", [])
            except:
                prompts = []
            
            # Ensure safe list
            if not isinstance(prompts, list):
                prompts = [str(prompts)]
                
            prompts.insert(0, req.seed)
            prompts = prompts[:4]
            
            results = []
            queue = asyncio.Queue()
            
            async def process_variant(i: int, p: str):
                try:
                    await queue.put(yield_msg(f"[Variant {i+1}] Generating output...", 10 + i * 5))
                    out = await call_gemini(prompt=p)
                    
                    await queue.put(yield_msg(f"[Variant {i+1}] Performing adversarial attack...", 30 + i * 5))
                    attack_prompt = f"""Prompt: "{p}"\nOutput: "{out}"\nProvide your critical analysis concisely in 1-2 paragraphs."""
                    attack = await call_gemini(
                        prompt=attack_prompt,
                        system_instruction="You are a strict adversarial AI auditor. Review the prompt and output to identify logical flaws, missing constraints, or weak assumptions."
                    )
                    
                    await queue.put(yield_msg(f"[Variant {i+1}] Evaluating metrics...", 60 + i * 5))
                    eval_prompt = f"""Prompt: "{p}"\nOutput: "{out}"\nAdversarial Critique: "{attack}"\nScore the prompt considering the critique."""
                    res_eval = await call_gemini(
                        prompt=eval_prompt,
                        system_instruction="You are an AI scoring system.",
                        response_schema=ScoresSchema
                    )
                    
                    try:
                        scores = json.loads(res_eval)
                    except:
                        scores = {"clarity": 5, "robustness": 5, "resistance": 5, "practicality": 5, "explanation": "Fallback parse error"}
                    
                    total_score = sum([
                        scores.get("clarity", 5),
                        scores.get("robustness", 5),
                        scores.get("resistance", 5),
                        scores.get("practicality", 5)
                    ])
                    
                    return {
                        "prompt": p,
                        "output": out,
                        "attack": attack,
                        "scores": scores,
                        "totalScore": total_score,
                        "isBaseline": (i == 0)
                    }
                except Exception as e:
                    print(f"Error processing variant {i}: {e}")
                    return None

            # Launch concurrent processing
            tasks = [asyncio.create_task(process_variant(i, p)) for i, p in enumerate(prompts)]
            
            pending = len(tasks)
            while pending > 0:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=0.5)
                    yield msg
                except asyncio.TimeoutError:
                    done = sum(1 for t in tasks if t.done())
                    if done == len(tasks):
                        break

            # Collect all concurrent results
            for t in tasks:
                res = await t
                if res is not None:
                    results.append(res)
            
            yield yield_msg("Ranking and finalizing...", 95)
            
            # Sort by total score descending
            results.sort(key=lambda x: x["totalScore"], reverse=True)
            
            # Assign survival
            for idx, r in enumerate(results):
                r["survived"] = (idx < 2)
                
            yield f"data: {json.dumps({'results': results})}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/")
async def read_index():
    return FileResponse("index.html")

@app.get("/styles.css")
async def get_styles():
    return FileResponse("styles.css")

@app.get("/script.js")
async def get_script():
    return FileResponse("script.js")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
