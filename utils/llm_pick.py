
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

def pick_llm(level: str):
    """
    Picks the LLM based on the requested level.
    Uses Gemini when the API key is available.
    """

    gemini_api_key = os.getenv("GEMINI_API_KEY")

    if level.lower() == "low":

        if gemini_api_key:
            llm = ChatGoogleGenerativeAI(
                model="gemini-3.5-flash-lite",
                google_api_key=gemini_api_key,
         
            )

        else:
            raise ValueError("GEMINI_API_KEY not found in .env file")

        return llm

# llm_obj = pick_llm("low")


# response = llm_obj.invoke(
#     "What is the capital of India?"
# )

# print()
