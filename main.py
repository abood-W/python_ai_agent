import os
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types

from prompts import system_prompt
from functions.call_function import available_functions, call_function

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument(
    "--verbose",
    action="store_true",
    help="Enable verbose output",
)
parser.add_argument(
    "user_prompt",
    type=str,
    help="User Prompt",
)
args = parser.parse_args()

messages: list[types.Content] = [
    types.Content(
        role="user",
        parts=[types.Part(text=args.user_prompt)],
    )
]

for _ in range(20):
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=messages,
        config=types.GenerateContentConfig(
            tools=[available_functions],
            system_instruction=system_prompt,
        ),
    )

    if response.usage_metadata is None:
        raise RuntimeError(
            "The API response did not include usage metadata."
        )

    # Add the model's response to the conversation history
    if response.candidates:
        for candidate in response.candidates:
            messages.append(candidate.content)

    # Handle tool calls
    if response.function_calls:
        function_results = []

        for function_call in response.function_calls:
            function_call_result = call_function(
                function_call,
                args.verbose,
            )

            if not function_call_result.parts:
                raise RuntimeError(
                    "Function call returned no parts."
                )

            function_response = (
                function_call_result.parts[0].function_response
            )

            if function_response is None:
                raise RuntimeError(
                    "Function response is missing."
                )

            if function_response.response is None:
                raise RuntimeError(
                    "Function response data is missing."
                )

            function_results.append(
                function_call_result.parts[0]
            )

            if args.verbose:
                print(f"-> {function_response.response}")

        # Add tool responses to the conversation
        messages.append(
            types.Content(
                role="user",
                parts=function_results,
            )
        )

    else:
        print("Final response:")
        print(response.text)
        break

else:
    print("Error: Maximum iterations reached.")