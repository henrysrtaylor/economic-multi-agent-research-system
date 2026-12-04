"""Console frontend for the local chat API."""

import os

import requests
from dotenv import load_dotenv

load_dotenv()

BACKEND_HOST = os.environ["BACKEND_HOST"]
BACKEND_PORT = int(os.environ["BACKEND_PORT"])
CHAT_ENDPOINT = f"http://{BACKEND_HOST}:{BACKEND_PORT}/chat"
HTTP_ERROR_MESSAGES = {
    403: "I'm sorry, I can't help with that request.",
    404: (
        "This conversation is no longer available. "
        "Please restart the frontend to begin a new chat."
    ),
    422: "Please enter a message between 1 and 10,000 characters.",
}
REQUEST_ERROR_MESSAGE = (
    "I'm having trouble completing that request right now. Please try again later."
)
CONNECTION_ERROR_MESSAGE = (
    "I'm having trouble connecting right now. Please try again later."
)
RESPONSE_ERROR_MESSAGE = (
    "I'm having trouble getting a response right now. Please try again later."
)
INVALID_RESPONSE_ERROR = "The backend returned an invalid response."


def main() -> None:
    conversation_id: str | None = None

    print("\n\n" + "-" * 50 + "\nFact Checking Assistant\n" + "-" * 50, "\n")
    while True:
        user_input = input("\nUser:\n\t")
        if user_input in ("exit", "quit"):
            break

        try:
            response = requests.post(
                CHAT_ENDPOINT,
                json={"message": user_input, "conversation_id": conversation_id},
                timeout=None,
            )
            if not response.ok:
                message = HTTP_ERROR_MESSAGES.get(
                    response.status_code, REQUEST_ERROR_MESSAGE
                )
                print(
                    f"\nAssistant:\n\t{message}\n",
                    flush=True,
                )
                continue
            result = response.json()
            if not isinstance(result, dict):
                raise ValueError(INVALID_RESPONSE_ERROR)
            if not isinstance(result.get("response"), str) or not isinstance(
                result.get("conversation_id"), str
            ):
                raise ValueError(INVALID_RESPONSE_ERROR)
        except (requests.RequestException, ValueError) as error:
            message = (
                CONNECTION_ERROR_MESSAGE
                if isinstance(error, (requests.ConnectionError, requests.Timeout))
                else RESPONSE_ERROR_MESSAGE
            )
            print(
                f"\nAssistant:\n\t{message}\n",
                flush=True,
            )
            continue

        print(f"\nAssistant:\n\t{result['response']}\n", end="", flush=True)
        conversation_id = result["conversation_id"]


if __name__ == "__main__":
    main()
