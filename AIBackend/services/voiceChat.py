import logging
import os
import json
import uuid
import requests

from pathlib import Path
from typing import Optional
from fastapi import UploadFile
from config import BASE_URL, SALUTE_KEY, UPLOAD_DIR_VOICE, SPEACH_BASE_URL, SPEACH_RECOGNIZE_URL, SPEACH_SYNTHESIZE_URL, \
    GIGACHAT_PRO_URL
from models.Models import VoiceChatResponse
from services.auth import get_giga_token, GIGA_TOKEN
from data.voice_history import add_voice_message, save_voice_history, get_voice_history

logger = logging.getLogger(__name__)

def from_voice_to_text(file: UploadFile, content_type: str):
    try:
        salute_token = _get_salute_token()

        if salute_token is None:
            return {"status": False, "error": "Не удалось получить токен SmartSpeech"}

        input_path = save_upload(file, content_type)
        stt_text = stt(input_path, salute_token)

        if not stt_text:
            return {"status": False, "error": "Распознавание речи не вернуло текст"}

        return {"status": True, "text": stt_text, "audio_url": input_path}
    except Exception as exc:
        logger.exception("from_voice_to_text failed")
        return {"status": False, "error": str(exc)}

async def voice_chat(stt_text: str):
    try:
        salute_token = _get_salute_token()

        if salute_token is None:
            return {"status": False, "error": "Не удалось получить токен SmartSpeech"}

        add_voice_message("user", stt_text)

        giga_token = GIGA_TOKEN or get_giga_token()
        answer_text = ask_gigachat(giga_token)

        add_voice_message("assistant", answer_text)
        save_voice_history()

        audio_url = synthesize_speech(answer_text, salute_token)

        if audio_url is None:
            return {"status": False, "error": "Не удалось синтезировать речь"}

        return {"status": True, "data": VoiceChatResponse(text=answer_text, audio_url=audio_url, user_question=stt_text).model_dump()}
    except Exception as exc:
        logger.exception("voice_chat failed")
        return {"status": False, "error": str(exc)}


def _get_salute_token(scope: str = SPEACH_BASE_URL) -> Optional[str]:
    response = get_token(SALUTE_KEY, scope)

    if response is None or response.status_code != 200:
        logger.error("SmartSpeech auth failed: %s %s", getattr(response, "status_code", None), getattr(response, "text", None))
        return None

    return response.json().get('access_token')


def get_token(auth_token, scope=SPEACH_BASE_URL):
    rq_uid = str(uuid.uuid4())
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"

    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'RqUID': rq_uid,
        'Authorization': f'Basic {auth_token}'
    }

    payload = {
        'scope': scope
    }

    try:
        response = requests.post(url, headers=headers, data=payload, verify=False)
        return response
    except requests.RequestException as e:
        print(f"Ошибка: {str(e)}")
        return None


def stt(file_path: Path, token: str):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "audio/ogg;codecs=opus"
    }

    with open(file_path, "rb") as audio_file:
        audio_data = audio_file.read()

    response = requests.post(SPEACH_RECOGNIZE_URL, headers=headers, data=audio_data, verify=False)

    if response.status_code == 200:
        result = response.json()
        text_list = result.get("result", [])
        text = " ".join(text_list).strip()

        return text
    else:
        print("Ошибка:", response.status_code, response.text)
        return None


def synthesize_speech(text: str, token: str, format: str = 'wav16', voice: str = 'Bys_24000') -> Optional[str]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/text"
    }

    params = {
        "format": format,
        "voice": voice
    }

    response = requests.post(SPEACH_SYNTHESIZE_URL, headers=headers, params=params, data=text.encode(), verify=False)

    if response.status_code == 200:
        filename = f"voice_reply_{uuid.uuid4()}.wav"
        out_path = os.path.join(UPLOAD_DIR_VOICE, filename)

        with open(out_path, 'wb') as f:
            f.write(response.content)

        logger.info("Аудио успешно синтезировано: %s", out_path)
        return f"{BASE_URL}/inventory/voice/audio/{filename}"

    logger.error("TTS failed: %s %s", response.status_code, response.text)
    return None


def ask_gigachat(token: str):
    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GIGACHAT_PRO_URL,
        "messages": get_voice_history(),
        "stream": False
    }

    response = requests.post(url, headers=headers, data=json.dumps(payload), verify=False)

    if response.status_code == 200:
        return response.json()['choices'][0]['message']['content']
    else:
        logger.error("Ошибка ГигаЧат: %s %s", response.status_code, response.text)
        return "Ошибка ответа ГигаЧата"


def save_upload(file: UploadFile, content_type: str) -> Path:
    if content_type.startswith("audio/ogg"):
        ext = ".ogg"
    elif content_type.startswith("audio/mpeg"):
        ext = ".mp3"
    elif content_type.startswith("audio/flac"):
        ext = ".flac"
    elif content_type.startswith("audio/x-pcm"):
        ext = ".wav"
    else:
        ext = ".wav"

    filename = f"voice_input_{uuid.uuid4()}{ext}"
    path = Path(os.path.join(UPLOAD_DIR_VOICE, filename))

    with open(path, "wb") as f:
        f.write(file.file.read())

    return path

