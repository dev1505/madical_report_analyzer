import os

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")


import google.generativeai as genai


class LlmService:
    @staticmethod
    def generate_report(prompt: str):
        response = model.generate_content(prompt)
        usage = getattr(response, "usage_metadata", None)
        input_tokens = usage.prompt_token_count if usage else 0
        output_tokens = usage.candidates_token_count if usage else 0
        total_tokens = (
            usage.total_token_count if usage else input_tokens + output_tokens
        )
        cost_per_input_token = 0.000125 / 1000
        cost_per_output_token = 0.000375 / 1000
        estimated_cost = (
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
        response = model.generate_content(prompt)
        usage = getattr(response, "usage_metadata", None)
        input_tokens = usage.prompt_token_count if usage else 0
        output_tokens = usage.candidates_token_count if usage else 0
        total_tokens = (
            usage.total_token_count if usage else input_tokens + output_tokens
        )
        cost_per_input_token = 0.000125 / 1000
        cost_per_output_token = 0.000375 / 1000
        estimated_cost = (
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
