import os
import requests
from dotenv import load_dotenv

# Load your API key
load_dotenv(".env")
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("Error: API Key not found.")
    exit()

print("Querying Google AI Studio for available models...\n")

# Query the REST API directly, bypassing LangChain
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
response = requests.get(url)

if response.status_code != 200:
    print(f"API Error {response.status_code}: {response.text}")
else:
    print("✅ Models supported for your key:")
    for model in response.json().get("models", []):
        if "generateContent" in model.get("supportedGenerationMethods", []):
            # Print the exact string LangChain needs (stripping 'models/')
            print(f" -> {model['name'].replace('models/', '')}")