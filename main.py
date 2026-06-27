import os
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.call_functions import available_functions, call_function

from config import *

# Load gemini API
load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")
if api_key is None:
    raise RuntimeError("Gemini API key was not found in .env")

# Parse user input
parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("user_prompt", type=str, help="User prompt")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()

# Conversation history
messages: list[types.Content] = [
    types.Content(role="user", parts=[types.Part(text=args.user_prompt)])
]

# Generate AI response
response = None
for _ in range(20):
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=messages,
        config=types.GenerateContentConfig(
            tools=[available_functions], system_instruction=SYSTEM_PROMPT)
    )

    # Print AI response to user
    if response.usage_metadata is None:
        raise RuntimeError("Prompt metadata is None. Likely failed API request.")
    if args.verbose:
        print("User prompt: ", args.user_prompt)
        print("Prompt tokens: ", response.usage_metadata.prompt_token_count)
        print("Response tokens: ", response.usage_metadata.candidates_token_count)
    if response.function_calls is None:
        print(response.text)
        break
    else: # Manage function calls of AI
        function_results = []
        for function_call in response.function_calls:
            function_call_result = call_function(function_call, args.verbose)
            if not function_call_result.parts:
                raise Exception("Failed to get parts of function call result")
            if function_call_result.parts[0].function_response is None:
                raise Exception("No function response object for first item")
            if function_call_result.parts[0].function_response.response is None:
                raise Exception("No function response data for first item")
            function_results.append(function_call_result.parts[0])
            if args.verbose:
                print(f"-> {function_call_result.parts[0].function_response.response}")
        messages.append(types.Content(role="user", parts=function_results))
        
    if response is not None and response.candidates is not None:
        for cand in response.candidates:
            messages.append(cand.content)
else: # If for loop didn't end with `break`
    print("Maximum number of AI calls (20) exceeded.")
    exit(1)