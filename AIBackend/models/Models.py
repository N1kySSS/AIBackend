from typing import Optional
from pydantic import BaseModel

class ChatResponse(BaseModel):
    text: Optional[str] = None
    image_url: Optional[str] = None
    user_question: Optional[str] = None

class VoiceChatResponse(BaseModel):
    text: Optional[str] = None
    audio_url: Optional[str] = None
    user_question: Optional[str] = None
