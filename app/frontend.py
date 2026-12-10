"""Console frontend for the local chat API."""

import os
from collections.abc import Iterator

import requests
from dotenv import load_dotenv

from agenticfactchecker.chat.models import ChatResponse, MessageData

load_dotenv()

BACKEND_HOST = os.environ["BACKEND_HOST"]
BACKEND_PORT = int(os.environ["BACKEND_PORT"])
CHAT_ENDPOINT = f"http://{BACKEND_HOST}:{BACKEND_PORT}/chat"

# error messages to respond with if certain errors are seen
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


def read_events(response: requests.Response) -> Iterator[tuple[str, str]]:
    """Read SSE frames and yield their event name and JSON text."""
    response.encoding = "utf-8"
    event_name = None
    data_lines = []

    # reads incoming lines incrementally. chunk=1 starts showing small updates
    for line in response.iter_lines(chunk_size=1, decode_unicode=True):
        # here yields the event and data
        # empty string indicates line is complete so yield
        if line == "":
            if event_name is None and not data_lines:
                continue

            if event_name is None or not data_lines:
                raise ValueError(INVALID_RESPONSE_ERROR)

            yield event_name, "\n".join(data_lines)

            event_name = None
            data_lines = []
            continue

        # : is sse comments/ heartbeats
        if line.startswith(":"):
            continue

        # below here builds data line for an event
        # splits first :, leaving contents untouched
        field, _, value = line.partition(":")
        value = value.removeprefix(" ")

        if field == "event":
            event_name = value
        elif field == "data":
            data_lines.append(value)

    if event_name is not None or data_lines:
        raise ValueError(INVALID_RESPONSE_ERROR)


def main() -> None:
    conversation_id: str | None = None

    print(
        "\n\n"
        + "-" * 50
        + "\nEMARS - Economic Multi-Agent Research System\n"
        + "-" * 50,
        "\n",
    )
    print(
        "Agent:\n\tHi, I'm EMARS, your economic research system. "
        "I help you investigate claims and explore economic impacts.\n"
    )
    print(
        "Disclaimer: Verdicts and confidence scores reflect retrieved evidence; "
        "original sources are not independently verified, scores are not "
        "definitive probabilities of truth, and decision models are an "
        "emerging technology.\n"
    )

    while True:
        user_input = input("\nUser:\n\t")
        if user_input in ("exit", "quit"):
            break

        try:
            with requests.post(
                CHAT_ENDPOINT,
                json={"message": user_input, "conversation_id": conversation_id},
                timeout=None,
                stream=True,
            ) as response:
                # if request raised an error before steaming begins
                # errors during streams are returned via streaming
                if not response.ok:
                    message = HTTP_ERROR_MESSAGES.get(
                        response.status_code, REQUEST_ERROR_MESSAGE
                    )
                    print(
                        f"\nSystem:\n\t{message}\n",
                        flush=True,
                    )
                    continue

                # streaming events
                # opens loop which doesnt close until
                # streaming event stops
                assistant_started = False
                for event_name, raw_data in read_events(response):
                    if event_name == "final":
                        result = ChatResponse.model_validate_json(raw_data)
                        if not assistant_started:
                            print("\nAssistant:", flush=True)
                        else:
                            print(flush=True)
                        print(
                            f"\t{result.response}\n",
                            flush=True,
                        )
                        conversation_id = str(result.conversation_id)
                        break

                    if event_name not in ("progress", "error"):
                        raise ValueError(INVALID_RESPONSE_ERROR)

                    payload = MessageData.model_validate_json(raw_data)
                    if event_name == "error":
                        print(f"\nSystem:\n\t{payload.message}\n", flush=True)
                        break
                    if not assistant_started:
                        print("\nAssistant:", flush=True)
                        assistant_started = True
                    print(f"\t{payload.message}", flush=True)

                else:
                    # connection ended without final answer or error
                    raise ValueError(INVALID_RESPONSE_ERROR)

        except (requests.RequestException, ValueError) as error:
            message = (
                CONNECTION_ERROR_MESSAGE
                if isinstance(error, (requests.ConnectionError, requests.Timeout))
                else RESPONSE_ERROR_MESSAGE
            )
            print(
                f"\nSystem:\n\t{message}\n",
                flush=True,
            )
            continue


if __name__ == "__main__":
    main()
