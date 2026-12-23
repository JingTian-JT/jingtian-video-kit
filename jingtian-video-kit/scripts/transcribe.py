import sys, json
from faster_whisper import WhisperModel

source, model, output = sys.argv[1:]
engine = WhisperModel(model, device="cpu", compute_type="int8", local_files_only=True)
segments, info = engine.transcribe(source, language="zh", word_timestamps=True)
rows = [{"start":s.start,"end":s.end,"text":s.text,
         "words":[[w.start,w.end,w.word] for w in s.words or []]} for s in segments]
with open(output, "x", encoding="utf8") as f:
    json.dump({"duration":info.duration,"segments":rows}, f, ensure_ascii=False)
