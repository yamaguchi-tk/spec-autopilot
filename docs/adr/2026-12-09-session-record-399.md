# ADR: セッションの記録の読めない形は読む源で ValueError に包み、受けない読み手は 1 行で断る

- 日付: 2026-12-09
- 状態: Accepted
- spec: docs/specs/2026-12-09-session-record-399

## Context
セッションの記録 `sessions/<id>.json` が深い入れ子の JSON（RecursionError）や並びでない JSON（ValueError）のとき、`lineup.py next` と `autopilot.py approve --queue` は traceback で落ちる（Issue #399）。Issue の案は session.recorded_specs で #389 の load_state と同じく包むことだが、包むだけでは、ValueError も受けない読み手（lineup.specs・ahead_minutes・dependency_dirs）は traceback のまま残る。包むと、Stop hook が出す型名が ValueError に変わる。

## 選択肢
1. recorded_specs で包み、ValueError を受けない読み手は 1 行の ERROR で断る。記録を読んで断る関数を session.py に置く: 包み方が源の 1 か所になり、断り方は state.read_specs の refuse と同じ形になる
2. 読み手ごとに try/except を足す（源では包まない）: RecursionError と ValueError を読み手ごとに受け、受け口が 6 か所に散る
3. 読めない記録を空として扱う（recorded_specs が [] を返す）: traceback は消えるが、Stop hook が自走中の spec を見失って止めなくなる（fail-open）

## Decision
1 を選ぶ。R1〜R4 はどれも「traceback で落ちず、読めないときの今の扱い・1 行の断り」を求めるので、源で包んで受け口をそろえるのが要件に直に当たる。session.py は下の層で scripts からは stages だけを import するので、断る関数も型名の取り出しも session.py の中で書く（state を import しない）。

- 直し方: 設計を変える
- 退けた: 要らなくする（記録は Stop hook と行列が頼る唯一の記録で、読まずに済ませられない）
- 退けた: 入力の約束を変える（記録の形を約束しても、途中で切れた書き込みや手で壊した記録は防げず、読む側で受ける必要がある）
- 価値観で退けた: 2（DRY。#389 で読む源で包むと決めた形と食い違い、次の読み手でまた漏れる）
- 価値観で退けた: 3（読めない記録で Stop hook が止めなくなる。行列は読めないときに止まる側に倒すと #375・#389 で決めた）

## Consequences
- recorded_specs は、読めない形を全部 OSError か ValueError で上げる。ValueError を受ける今の受け口（record_spec・release・running_other・見回り役）は変えずに受かる
- next・approve --queue・lint --queue は、記録が読めないとき 1 行の ERROR で断る
- Stop hook と release の NOTE は、包む前の元の型名を出す
- autopilot.py の行数は増やさない（呼び出しを替えるだけ）
