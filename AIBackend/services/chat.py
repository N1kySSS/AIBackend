import uuid
import logging
import requests

from config import *
from data.history import *
from bs4 import BeautifulSoup
from models.Models import ChatResponse
from services.auth import get_giga_token, GIGA_TOKEN

logger = logging.getLogger(__name__)


async def chat(user_message: str):
    add_message("user", user_message)

    try:
        payload = {
            "model": GIGACHAT_PRO_URL,
            "messages": get_history(),
        }

        token = GIGA_TOKEN or get_giga_token()

        response = requests.post(
            GIGACHAT_IMAGE_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            json=payload,
            verify=False
        )

        if response.status_code == 401:
            token = get_giga_token()

            response = requests.post(
                GIGACHAT_IMAGE_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {token}",
                },
                json=payload,
                verify=False
            )

        response.raise_for_status()
        data = response.json()
        reply = data["choices"][0]["message"]["content"]

    except Exception as exc:
        logger.exception("Unexpected GigaChat response")

        add_message("assistant", "Ошибка чата")
        return {"status": False, "error": str(exc), "data": None}

    add_message("assistant", reply)
    return {"status": True, "data": ChatResponse(text=reply, image_url=None, user_question=user_message).model_dump()}


async def generate_image(description: str):
    add_message("user", description)

    rq_uid = str(uuid.uuid4())

    auth_headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': rq_uid,
        'Authorization': f'Basic {GIGACHAT_API_KEY}'
    }

    auth_resp = requests.post(
        GIGACHAT_AUTH_URL,
        headers=auth_headers,
        data={'scope': 'GIGACHAT_API_PERS'},
        verify=False
    )

    if auth_resp.status_code != 200:
        logger.error("Image auth failed: %s %s", auth_resp.status_code, auth_resp.text)
        return {"status": False, "error": str(auth_resp.text), "data": None}

    giga_token = auth_resp.json().get("access_token")

    if not giga_token:
        logger.error("Image auth response without access_token: %s", auth_resp.text)
        return {"status": False, "error": str(auth_resp.text), "data": None}

    payload = {
        "model": "GigaChat",
        "messages": [
            {"role": "system", "content": "Ты умеешь рисовать изображения на любые темы."},
            {"role": "user", "content": description}
        ],
        "function_call": "auto"
    }

    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f'Bearer {giga_token}'
    }

    img_resp = requests.post(GIGACHAT_IMAGE_URL, headers=headers, json=payload, verify=False)

    if img_resp.status_code != 200:
        logger.error("Image generation failed: %s %s", img_resp.status_code, img_resp.text)
        return {"status": False, "error": str(img_resp.text), "data": None}

    try:
        content = img_resp.json()['choices'][0]['message']['content']
    except Exception:
        add_message("assistant", "Ошибка генерации изображения")
        logger.exception("Image generation invalid JSON")
        logger.error("Raw response: %s", img_resp.text)
        return {"status": False, "error": str(img_resp.text), "data": None}

    try:
        img_tag = BeautifulSoup(content, 'html.parser').find('img')

        if not img_tag:
            logger.error("Image generation response has no <img> tag: %s", content)
            return {"status": False, "error": content, "data": None}

        src = img_tag.get('src')

        if not src:
            logger.error("Image generation response has <img> without src: %s", content)
            return {"status": False, "error": content, "data": None}
    except Exception as exc:
        add_message("assistant", "Ошибка генерации изображения")
        logger.exception("Failed to parse image src")
        return {"status": False, "error": str(exc), "data": None}

    url = f"https://gigachat.devices.sberbank.ru/api/v1/files/{src}/content"

    headers = {
        "Accept": "application/jpg",
        "Authorization": f"Bearer {giga_token}"
    }

    img_data = requests.get(url, headers=headers, verify=False).content

    filename = f"{uuid.uuid4()}.png"
    image_path = os.path.join(UPLOAD_DIR_IMAGE, filename)

    with open(image_path, "wb") as f:
        f.write(img_data)

    add_message("assistant", f"{BASE_URL}/inventory/chat/image/{filename}")

    return {"status": True, "data": ChatResponse(text=None, image_url=f"{BASE_URL}/inventory/chat/image/{filename}", user_question=description).model_dump()}
