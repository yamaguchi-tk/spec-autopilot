# ADR: 軽量フローの入口の形の判定を 1 つの関数にし、block の後の相談役の承認し直しでも当てる

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-light-reapprove-shape

## Context
軽量フローの入口（`scripts/light.py` の cmd_approve と m_errors）は、大きさが S か M であることと、M なら `- QA の書き込み先:` が空で「## 前提」に `  - 未確認:` が無いことを求める。block の後の相談役の承認し直し（`scripts/autopilot.py` の cmd_approve の `--by-advisor`）は、この形を当て直さない。そのため、block した軽量フローの spec を L に広げても、相談役 2 本の記録だけで `light` の印を付けたまま building に戻る（Issue #181。手元の再現で rc=0・`phase=building`・`light=True`）。

## 選択肢
1. 入口の形の判定を `scripts/light_rules.py` の 1 つの関数に出し、入口と、`light` の印のある spec の `--by-advisor` の承認し直しの両方で呼ぶ: 判定が 1 か所になり、入口と承認し直しの食い違いが無くなる。変えるのは 4 ファイル（手順書の commands/autopilot.md を含む）
2. 軽量フローの spec は `--by-advisor` で承認し直せないことにする: 単純になるが、文言の直しだけの block でも人の返事が要る
3. 承認し直しで `light` の印を外す: 印を外すと保護 path の判定も外れ、人が見ていない spec が合意ありの run として進む

## Decision
1 を選ぶ。Issue #181 の期待（入口と承認し直しで判定の関数を 1 つ共有する）どおりで、軽量フローの spec を block の後に相談役で承認し直せる今の機能（`scripts/light.py` の docstring）を残せる。判定を当てるのは `--by-advisor` の承認し直しだけにし、人の発言での承認は今のままにする（Issue は「通らなければ人の返事を求める」としている）。

- 直し方: 設計を変える
- 退けた: 要らなくする（spec の目的は、文言を直しただけの block を今までどおり相談役で承認し直せることを含む。承認し直しを無くすと、その目的に届かない）
- 退けた: 入力の約束を変える（承認し直しで light の印を外すと保護 path の判定まで外れ、人が見ていない spec が合意ありの run として進む）
- 価値観で退けた: 承認し直し専用の判定を autopilot.py に書き足す（DRY。入口と同じ判定を 2 か所に持つと、片方だけ直す食い違いがまた起きる）

## Consequences
- block した軽量フローの spec を L に広げる、M に未確認の前提や QA の書き込み先を足すと、相談役では承認し直せず、人の返事が要る
- 人の発言で承認し直したときは、今までどおり `light` の印は残る（この spec では変えない）
