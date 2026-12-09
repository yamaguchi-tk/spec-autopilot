# ADR: JSON を読む源で、深い入れ子の RecursionError を ValueError に包む

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-json-recursion-410

## Context
深い入れ子の JSON（`'[' * 200000` など）を json.loads に渡すと、Python の版と深さによって RecursionError が上がる。scripts・hooks で json.loads を囲む try のうち、RecursionError（か Exception）を受けないものが 19 か所ある（Issue #410。今の main を ast で数えた）。どれも、読めない記録を「空・None・飛ばす」で扱うつもりで ValueError を受けているが、RecursionError はすり抜ける（watch の見回りはそのセッションを見回らず、done の記録は ERROR で行を残さず、ほかは関数の外へ RecursionError が出る）。#389（state.load_state）・#399（session.recorded_specs）・#407（goal.recorded_goals）は、読む源で元の型名を書いた ValueError に包んで 1 か所ずつ直した。変えるファイルが 10 を超えるので、ファイルの塊ごとに 3 本の spec に分け、この spec はその 1 本目にする。

## 選択肢
1. stages.py（scripts の一番下の層。runlog・state・session が import してよい唯一の scripts のモジュール。tests/test_import_layers.py が守らせる）に「JSON の文字列を読み、ValueError でない例外を元の型名を書いた ValueError に包む」関数（stages.loads）を 1 つ置き、load_state と読み手の json.loads をそれに替える: 読み手の今の `except ValueError` がそのまま受ける。次の読み手も同じ関数で読めば漏れない
2. 19 か所の受け口にそれぞれ RecursionError を足す: 変える行は少ないが、次の読み手でまた漏れる

## Decision
1 を選ぶ。R1〜R3 は、深い入れ子の JSON を今の壊れた JSON と同じ扱いにすることを求め、R4・R5 は壊れた JSON と object の扱いと、load_state の文を変えないことを求める。読む源で ValueError に包めば、読み手の受け口を変えずに満たせる。

- 直し方: 入力の約束を変える
- 入力の約束: JSON の文字列は stages.loads で読み、読めない形は ValueError で上げる（深い入れ子の RecursionError などは、元の型名を書いた ValueError に包む）
- 退けた: 要らなくする（json.loads をそのまま使うと、深い入れ子の記録 1 つで、読めない記録を飛ばすつもりの読み手が traceback で止まる。Python の再帰の上限を上げても、深さを足せばまた上がる）
- 価値観で退けた: 2（DRY。同じ受け口の足しが読み手の数だけ増え、次の読み手で漏れる）

## Consequences
- 1 本目で、transcript.py・runlog.py・watch.py の 6 か所が、深い入れ子の JSON を壊れた JSON と同じ扱いにする
- 2 本目（autopilot.py・said.py・overnight.py・advisor_approval.py・preflight.py）と 3 本目（deploy.py・hooks/stop.py）は、この spec のマージの後に同じ関数で直す。Issue #410 は 3 本目のマージの後に閉じる
