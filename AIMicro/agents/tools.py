from langchain.tools import tool


@tool
def general_chat_tool(stub: str) -> str:
    """Отвечает на любые вопросы"""
    return "general_chat_tool"


@tool
def inventory_chat_tool(stub: str) -> str:
    """Отвечает строго по содержимому файлов inventory.docx/xlsx"""
    return "inventory_chat_tool"


@tool
def generate_image_tool(stub: str) -> str:
    """Создаёт изображение по запросу"""
    return "generate_image_tool"


@tool
def general_voice_chat_tool(stub: str) -> str:
    """Отвечает на любые вопросы, вопросы извлекаются из голосового сообщения пользователя"""
    return "general_voice_chat_tool"


@tool
def inventory_voice_chat_tool(stub: str) -> str:
    """Отвечает строго по содержимому файлов inventory.docx/xlsx, вопросы извлекаются из голосового сообщения пользователя"""
    return "inventory_voice_chat_tool"
