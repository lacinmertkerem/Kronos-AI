import os
from flask import Flask, request, jsonify, render_template_string
from google import genai

app = Flask(__name__)

# API anahtarını güvenli bir şekilde sistemden (Environment Variables) alıyoruz
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# Telefonundan gireceğin havalı web arayüzü (HTML + CSS + JS)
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
        async function sendMsg() {
            const input = document.getElementById('user-input');
            const chatBox = document.getElementById('chat-box');
            const text = input.value.trim();
            
            if (!text) return;

            // Kullanıcı mesajını ekle
            chatBox.innerHTML += `<div class="msg user"><b>Sen:</b> ${text}</div>`;
            input.value = '';
            chatBox.scrollTop = chatBox.scrollHeight;

            // Kronos yanıtı bekliyor göstergesi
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
                document.getElementById(loadingId).outerHTML = `<div class="msg kronos"><b>Kronos:</b> ${data.response}</div>`;
            } catch (err) {
                document.getElementById(loadingId).outerHTML = `<div class="msg kronos" style="color:red;">Hata oluştu!</div>`;
            }
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message', '')
    
    if not user_message:
        return jsonify({"response": "Sizi duyamadım."})

    # Kronos'un kişiliği ve istemi
    system_prompt = "Sen Kronos adında gelişmiş bir yapay zekâ asistanısın. Kullanıcıya bir Stark yapay zekası gibi havalı, net ve yardımcı cevaplar ver."
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=f"{system_prompt}\nKullanıcı: {user_message}"
        )
        return jsonify({"response": response.text})
    except Exception as e:
        return jsonify({"response": f"Sistem hatası: {str(e)}"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)