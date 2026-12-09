import os
import time
from flask import Flask, request, jsonify, render_template_string
from google import genai
from google.genai import types
from google.genai.errors import APIError

app = Flask(__name__)

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

SYSTEM_PROMPT = (
    "Sen Kronos adında gelişmiş bir yapay zekâ asistanısın. "
    "Kullanıcıya bir Stark yapay zekası gibi havalı, net ve yardımcı cevaplar ver."
)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>KRONOS // Stark Interface</title>
    <style>
        body {
            background-color: #0b0e14;
            color: #00f0ff;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            display: flex;
            flex-direction: column;
            height: 90vh;
            box-sizing: border-box;
        }
        h2 {
            text-align: center;
            letter-spacing: 3px;
            border-bottom: 1px solid #00f0ff;
            padding-bottom: 10px;
            margin-top: 0;
        }
        #chat-box {
            flex: 1;
            overflow-y: auto;
            border: 1px solid #00f0ff33;
            padding: 15px;
            border-radius: 8px;
            background: #05070a;
            margin-bottom: 15px;
        }
        .msg {
            margin-bottom: 12px;
            padding: 8px 12px;
            border-radius: 5px;
            max-width: 80%;
            word-wrap: break-word;
            white-space: pre-wrap;
        }
        .user {
            background: #00f0ff22;
            color: #fff;
            margin-left: auto;
            border-left: 3px solid #00f0ff;
        }
        .kronos {
            background: #111a2e;
            color: #00f0ff;
            margin-right: auto;
            border-left: 3px solid #00aaff;
        }
        .input-container {
            display: flex;
            gap: 10px;
        }
        input {
            flex: 1;
            padding: 12px;
            border-radius: 5px;
            border: 1px solid #00f0ff;
            background: #0b0e14;
            color: #fff;
            font-size: 16px;
        }
        button {
            padding: 12px 20px;
            background: #00f0ff;
            color: #000;
            border: none;
            border-radius: 5px;
            font-weight: bold;
            cursor: pointer;
        }
    </style>
</head>
<body>
    <h2>KRONOS SYSTEM</h2>
    <div id="chat-box"></div>
    <div class="input-container">
        <input type="text" id="user-input" placeholder="Kronos'a komut ver..." onkeypress="if(event.key==='Enter') sendMsg()">
        <button onclick="sendMsg()">GÖNDER</button>
    </div>

    <script>
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        async function sendMsg() {
            const input = document.getElementById('user-input');
            const chatBox = document.getElementById('chat-box');
            const text = input.value.trim();

            if (!text) return;

            chatBox.innerHTML += `<div class="msg user"><b>Sen:</b> ${escapeHtml(text)}</div>`;
            input.value = '';
            chatBox.scrollTop = chatBox.scrollHeight;

            const loadingId = 'loading-' + Date.now();
            chatBox.innerHTML += `<div class="msg kronos" id="${loadingId}"><i>Kronos yanıtlıyor...</i></div>`;
            chatBox.scrollTop = chatBox.scrollHeight;

            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: text })
                });
                const data = await response.json();
                const target = document.getElementById(loadingId);
                if (target) {
                    target.outerHTML = `<div class="msg kronos"><b>Kronos:</b> ${escapeHtml(data.response)}</div>`;
                }
            } catch (err) {
                const target = document.getElementById(loadingId);
                if (target) {
                    target.outerHTML = `<div class="msg kronos" style="color:#ff5555;">Bağlantı hatası oluştu!</div>`;
                }
            }
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    </script>
</body>
</html>
"""


def generate_with_retry(user_message: str, max_retries: int = 3) -> str:
    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    config = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_message,
                config=config,
            )
            return response.text or "Yanıt boş döndü."
        except APIError as e:
            status_code = getattr(e, "code", None)
            if status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                wait_time = 2 ** (attempt + 1)
                time.sleep(wait_time)
                continue
            return f"API hatası ({status_code}): {e.message}"
        except Exception as e:
            return f"Sistem hatası: {str(e)}"

    return "Sunucu şu an yoğun, lütfen birazdan tekrar dene."


@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)


@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get('message') or '').strip()

    if not user_message:
        return jsonify({"response": "Sizi duyamadım."})

    reply = generate_with_retry(user_message)
    return jsonify({"response": reply})


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)