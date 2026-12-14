from fastapi import FastAPI
from pydantic import BaseModel
from rag import answer, CHAT_MODEL
from contextlib import asynccontextmanager
import database
import time


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield


app = FastAPI(title="Minamo QA Bot", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str


@app.post("/ask")
def ask(req: AskRequest):
    start = time.perf_counter()

    try:
        result = answer(req.question)

    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)

        database.save_log(
            model=CHAT_MODEL,
            question=req.question,
            answer=None,
            latency_ms=latency_ms,
            status="error",
            error_message=str(e)
        )

        raise

    latency_ms = int((time.perf_counter() - start) * 1000)

    database.save_log(
        model=result["model"],
        question=req.question,
        answer=result["answer"],
        latency_ms=latency_ms,
        status="success"
    )

    return result