from agents.tools import general_chat_tool, inventory_chat_tool, generate_image_tool, general_voice_chat_tool, \
    inventory_voice_chat_tool
from langchain_gigachat.chat_models import GigaChat
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate


giga = GigaChat(
    credentials="MDE5OWE1MDMtYzRmYy03NjJlLTk4ZjctMjg3ZGYwYWQzY2YyOjc1MDFhNGRkLTJmNjEtNDA0NC05ZmM2LWQ5ZmZlNjgwMmMxMw==",
    verify_ssl_certs=False
)

text_agent_tools = [
    general_chat_tool,
    inventory_chat_tool,
    generate_image_tool,
]

voice_agent_tools = [
    general_voice_chat_tool,
    inventory_voice_chat_tool,
]

text_agent_prompt = ChatPromptTemplate.from_messages([
    ("system", "Ты - роутер-агент. Твоя задача – классифицировать запрос пользователей по одному из следующих иструментов:\n- generate_image_tool\n- inventory_chat_tool\n- general_chat_tool\nОтвет должен содержать только название выбранного метода.\n## Инструкция по выполнению задания\n1. Внимательно изучи обращение.\n2. Проанализируй содержание обращения и выбери наиболее подходящий инструмент.\n3. Если обращение относится одновременно к нескольким инструментам, выбирай тот, который лучше всего подойдет для ответа.\n4. Ответ пишется без лишних слов и знаков препинания после названия инструмента.\n\n## Пример правильного подхода\nuser: \"Нарисуй дракона\"\nИнструмент: generate_image_tool\n\nuser: \"Когда жил пушкин ?\"\nassistant: general_chat_tool\n\nuser: \"Какие у меня остались продукты\"\nassistant: inventory_chat_tool\n\n## Формат ответа\nНазвание подходящего инструмента без дополнительных символов и пунктуации.\n\n## Примечание\nЕсли обращение содержит вопросы из нескольких областей, приоритет отдавай той теме, которая преобладает в обращении."),
    ("human", "Вот запрос пользователя: {input}"),
    ("placeholder", "{agent_scratchpad}"),
])

voice_agent_prompt = ChatPromptTemplate.from_messages([
    ("system", "Ты - роутер-агент. Твоя задача – классифицировать запрос пользователей по одному из следующих иструментов:\n- general_voice_chat_tool\n- inventory_voice_chat_tool\nОтвет должен содержать только название выбранного метода.\n## Инструкция по выполнению задания\n1. Внимательно изучи обращение.\n2. Проанализируй содержание обращения и выбери наиболее подходящий инструмент.\n3. Если обращение относится одновременно к нескольким инструментам, выбирай тот, который лучше всего подойдет для ответа.\n4. Ответ пишется без лишних слов и знаков препинания после названия инструмента.\n\n## Пример правильного подхода\nuser: \"Когда жил пушкин ?\"\nassistant: general_voice_chat_tool\n\nuser: \"Какие у меня остались продукты\"\nassistant: inventory_voice_chat_tool\n\n## Формат ответа\nНазвание подходящего инструмента без дополнительных символов и пунктуации.\n\n## Примечание\nЕсли обращение содержит вопросы из нескольких областей, приоритет отдавай той теме, которая преобладает в обращении."),
    ("human", "Вот запрос пользователя: {input}"),
    ("placeholder", "{agent_scratchpad}"),
])

text_agent = create_tool_calling_agent(giga, text_agent_tools, text_agent_prompt)

voice_agent = create_tool_calling_agent(giga, voice_agent_tools, voice_agent_prompt)

text_agent_executor = AgentExecutor(agent=text_agent, tools=text_agent_tools, verbose=True, return_intermediate_steps=True)

voice_agent_executor = AgentExecutor(agent=voice_agent, tools=voice_agent_tools, verbose=True, return_intermediate_steps=True)
