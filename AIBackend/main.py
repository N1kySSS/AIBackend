import os
import httpx

from fastapi import FastAPI, UploadFile, File, HTTPException
from contextlib import asynccontextmanager
from fastapi.responses import FileResponse
from config import UPLOAD_DIR_DOCS, UPLOAD_DIR_VOICE, UPLOAD_DIR_IMAGE
from data.history import get_history
from data.history import load_history, save_history
from data.voice_history import load_voice_history, save_voice_history, get_voice_history
from services.auth import get_giga_token, GIGA_TOKEN
from services.chat import chat, generate_image
from services.chatInventoryOnly import chat_for_inventory, voice_chat_for_inventory
from services.startInventory import start_inventory
from services.startInventoryFromPhoto import start_inventory_from_photo
from services.updateInventory import update_inventory
from services.voiceChat import from_voice_to_text, voice_chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing backend")

    load_history()
    load_voice_history()
    print("History loaded")

    if GIGA_TOKEN == "":
        token = get_giga_token()
        print("GigaChat token obtained:", token)

    yield

    print("Shutting down backend")

    save_history()
    save_voice_history()
    print("History saved")


app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": True, "message": "Active"}


@app.post("/inventory/start")
async def inventory_start(query: str):
    result = start_inventory(query)

    if not result.get("status"):
        raise HTTPException(status_code=500, detail=result.get("error", "Inventory generation failed"))

    return {"status": True, "message": result.get("message")}


@app.post("/inventory/start/photo")
async def inventory_start_from_photo(file: UploadFile = File(...)):
    result = start_inventory_from_photo(file)

    if not result.get("status"):
        raise HTTPException(status_code=500, detail=result.get("error", "Inventory generation failed"))

    return {"status": True, "message": result.get("message")}


@app.post("/inventory/update")
async def inventory_update(query: str):
    result = update_inventory(query)

    if not result.get("status"):
        raise HTTPException(status_code=500, detail=result.get("error", "Inventory update failed"))

    return {"status": True, "message": result.get("message")}


@app.get("/inventory/chat")
async def inventory_chat(query: str):
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://localhost:7000/agent/chat",
                params={"query": query}
            )

        data = response.json()

        if not data.get("status"):
            raise HTTPException(status_code=500, detail="Ошибка микросервиса")

        tool_name = data.get("tool")

        if tool_name == "general_chat_tool":
            result = await chat(query)

        elif tool_name == "inventory_chat_tool":
            result = await chat_for_inventory(query)

        elif tool_name == "generate_image_tool":
            result = await generate_image(query)

        else:
            raise HTTPException(status_code=500, detail=f"Неизвестный инструмент: {tool_name}")

        if not result.get("status"):
            raise HTTPException(status_code=500, detail="Ошибка чата")

        return result

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/inventory/chat/history")
async def inventory_chat_history():
    return {"status": True, "data": get_history()}


@app.post("/inventory/voice/chat")
async def inventory_voice_chat(file: UploadFile = File(...)):
    try:
        content_type = file.content_type

        result = from_voice_to_text(file, content_type)

        if not result.get("status"):
            raise HTTPException(status_code=500, detail=result.get("error"))

        stt_text = result.get("text")

        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://localhost:7000/agent/voice",
                params={"query": stt_text}
            )

        data = response.json()

        if not data.get("status"):
            raise HTTPException(status_code=500, detail="Ошибка микросервиса")

        tool_name = data.get("tool")

        if tool_name == "general_voice_chat_tool":
            result = await voice_chat(stt_text)

        elif tool_name == "inventory_voice_chat_tool":
            result = await voice_chat_for_inventory(stt_text)

        else:
            raise HTTPException(status_code=500, detail=f"Неизвестный инструмент: {tool_name}")

        if not result.get("status"):
            raise HTTPException(status_code=500, detail="Ошибка чата")

        return result

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/inventory/voice/history")
async def inventory_voice_chat_history():
    return {"status": True, "data": get_voice_history()}


@app.get("/inventory/voice/audio/{filename}")
async def get_voice_audio(filename: str):
    file_path = os.path.join(UPLOAD_DIR_VOICE, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(file_path, media_type="audio/wav", filename=filename)


@app.get("/inventory/chat/image/{filename}")
async def get_image(filename: str):
    file_path = os.path.join(UPLOAD_DIR_IMAGE, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(file_path, media_type="image/png")


@app.get("/inventory/files/docx")
async def get_docx():
    file_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.docx")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        file_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename="inventory.docx"
    )


@app.get("/inventory/files/xlsx")
async def get_xlsx():
    file_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.xlsx")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        file_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="inventory.xlsx"
    )
