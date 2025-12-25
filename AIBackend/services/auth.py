import uuid
import requests
from config import GIGACHAT_API_KEY, GIGACHAT_AUTH_URL

GIGA_TOKEN = ""

def get_giga_token():
    global GIGA_TOKEN

    rq_uid = str(uuid.uuid4())

    payload = {'scope': 'GIGACHAT_API_PERS'}

    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': rq_uid,
        'Authorization': f'Basic {GIGACHAT_API_KEY}'
    }

    response = requests.post(GIGACHAT_AUTH_URL, headers=headers, data=payload, verify=False)
    response.raise_for_status()

    GIGA_TOKEN = response.json()['access_token']
    return GIGA_TOKEN
