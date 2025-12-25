import json
import logging
import openpyxl
import os
import requests

from config import UPLOAD_DIR_DOCS, GIGACHAT_PRO_URL, GIGACHAT_IMAGE_URL
from docx import Document
from data.history import add_message, get_history
from data.voice_history import add_voice_message, save_voice_history, get_voice_history
from models.Models import ChatResponse, VoiceChatResponse
from services.auth import GIGA_TOKEN, get_giga_token
from services.voiceChat import _get_salute_token, synthesize_speech

logger = logging.getLogger(__name__)


def load_inventory_xlsx():
    excel_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.xlsx")
    if not os.path.exists(excel_path):
        return []

    wb = openpyxl.load_workbook(excel_path)
    sheet = wb.active

    headers = [cell.value for cell in sheet[1]]
    data = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        data.append({headers[i]: row[i] for i in range(len(headers))})

    return data


def load_inventory_docx():
    docx_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.docx")
    if not os.path.exists(docx_path):
        return []

    doc = Document(docx_path)
    tables_data = []

    for table in doc.tables:
        headers = [cell.text for cell in table.rows[0].cells]

        for row in table.rows[1:]:
            tables_data.append({headers[i]: row.cells[i].text for i in range(len(headers))})

    return tables_data


INVENTORY_DATA = {
    "xlsx": load_inventory_xlsx(),
    "docx": load_inventory_docx(),
}


async def chat_for_inventory(user_message: str):
    add_message("user", user_message)

    context = f"""
    Вот твой контекст, ты можешь отвечать ТОЛЬКО по нему.
    XLSX:
    {INVENTORY_DATA['xlsx']}
    
    DOCX:
    {INVENTORY_DATA['docx']}
    """

    messages = [{"role": "system", "content": "Ты — ассистент по инвентаризации продуктов."}]
    messages.extend(get_history())
    messages.append({"role": "user", "content": context})

    try:
        payload = {
            "model": GIGACHAT_PRO_URL,
            "messages": messages
        }

        giga_token = GIGA_TOKEN or get_giga_token()

        response = requests.post(
            GIGACHAT_IMAGE_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {giga_token}",
            },
            json=payload,
            verify=False
        )

        response.raise_for_status()
        data = response.json()
        reply = data['choices'][0]['message']['content']

    except Exception as exc:
        logger.exception("Unexpected GigaChat response")

        add_message("assistant", "Ошибка чата")
        return {"status": False, "error": str(exc), "data": None}

    add_message("assistant", reply)
    return {"status": True, "data": ChatResponse(text=reply, image_url=None, user_question=user_message).model_dump()}


async def voice_chat_for_inventory(stt_text: str):
    try:
        salute_token = _get_salute_token()

        if salute_token is None:
            return {"status": False, "error": "Не удалось получить токен SmartSpeech"}

        add_voice_message("user", stt_text)

        giga_token = GIGA_TOKEN or get_giga_token()

        url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {giga_token}",
            "Content-Type": "application/json"
        }

        context = f"""
            Вот твой контекст, ты можешь отвечать ТОЛЬКО по нему.
            XLSX:
            {INVENTORY_DATA['xlsx']}

            DOCX:
            {INVENTORY_DATA['docx']}
            """

        messages = [{"role": "system", "content": "Ты — ассистент по инвентаризации продуктов."}]
        messages.extend(get_voice_history())
        messages.append({"role": "user", "content": context})

        payload = {
            "model": GIGACHAT_PRO_URL,
            "messages": messages,
            "stream": False
        }

        response = requests.post(url, headers=headers, data=json.dumps(payload), verify=False)

        if response.status_code == 200:
            answer_text = response.json()['choices'][0]['message']['content']
        else:
            logger.error("Ошибка ГигаЧат: %s %s", response.status_code, response.text)
            return {"status": False, "error": "Ошибка ответа ГигаЧата"}

        add_voice_message("assistant", answer_text)
        save_voice_history()

        audio_url = synthesize_speech(answer_text, salute_token)

        if audio_url is None:
            return {"status": False, "error": "Не удалось синтезировать речь"}

        return {"status": True,
                "data": VoiceChatResponse(text=answer_text, audio_url=audio_url, user_question=stt_text).model_dump()}
    except Exception as exc:
        logger.exception("voice_chat failed")
        return {"status": False, "error": str(exc)}
