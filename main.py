import os
from dotenv import load_dotenv
# from langchain_openai import ChatOpenAI
from openai import OpenAI
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
    convert_to_openai_messages,
)


# Load variables from .env file
load_dotenv()

# Model deployment
BASE_URL = os.getenv('LLM_BASE_URL', None)
MODEL_NAME = os.getenv('LLM_MODEL', None)
API_KEY = os.getenv('LLM_API_KEY', None)

# Model parameters
TEMPERATURE = 0
REASONING_EFFORT = 'low'
MAX_TOKENS = 2000

# Chat parameters
MAX_HISTORY = 10
SHOW_THINKING = True
TIMEOUT = None
MAX_RETRIES = 1

# Initialize model pointing to local Ollama runtime
client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=TIMEOUT,
    max_retries=MAX_RETRIES,
)

# Use inside your agent's reasoning loop
messages = [
    SystemMessage(content="You are a helpful agent."),
]

def main():
    global messages
    
    print("\n\n" + "-"*50 + "\nAssistant\n" + "-"*50, "\n")
    while True:
        user_input = input("User: ")
        if user_input in ("exit", "quit"):
            print("\n\n" + "-"*50 + "\nSession Ending\n" + "-"*50, "\n")
            break
        
        user_message = HumanMessage(content=user_input.strip())
        messages.append(user_message)
        
        stream = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=TEMPERATURE,
            reasoning_effort=REASONING_EFFORT,
            max_tokens=MAX_TOKENS,
            messages=convert_to_openai_messages(messages),
            stream=True,
        )
            
        print("\nAssistant: ", end="", flush=True)
        full_reasoning = ""
        full_response = ""
        thinking_start = False
        for chunk in stream:
            if not chunk.choices:
                continue
            
            delta = chunk.choices[0].delta
            chunk_reasoning = None
            if SHOW_THINKING:
                chunk_reasoning = (
                    getattr(delta, "reasoning_content", None)
                    or getattr(delta, "reasoning", None)
                )
                                
                # Reasoning output
                if chunk_reasoning:
                    if not thinking_start:
                        print("[THINKING] [", end="", flush=True)
                        thinking_start = True
                    full_reasoning += chunk_reasoning
                    print(f"{chunk_reasoning}", end="", flush=True)
            
            # Standard output chunks
            if delta.content:
                if thinking_start and not full_response:
                    print("]\n\n", end="", flush=True)
                full_response += delta.content
                print(delta.content, end="", flush=True)
                        
        print("\n")
        
        messages.append(AIMessage(full_response))
        
        messages = messages[-MAX_HISTORY:]


if __name__ == "__main__":
    main()
