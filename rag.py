import os, time
import chromadb, ollama

EMBED_MODEL = "bge-m3"
CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen2.5:3b")
TOP_K = 3

PROMPT_V2 = """あなたは株式会社ミナモラボの社内ヘルプデスクです。

以下のルールを守って回答してください。
- 社内資料だけを根拠にしてください。
- 質問の対象となる項目を正確に特定してください。
- 類似する別の制度や項目と混同しないでください。
- 数値や時間は、該当する項目から正確に引用してください。
- 質問された内容だけを日本語で簡潔に答えてください。
- 資料に答えがない場合は「資料には記載がありません」と答えてください。

# 社内資料
{context}

# 質問
{question}"""

PROMPT = PROMPT_V2



col = chromadb.PersistentClient(path="chroma_db").get_collection("minamo")

def answer(question: str) -> dict:
    start = time.time()
    q_emb = ollama.embed(model=EMBED_MODEL, input=question)["embeddings"][0]
    res = col.query(query_embeddings=[q_emb], n_results=TOP_K)
    contexts = res["documents"][0]
    sources = [m["source"] for m in res["metadatas"][0]]

    context_text = "\n\n".join(f"[{s}]\n{c}" for s, c in zip(sources, contexts))
    prompt = PROMPT.format(context=context_text, question=question)
    out = ollama.chat(model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}])

    return {
    "answer": out["message"]["content"],
    "sources": sources,
    "contexts": contexts,
    "distances": res["distances"][0],
    "model": CHAT_MODEL,
    "latency_ms": int((time.time() - start) * 1000),
    }
