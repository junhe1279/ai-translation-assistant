import json
import os
import re
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1)


class TranslationResult(BaseModel):
    translation: str
    keywords: List[str]


app = FastAPI(title="AI Translation Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_chain = None


def _build_chain():
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is not set")

    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    llm = ChatOpenAI(
        api_key=api_key,
        base_url=base_url,
        model=model_name,
        temperature=0.2,
    )

    parser = PydanticOutputParser(pydantic_object=TranslationResult)
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a translation assistant. Translate the user's Chinese text "
                "into natural English and extract exactly 3 concise English keywords. "
                "Return only a JSON object that matches the schema.\n{format_instructions}",
            ),
            ("human", "{text}"),
        ]
    )

    return prompt.partial(format_instructions=parser.get_format_instructions()) | llm | parser


def _get_chain():
    global _chain
    if _chain is None:
        _chain = _build_chain()
    return _chain


def _normalize_result(result: TranslationResult) -> TranslationResult:
    keywords = []
    seen = set()
    for keyword in result.keywords:
        cleaned = keyword.strip()
        if not cleaned or cleaned.lower() in seen:
            continue
        seen.add(cleaned.lower())
        keywords.append(cleaned)
        if len(keywords) >= 3:
            break
    return TranslationResult(translation=result.translation.strip(), keywords=keywords)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/translate", response_model=TranslationResult)
def translate(request: TranslateRequest):
    try:
        chain = _get_chain()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    try:
        result = chain.invoke({"text": request.text})
    except OutputParserException as exc:
        raw_output = getattr(exc, "llm_output", "") or str(exc)
        match = re.search(r"\{.*\}", raw_output, re.S)
        if not match:
            raise HTTPException(
                status_code=500,
                detail="Model returned output that could not be parsed.",
            ) from exc
        try:
            parsed = json.loads(match.group(0))
            result = TranslationResult(**parsed)
        except (json.JSONDecodeError, TypeError, ValueError) as parse_exc:
            raise HTTPException(
                status_code=500,
                detail="Model returned output that could not be parsed.",
            ) from parse_exc

    return _normalize_result(result)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
