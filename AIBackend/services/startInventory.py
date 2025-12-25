import os
import json
import logging
import pandas as pd

from langchain_classic.chains import RetrievalQA
from docx import Document
from config import UPLOAD_DIR_DOCS
from services.inventoryResources import get_inventory_retriever, get_llm

logger = logging.getLogger(__name__)


def start_inventory(input: str):
    try:
        retriever = get_inventory_retriever()
        llm = get_llm()

        prompt = f"""
            Ниже я напишу тебе список продуктов в формате: название продукта - его количество в штуках (просто цифра, например 3).
            Если названия продуктов на английском, то сперва переведи их на русский, а затем исключи те, которые не являются едой (не возвращай мне их).
            Далее мне, чтобы ты нашел сроки хранения для каждого из них: {input}.
            Если точного название продукта нет, то найди наиболее близкий по смыслу продукт и возьми его срок хранения (например, сыр косичка это тоже самое, что и сыр).
            Верни мне результат строго в формате JSON-массива, без лишнего текста:
            [
                {{
                    "product": "название",
                    "count": "количество",
                    "expiration_date": "количество дней хранения (просто число)"
                }}
            ]
        """

        qa = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=retriever,
            return_source_documents=True,
        )

        resp = qa.invoke({"query": prompt})
        generate_inventory_docs(resp["result"])

        return {"status": True, "message": "Инвентаризация сформирована"}
    except Exception as exc:
        logger.exception("start_inventory failed")
        return {"status": False, "error": str(exc)}


def generate_inventory_docs(resp_result: str):
    try:
        data = json.loads(resp_result)

        df = pd.DataFrame(data)
        excel_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.xlsx")

        df.to_excel(excel_path, index=False)
        logger.info("Excel файл '%s' успешно создан.", excel_path)

        doc = Document()
        doc.add_heading("Инвентаризация продуктов", level=1)

        table = doc.add_table(rows=1, cols=3)
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = "Название продукта"
        hdr_cells[1].text = "Количество"
        hdr_cells[2].text = "Дата окончания срока годности"

        for item in data:
            row_cells = table.add_row().cells
            row_cells[0].text = item.get("product", "Нет данных")
            row_cells[1].text = str(item.get("count", "Нет данных"))
            row_cells[2].text = item.get("expiration_date", "Нет данных")

        word_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.docx")
        doc.save(word_path)
        logger.info("Word файл '%s' успешно создан.", word_path)

    except json.JSONDecodeError:
        logger.exception("Ошибка: LLM вернул невалидный JSON")
        logger.error("Raw response: %s", resp_result)
        return {"status": False, "error": "LLM вернул невалидный JSON"}

    return {"status": True}

