# ADR: state.json に自由文と証拠のパスを書く入口で、lineup の masked を共通に通す

- 日付: 2026-12-02
- 状態: Accepted
- spec: docs/specs/2026-12-02-mask-state-paths

## Context
state.json は、利用する repo では git が追ったままなら commit されうる。lineup.py の block・wait は理由の文を `masked` で伏せて書くが、`CLI block`（autopilot.py）と `overnight.py qa`・`rolled-back` は、渡された自由文と証拠のパスを伏せずに書く（#250）。masked は lineup.py にあり、autopilot.py・overnight.py から使うと import の向きが上の層に向く。

## 選択肢
1. masked を下の層の stages.py に移し、block・wait・fail・qa・rolled-back・park・merged --rollback の入口で通す。重複の判定も伏せた値で比べる
2. state.save_state で、state のすべての文字列を伏せる: 書く欄を選ばずに済むが、dispatch の base など伏せてはいけない値や、比べる側の値まで変わり、影響が state を読む全部の部品に広がる
3. qa・rolled-back の証拠を repo の root からの相対パスで書く: ホームの下や repo の外の証拠は相対にできず、block の自由文には使えないので、伏せ方が 2 通りになる
- 価値観で退けた: 渡す側（main・agent）に、パスを書かないよう手順で頼む（機械で守れず、同じ漏れが残る）

## Decision
1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（state.json を commit されなくすれば漏れないが、利用する repo の index を init が黙って変えない決定〔docs/adr/2026-12-01-ignore-run-records.md の選択肢 3〕と当たる）
- 退けた: 入力の約束を変える（--evidence に相対パスだけを受けると、既存の手順と自動化の呼び出しを全部変えることになり、block の自由文の漏れは残る）
- 退けた: 設計を変える（選択肢 2。伏せる欄を選ばない形は、比べる側の値まで変えて影響が広い）

## Consequences
- これらの入口が書く自由文と証拠のパスは、repo の root・git の dir・ホームの下なら伏せられる。repo の外の /tmp などのパスは残る
- 前から state.json にある値は書き直さない。前の版で書いた伏せていない evidence と同じファイルを渡すと、重複の判定が真にならず、もう 1 行足される
