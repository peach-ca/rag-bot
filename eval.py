import json, os, time, unicodedata
from rag import answer, CHAT_MODEL

def norm(s):
    # 全角・半角やカンマの違いをそろえる（"１３，０００" と "13000" を同じとみなす）
    s = unicodedata.normalize("NFKC", s)
    return s.replace(",", "").replace(" ", "")

cases = [json.loads(l) for l in open("eval.jsonl", encoding="utf-8") if l.strip()]
# ウォームアップ（評価対象外）
print(f"モデル: {CHAT_MODEL}")
print("ウォームアップ中...")
answer("こんにちは")
print("ウォームアップ完了")
results, passed = [], 0
for c in cases:
    r = answer(c["question"])

    # 必須キーワードがすべて含まれているか
    include_ok = all(
        norm(k) in norm(r["answer"])
        for k in c["must_include"]
    )

    # 禁止キーワードが含まれていないか
    exclude_ok = all(
        norm(k) not in norm(r["answer"])
        for k in c.get("must_not_include", [])
    )

    ok = include_ok and exclude_ok
    passed += ok
    results.append({**c, **r, "pass": ok})
    mark = "✅" if ok else "❌"
    print(f'{mark} {c["id"]} {c["question"]}\n   → {r["answer"][:60].replace(chr(10), " ")}')

acc = passed / len(cases)
avg = sum(r["latency_ms"] for r in results) / len(results)
print(f"\n正答率: {passed}/{len(cases)} ({acc:.0%})  平均レイテンシ: {avg/1000:.1f}秒  モデル: {CHAT_MODEL}")

os.makedirs("results", exist_ok=True)
fname = f'results/{time.strftime("%Y%m%d-%H%M%S")}_{CHAT_MODEL.replace(":", "-")}.json'
with open(fname, "w", encoding="utf-8") as f:
    json.dump({"model": CHAT_MODEL, "accuracy": acc, "avg_latency_ms": avg, "results": results}, f, ensure_ascii=False, indent=2)
print(f"結果を {fname} に保存しました")
