# ADR: 軽量フローの spec の相談役による承認し直しに、入口と同じ大きさの判定を 1 つの関数で当てる

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-light-reapproval-gate

## Context
軽量フローの入口（light.py approve）は、大きさが S か M で、M なら QA の書き込み先が空で未確認の前提が無い spec だけを受ける。block の後の相談役による承認し直し（autopilot.py approve --by-advisor）は、phase と自走の範囲のハッシュだけを見るので、L に広げた軽量フローの spec も、light の印を付けたまま building に戻す（Issue 181）。lint は blocked の spec を L で止めない。

## 選択肢
1. 大きさと M の 2 行の判定を light_rules.py の関数に出し、入口と、light の spec の `--by-advisor` の承認し直しが同じ関数を呼ぶ
2. 承認し直しで light の印を外し、合意ありの run として扱う: 印を外すと保護 path の判定も外れる。相談役だけで、人の見ていない spec の保護 path の判定を外すことになり、守りが弱くなる
3. light の spec は `--by-advisor` で承認し直せないことにする: S のままの承認し直しは今も通しており（tests/test_light.py:113、docs/adr/2026-11-29-light-advisor-m.md）、人の返事が毎回要るようになる
- 価値観で退けた: autopilot.py に入口と同じ判定を書き写す（判定が 2 か所になり、片方だけ古くなる形がこの Issue の原因。DRY）

## Decision
1 を選ぶ。light_rules.py は stages・deploy だけに依る下の層で、autopilot.py も light.py も import しているので、輪を増やさない。人の返事の承認し直しには当てない（人が見ている）。

- 直し方: 設計を変える
- 退けた: 要らなくする（既存の lint は blocked の spec を L で止めず〔autopilot.py:480・601〕、check も大きさを見ないので、承認し直しの門に足さなければ目的に届かない。門そのものは夜の間の自走に要るので消せない）
- 退けた: 入力の約束を変える（block の後に spec の大きさを変える直しは、人の指示でも起きうる。禁じられない）

## Issue 180 の文言
相談役の承認し直しの対象は、判定のとおり「承認を記録した spec（人の承認の無い軽量フローの spec を含む）の block の後」と書く。段の上げの持ち越しは references/dead-end.md:5 の決めのまま変えない。

## Consequences
- 相談役だけで承認し直せる軽量フローの spec は、入口で受けた形に限られる
- 外れた spec は blocked のまま残り、main は人に 1 通で示す
