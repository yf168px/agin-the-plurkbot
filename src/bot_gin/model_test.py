import requests, re

url = "http://localhost:11434/api/chat"

def send_to_model(messages):
    payload = {
        "model": "agin",
        "messages": messages,
        "options": {
            "num_ctx": 2048
        },
        "stream": False
    }

    try:
        r = requests.post(url=url, json=payload)
        r.raise_for_status()
        result = r.json()
        return result["message"]["content"]
    except requests.exceptions.HTTPError as e:
        print(f"HTTP error occurred: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Request error occurred: {e}")

def main():
    messages = list()
    while True:
        text = input("start a chat: ")
        messages.append({
            "role": "user",
            "content": text
        })

        if text == "exit":
            break

        response = send_to_model(messages)
        print(response)
        print("=" * 30)

        messages.append({
            "role": "assistant",
            "content": response
        })

if __name__ == "__main__":
    main()