# ADR: spec.md の無い spec のディレクトリは、CLI の入口で既定で断る

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-goal-block-continue

## Context
R2 の評価で、spec.md が作業ツリーに無い blocked の子に打つサブコマンドが traceback で落ちる指摘が 3 巡続いた（1 巡目 status、2 巡目 resume・approve、3 巡目 overnight.py の report・notify・ready・agent）。行き詰まりを生んだ前提は「spec.md を読むサブコマンドを 1 つずつ挙げて塞ぐ」ことで、挙げ漏れが巡ごとに 1 つずつ見つかった。2 巡目の入口の判定は `Path.is_file` を try の外で呼び、python 3.12・3.13 では権限の無いディレクトリで PermissionError の traceback になった。

## 選択肢
1. 共通の判定（state.json があり spec.md が無い）を 1 つの関数にし、autopilot.py と overnight.py の main で、dir を受け取るサブコマンドを既定で断る。spec.md 無しで動くと確かめたもの（autopilot.py の status・goal）だけを許す。判定は `os.path.isfile` で、権限の無いディレクトリでも例外を投げない
2. spec.md を読む 1 か所ごとに FileNotFoundError を捕まえ、main で 1 行にする（読む場所が散らばり、state.json を書いた後に読む経路では状態が半端に残る）
3. 今の NEEDS_SPEC の一覧に overnight.py の分を足し続ける（挙げ漏れの前提が残る）

## Decision
1 を選ぶ。断る側を既定にすれば、新しいサブコマンドを足しても挙げ漏れが起きない。許す一覧は spec.md 無しで動くことをテストで確かめたものだけで、短い。状態を変える前に断るので、state.json は変わらない。

- 直し方: 設計を変える
- 退けた: 要らなくする（ブランチを切り替えた後も blocked の子の spec のディレクトリは作業ツリーに残り、main・SessionStart・人がそこへコマンドを打ちうる。入口を無くせない）
- 退けた: 入力の約束を変える（spec.md を作業ツリーに残す約束は、作り方の ADR〔2026-12-04-goal-block-continue〕で退けた。spec.md を追う repo では切り替えで消える）
- 価値観で退けた: 2（読む場所ごとの継ぎ足しで、挙げ漏れの前提が残る。KISS）
- 価値観で退けた: 3（同じ形の修正を続ける）

## Consequences
spec.md の無い spec のディレクトリには、autopilot.py の status・goal のほかは、どのサブコマンドも 1 行の ERROR で断る。overnight.py・light.py・lineup.py の hold も同じ（hold は spec のディレクトリを 1 つ受け取り、spec.md の無いディレクトリを 1 行で断る）。lineup.py の next は spec のディレクトリを受け取らないので断らず、spec.md の無い子を前の巡のまま扱う。権限の無い spec のディレクトリ（chmod 0）は、4 つの CLI とも権限の 1 行で終える。
