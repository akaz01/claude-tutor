"""여러 캔버스 출력 폴더를 저장용 한 폴더로 합친다(지문 하나의 수업·변형·동형을 한 세트로 저장할 때).

    python scripts/common/merge_canvas.py <합칠 곳> <폴더>:<세트 차례 더할 값> ...
    예: python scripts/common/merge_canvas.py <묶음>/저장용 <묶음>/수업:0 <묶음>/변형:0 <묶음>/동형:0
파일 이름 앞에 폴더 차례를 붙여 겹치지 않게 하고, 문서 목록(docs)과 쪽 정보(boards)를 합친다(11-26 scratchpad에서 옮김)."""
import json
import shutil
import sys
from pathlib import Path

out = Path(sys.argv[1]) / "project"
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
boards, docs, order = {}, [], []
for k, arg in enumerate(sys.argv[2:]):
    src, shift = arg.rsplit(":", 1)
    proj = Path(src) / "project"
    canvas = json.loads((proj / "canvas.json").read_text(encoding="utf-8"))
    rename = {f: f"M{k}_{f}" for f in canvas["boards"]}
    for old, new in rename.items():
        shutil.copy2(proj / old, out / new)
        boards[new] = canvas["boards"][old]
        order.append(new)
    docs += [{**d, "set": d["set"] + int(shift), "files": [rename[f] for f in d["files"]]} for d in canvas["docs"]]
    print(src, len(rename), "쪽,", [d["name"] for d in canvas["docs"]])
(out / "canvas.json").write_text(json.dumps({"v": 3, "title": "합친 저장", "boards": boards, "order": order, "docs": docs, "pages": []}, ensure_ascii=False, indent=1), encoding="utf-8")
print("문서", len(docs), "개")
