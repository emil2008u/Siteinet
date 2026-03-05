from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from openai import OpenAI
import base64

client = OpenAI(api_key="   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   ")

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Невелика база калорій
calorie_db = {
    "куряча грудка": 165,
    "рис": 130,
    "салат": 80,
    "піца": 270,
    "бургер": 295
}

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/analyze", response_class=HTMLResponse)
async def analyze(request: Request, file: UploadFile = File(...)):
    image_bytes = await file.read()
    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Що це за страва? Напиши тільки назву українською."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ]
    )

    dish = response.choices[0].message.content.strip().lower()
    calories = calorie_db.get(dish, "Немає в базі")

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "dish": dish,
            "calories": calories
        }
    )