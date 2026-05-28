from fastapi import FastAPI, HTTPException
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.environ.get("NVIDIA_API_KEY")
)

@app.post("/parse-query")
async def parse_query(query: dict):
    raw_query = query.get("query", "")
    if not raw_query:
        raise HTTPException(status_code=422, detail="Missing 'query' field")

    try:
        response = client.chat.completions.create(
            model="meta/llama-3.1-70b-instruct",
            messages=[
                {"role": "system", "content": (
                    "You are a shipment request parser. Extract structured data from natural language shipment requests. "
                    "Return ONLY valid JSON with exactly these fields: "
                    "\"origin\" (string, city/country), "
                    "\"destination\" (string, city/country), "
                    "\"weight_kg\" (number, convert to kg if given in other units like lbs or tons), "
                    "\"deadline_days\" (number, delivery deadline in days), "
                    "\"budget_usd\" (number, convert to USD if given in other currencies). "
                    "No markdown, no explanation, just the JSON object."
                )},
                {"role": "user", "content": f"Parse this shipment request: {raw_query}"},
            ],
            response_format={"type": "json_object"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    structured_json = response.choices[0].message.content
    try:
        parsed_json = json.loads(structured_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON response from NVIDIA NIM")

    # Convert units where needed (lbs→kg, tons→kg, EUR/GBP→USD)
    if "weight_lbs" in parsed_json:
        parsed_json["weight_kg"] = parsed_json.pop("weight_lbs") * 0.453592
    elif "weight_tons" in parsed_json:
        parsed_json["weight_kg"] = parsed_json.pop("weight_tons") * 1000

    if "budget_eur" in parsed_json:
        parsed_json["budget_usd"] = parsed_json.pop("budget_eur") * 1.07  # Approx exchange rate
    elif "budget_gbp" in parsed_json:
        parsed_json["budget_usd"] = parsed_json.pop("budget_gbp") * 1.25  # Approx exchange rate

    # Validate required fields (after unit conversions)
    for field in ["origin", "destination", "weight_kg", "deadline_days", "budget_usd"]:
        if field not in parsed_json:
            raise HTTPException(status_code=422, detail=f"Missing '{field}' field")

    return parsed_json

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

print(test)