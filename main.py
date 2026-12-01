import os 
from openai import OpenAI
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field , ValidationError
from dotenv import load_dotenv

class MovieTicket(BaseModel):
    model_config = ConfigDict(extra='forbid')
    
    film : Literal['space', 'ocean', 'forest']
    format : Literal['2d', '3d']
    session : Literal['morning', 'day', 'evening']
    quantity : int = Field(ge=1, le= 6)


load_dotenv()

api_key = os.environ["LLM_API_KEY"]
base_url = os.environ["LLM_BASE_URL"]
model_name = os.environ["LLM_MODEL"]

client = OpenAI(
api_key = api_key,
base_url = base_url,
)

'''
Зачем в этой работе нужен .env? Чтобы не передавать api_key в файле Python т.к это секретная информация
Чем LLM_BASE_URL отличается от LLM_MODEL? Base Url - это адрес, по которому находится сервер, а Model - это модель, которая находится на сервере
Почему API-ключ нельзя прикладывать к сдаче? как я сказал в 1 пункте это секретная информация, которую нельзя передавать никому
'''

instructions = "Ответь по-русски ровно одним коротким предложением"
user_input = "Что такое словарь в Python?"

response = client.responses.create(
model=model_name,
instructions=instructions,
input=user_input,
)

answer = response.output_text
print(answer)
'''
Что задаёт параметр instructions? Он задаёт начальные инструкции для модели, которые, в основном, не меняются от запроса к запросу
Что передаёт параметр input? Он передаёт сам запрос пользователя к LLM 
Какой метод отправляет запрос? Отправляет запрос метод responses.create()
В каком поле находится готовый текст? Текст находится в поле response.output__text
'''

import json
from pathlib import Path
output_dir = Path("output")
output_dir.mkdir(exist_ok=True)
response_path = output_dir / "api_response.json"
saved_response = {
    "text": response.output_text,
    "response": response.model_dump(mode="json"),
}
with open(response_path, "w", encoding="utf-8") as file:
    json.dump(
        saved_response,
        file,
        ensure_ascii=False,
        indent=2,
)
