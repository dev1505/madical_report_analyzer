import json
import os
from typing import List, Optional, Tuple

import google.generativeai as genai
import requests
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)

client = genai.GenerativeModel("gemini-2.5-flash")


class Response(BaseModel):
    text: str


GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"


clean_analytics_schema = {
    "type": "object",
    "title": "Analytics_Response",
    "properties": {
        "data": {
            "type": "array",
            "title": "Data",
            "items": {
                "type": "object",
                "title": "Analytics",
                "properties": {
                    "nutrient": {
                        "type": "string",
                        "title": "Nutrient",
                        "description": "Name of the nutrient (e.g., Iron, Vitamin D)",
                    },
                    "detail": {
                        "type": "object",
                        "title": "Nutrients_Detail",
                        "properties": {
                            "result": {
                                "type": "number",
                                "title": "Result",
                                "description": "Measured value of the nutrient",
                            },
                            "unit": {
                                "type": "string",
                                "title": "Unit",
                                "description": "Unit of measurement (e.g., mg/dL, µg/dL)",
                            },
                            "reference_range": {
                                "type": "array",
                                "title": "Reference Range",
                                "description": "Expected normal range for this nutrient",
                                "items": {"type": "number"},
                                "minItems": 2,
                                "maxItems": 2,
                            },
                            "remark": {
                                "type": "string",
                                "title": "Remark",
                                "description": "Interpretation such as Normal, Low, or Deficient",
                            },
                            "observations": {
                                "type": "string",
                                "title": "Observations",
                                "description": "Brief clinical observation based on the result",
                            },
                            "recommendations": {
                                "type": "string",
                                "title": "Recommendations",
                                "description": "Doctor’s suggestions or dietary recommendations",
                            },
                        },
                        "required": ["remark", "observations"],
                    },
                },
                "required": ["nutrient", "detail"],
            },
        }
    },
    "required": ["data"],
}

clean_summary_schema = {
    "title": "MedicalReportAnalytics",
    "type": "object",
    "properties": {
        "patient_info": {
            "type": "object",
            "properties": {
                "name": {"type": ["string", "null"]},
                "age": {"type": ["integer", "null"]},
                "gender": {"type": ["string", "null"]},
                "date": {"type": ["string", "null"], "format": "date"},
                "doctor": {"type": ["string", "null"]},
                "lab": {"type": ["string", "null"]},
            },
            "required": ["name", "age", "gender"],
        },
        "summary": {"type": ["string", "null"]},
        "tests": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": ["string", "null"]},
                    "nutrient": {"type": ["string", "null"]},
                    "result": {"type": ["number", "null"]},
                    "unit": {"type": ["string", "null"]},
                    "reference_range": {
                        "type": "array",
                        "items": {"type": ["number", "null"]},
                        "minItems": 2,
                        "maxItems": 2,
                    },
                    "remark": {"type": ["string", "null"]},
                    "observations": {"type": ["string", "null"]},
                    "recommendations": {"type": ["string", "null"]},
                },
                "required": ["nutrient", "result"],
            },
        },
        "diagnosis": {"type": "array", "items": {"type": "string"}},
        "possible_causes": {"type": "array", "items": {"type": "string"}},
        "recommendations": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["patient_info", "summary", "tests"],
}


class LlmService:
    @staticmethod
    def generate_report(prompt: str):
        response = client.generate_content(prompt)
        usage = getattr(response, "usage_metadata", None)
        input_tokens: int = usage.prompt_token_count if usage else 0
        output_tokens: int = usage.candidates_token_count if usage else 0
        total_tokens: int = (
            usage.total_token_count if usage else input_tokens + output_tokens
        )
        cost_per_input_token = 0.000125 / 1000
        cost_per_output_token = 0.000375 / 1000
        estimated_cost: float = (
            input_tokens * cost_per_input_token + output_tokens * cost_per_output_token
        )
        result = {
            "text": response.text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "user_cost": round(estimated_cost, 6),
        }
        return result

    @staticmethod
    def generate_report_analytics(prompt: str):
        headers = {
            "Content-Type": "application/json",
        }
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "response_mime_type": "application/json",
                "response_schema": clean_analytics_schema,
            },
        }
        response = requests.post(GEMINI_API_URL, headers=headers, json=payload)
        if response.status_code != 200:
            raise Exception(
                f"Gemini API error: {response.status_code} - {response.text}"
            )
        data = response.json()
        model_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "{}")
        )
        try:
            parsed = json.loads(model_text)
        except json.JSONDecodeError:
            parsed = {"raw_text": model_text}

        return parsed
