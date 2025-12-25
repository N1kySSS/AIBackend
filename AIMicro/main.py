from fastapi import FastAPI, HTTPException
from langchain.agents.output_parsers.tools import ToolAgentAction
from agents.agentExecutor import text_agent_executor, voice_agent_executor

app = FastAPI()


@app.get("/agent/chat")
async def get_agent_result(query: str):
    global tool_name

    try:
        result = text_agent_executor.invoke({"input": query})

        for action, output in result["intermediate_steps"]:
            if isinstance(action, ToolAgentAction):
                tool_name = action.tool

        if not tool_name:
            raise HTTPException(status_code=500, detail="Не удалось определить инструмент")

        return {"status": True, "tool": tool_name}

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/agent/voice")
async def get_voice_agent_result(query: str):
    global tool_name

    try:
        result = voice_agent_executor.invoke({"input": query})

        for action, output in result["intermediate_steps"]:
            if isinstance(action, ToolAgentAction):
                tool_name = action.tool


        if not tool_name:
            raise HTTPException(status_code=500, detail="Не удалось определить инструмент")

        return {"status": True, "tool": tool_name}

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
