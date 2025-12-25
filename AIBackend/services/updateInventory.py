import os
import json
import logging
import pandas as pd

from langchain_classic.chains import RetrievalQA
from docx import Document
from openpyxl import load_workbook
from config import UPLOAD_DIR_DOCS
from services.inventoryResources import tokenize, get_inventory_retriever, get_llm

logger = logging.getLogger(__name__)


def update_inventory(input: str):
    try:
        retriever = get_inventory_retriever()
        llm = get_llm()

        prompt = f"""
            Ниже я напишу тебе список продуктов в формате: название продукта - его количество в штуках (просто цифра, например 3).
            Если названия продуктов на английском, то сперва переведи их на русский, а затем исключи те, которые не являются едой (не возвращай мне их).
            Далее мне нужно, чтобы ты нашел сроки хранения для каждого из них: {input}.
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
        update_inventory_docs(resp["result"])

        return {"status": True, "message": "Инвентаризация обновлена"}
    except Exception as exc:
        logger.exception("update_inventory failed")
        return {"status": False, "error": str(exc)}


def update_inventory_docs(resp_result: str):
    try:
        data = json.loads(resp_result)

        excel_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.xlsx")

        if not os.path.exists(excel_path):
            df = pd.DataFrame(data)
            df.to_excel(excel_path, index=False)
        else:
            wb = load_workbook(excel_path)
            sheet = wb.active

            for item in data:
                sheet.append([
                    item.get("product", "Нет данных"),
                    item.get("count", "Нет данных"),
                    item.get("expiration_date", "Нет данных")
                ])

            wb.save(excel_path)

        logger.info("Excel файл '%s' обновлён.", excel_path)

        word_path = os.path.join(UPLOAD_DIR_DOCS, "inventory.docx")

        if not os.path.exists(word_path):
            doc = Document()
            doc.add_heading("Инвентаризация продуктов", level=1)

            table = doc.add_table(rows=1, cols=3)
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = "Название продукта"
            hdr_cells[1].text = "Количество"
            hdr_cells[2].text = "Дата окончания"
        else:
            doc = Document(word_path)
            table = doc.tables[0]

        for item in data:
            row_cells = table.add_row().cells
            row_cells[0].text = item.get("product", "Нет данных")
            row_cells[1].text = str(item.get("count", "Нет данных"))
            row_cells[2].text = item.get("expiration_date", "Нет данных")

        doc.save(word_path)
        logger.info("Word файл '%s' обновлён.", word_path)

    except json.JSONDecodeError:
        logger.exception("Ошибка: LLM вернул невалидный JSON")
        logger.error("Raw response: %s", resp_result)

        return {"status": False, "error": "LLM вернул невалидный JSON"}

    return {"status": True}
