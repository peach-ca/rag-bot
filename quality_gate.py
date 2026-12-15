import json
import sys
from statistics import mean

MIN_ACCURACY = 0.95
MAX_LATENCY = 3000

files = sys.argv[1:]

if len(files) != 3 or len(set(files)) != 3:
    sys.exit("異なる評価ファイルを3つ指定してください")

accuracies = []
latencies = []
models = set()

for file in files:
    with open(file, encoding="utf-8") as f:
        data = json.load(f)

    models.add(data["model"])
    accuracies.append(data["accuracy"])
    latencies.append(data["avg_latency_ms"])

if len(models) != 1:
    sys.exit("異なるモデルが混ざっています")

accuracy = mean(accuracies)
latency = mean(latencies)

print("モデル:", data["model"])
print(f"平均合格率: {accuracy:.2%}")
print(f"平均応答時間: {latency / 1000:.3f}秒")

if accuracy >= MIN_ACCURACY and latency <= MAX_LATENCY:
    print("✅ PASS")
    sys.exit(0)
else:
    print("❌ FAIL")
    sys.exit(1)