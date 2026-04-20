from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from typing import List, Dict, Any
import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
import os
import json
import asyncio
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI()

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
client = genai.Client(api_key=GEMINI_API_KEY)

async def call_gemini(messages: List[Dict[str, str]], json_mode: bool = False, max_retries: int = 6):
    prompt = messages[0]["content"] if messages else ""
    for attempt in range(max_retries):
        try:
            if json_mode:
                response = await client.aio.models.generate_content(
                    model='models/gemini-2.5-flash',
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
            else:
                response = await client.aio.models.generate_content(
                    model='models/gemini-2.5-flash',
                    contents=prompt
                )
            return response.text
        except Exception as e:
            if "429" in str(e):
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt + 1)
                    continue
            print(f"Gemini API Error (Attempt {attempt+1}/{max_retries}):", str(e))
            if attempt == max_retries - 1:
                raise

class EvolveRequest(BaseModel):
    seed: str

@app.post("/api/evolve")
async def evolve(req: EvolveRequest):
    async def event_generator():
        try:
            def yield_msg(status: str, progress: float):
                return f"data: {json.dumps({'status': status, 'progress': progress})}\n\n"

            yield yield_msg("Mutating seed prompt into variations...", 10)
            
            prompt_mutate = f"""You are an expert prompt engineer. The user has provided a seed prompt: "{req.seed}". 
Generate 3 improved variations of this prompt. Each variation must increase specificity, add constraints, improve clarity, and introduce structured formatting.
Respond ONLY with a valid JSON object containing a "prompts" array of strings. Example format:
{{
  "prompts": [
    "variation 1 text",
    "variation 2 text",
    "variation 3 text"
  ]
}}"""
            res_mutate = await call_gemini([{"role": "user", "content": prompt_mutate}], json_mode=True)
            try:
                mutated = json.loads(res_mutate)
                prompts = mutated.get("prompts", [])
            except:
                prompts = [req.seed]
            
            if not isinstance(prompts, list):
                prompts = [prompts]
                
            prompts.insert(0, req.seed)
            prompts = prompts[:4]
            
            results = []
            step_size = 80 / len(prompts) if len(prompts) > 0 else 80
            
            for i, p in enumerate(prompts):
                base_progress = 10 + (i * step_size)
                
                yield yield_msg(f"[Variant {i+1}/{len(prompts)}] Generating output...", base_progress + (step_size * 0.2))
                out = await call_gemini([{"role": "user", "content": p}])
                
                yield yield_msg(f"[Variant {i+1}/{len(prompts)}] Performing adversarial attack...", base_progress + (step_size * 0.5))
                attack_prompt = f"""You are an adversarial AI auditor. Review the following prompt and its output. Create a critical adversarial analysis that identifies logical flaws, detects inconsistencies, and challenges weak assumptions in the output relative to the prompt.
Prompt: "{p}"
Output: "{out}"
Provide your critical analysis concisely in 1-2 paragraphs."""
                attack = await call_gemini([{"role": "user", "content": attack_prompt}])
                
                yield yield_msg(f"[Variant {i+1}/{len(prompts)}] Evaluating metrics...", base_progress + (step_size * 0.8))
                eval_prompt = f"""You are an AI scoring system. Evaluate the following prompt-output pair considering its adversarial critique.
Prompt: "{p}"
Output: "{out}"
Adversarial Critique: "{attack}"
Score each of the following metrics from 1 to 10: Clarity, Robustness, Resistance (to adversarial critique), Practicality.
Respond ONLY with a valid JSON object. Example format:
{{
  "clarity": 8,
  "robustness": 7,
  "resistance": 6,
  "practicality": 9,
  "explanation": "Short summary of why these scores were given."
}}"""
                res_eval = await call_gemini([{"role": "user", "content": eval_prompt}], json_mode=True)
                try:
                    scores_json = json.loads(res_eval)
                    scores = {
                        "clarity": scores_json.get("clarity", 5),
                        "robustness": scores_json.get("robustness", 5),
                        "resistance": scores_json.get("resistance", 5),
                        "practicality": scores_json.get("practicality", 5),
                        "explanation": scores_json.get("explanation", "")
                    }
                except:
                    scores = {"clarity": 5, "robustness": 5, "resistance": 5, "practicality": 5, "explanation": "Fallback parse error"}
                
                total_score = scores["clarity"] + scores["robustness"] + scores["resistance"] + scores["practicality"]
                
                results.append({
                    "prompt": p,
                    "output": out,
                    "attack": attack,
                    "scores": scores,
                    "totalScore": total_score,
                    "isBaseline": (i == 0)
                })
            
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
