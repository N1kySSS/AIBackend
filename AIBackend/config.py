import os

BASE_URL = "http://localhost:8000"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CV_MODEL = "yolov8n.pt"

SPEACH_BASE_URL = "SALUTE_SPEECH_PERS"
SPEACH_RECOGNIZE_URL = "https://smartspeech.sber.ru/rest/v1/speech:recognize"
SPEACH_SYNTHESIZE_URL = "https://smartspeech.sber.ru/rest/v1/text:synthesize"
SALUTE_KEY = "MDE5YTg3ZTktODBiMS03MDRjLWJiYmItMDVkZGRiZTJlM2Y4OjkyMDAyZWIyLTRlOTgtNDExMi05MTNhLTZlZTQ1MzM3YmZmNw=="

GIGACHAT_PRO_URL = "GigaChat-Pro"
GIGACHAT_BASE_URL = "GigaChat:latest"
GIGACHAT_AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
GIGACHAT_IMAGE_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
GIGACHAT_API_KEY = "MDE5OWE1MDMtYzRmYy03NjJlLTk4ZjctMjg3ZGYwYWQzY2YyOjc1MDFhNGRkLTJmNjEtNDA0NC05ZmM2LWQ5ZmZlNjgwMmMxMw=="

UPLOAD_DIR = r"C:\Users\Sova\PycharmProjects\AIBackend\uploads"
UPLOAD_DIR_VOICE = r"C:\Users\Sova\PycharmProjects\AIBackend\uploads\voices"
UPLOAD_DIR_IMAGE = r"C:\Users\Sova\PycharmProjects\AIBackend\uploads\images"
UPLOAD_DIR_DOCS = r"C:\Users\Sova\PycharmProjects\AIBackend\uploads\docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR_VOICE, exist_ok=True)
os.makedirs(UPLOAD_DIR_IMAGE, exist_ok=True)
os.makedirs(UPLOAD_DIR_DOCS, exist_ok=True)

HISTORY_FILE = r"C:\Users\Sova\PycharmProjects\AIBackend\data\json\dialog_history.json"
VOICE_HISTORY_FILE = r"C:\Users\Sova\PycharmProjects\AIBackend\data\json\voice_dialog_history.json"
