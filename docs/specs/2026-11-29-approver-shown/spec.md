# 承認者が人か相談役かを、status と朝の報告に出す

- ADR: docs/adr/2026-11-29-approver-shown.md

## 目的
人の発言:「もっとスコープを広げて どの場合に確認を求める必要があるのかを整理して できるだけ自走する範囲を広げたい どうすれば広げられるかを検討して」「草案を作って」「OK」（目的の spec 2026-11-29-approval-by-content の承認）。親の R4 のうち「`CLI status` と朝の報告で人の承認と見分けられる」を受け持つ。

観測: 承認者は state.json の approved_by にだけ残り、`CLI status` と朝の報告（morning.report）は承認者を出さない。相談役が承認した run が増えると、人は朝に、どの run を自分が承認していないかを state.json を開かずには知れない。

できあがったら、人は status と朝の報告で、相談役が承認した run を見分けて、結果だけを見ればよい。

## 要件
- R1: `CLI status <dir>` を打ったとき、承認された spec（approved_by がある）なら、承認者の行を出し、相談役の承認（approved_by が相談役の印で始まる）なら行の頭で「相談役」、それ以外は「人」と分かる。
- R2: 朝の報告を出したとき、承認された spec なら、頭の行に承認者が人か相談役かを出す。
- R3: approved_by が無い spec（壁打ち中）では、status と朝の報告は今の出力のまま変わらない。

## 非目標
- 承認者の記録の形を変えること
- runs.jsonl に承認者の欄を足すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1074-1107（status）
- 変える: plugins/spec-autopilot/scripts/morning.py:47-55（_head_lines）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1003
  - メモ: done の後の朝の報告
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:57
  - メモ: overnight.py report の CLI
- 手本: plugins/spec-autopilot/scripts/advisor_approval.py:28（BY_PREFIX。相談役の印）
- 同じ入力: approved_by
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: status と朝の報告の出力を読むテスト。全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 朝の報告の頭の行と要件の行: plugins/spec-autopilot/tests/test_overnight.py
- status の出力: plugins/spec-autopilot/tests/test_autopilot.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: status と朝の報告で見分けられる。人が気づくかは、朝の報告を読むかによる
- 運用: 人は朝の報告か status を読む
- 普通のやり方: なし（この plugin に固有の報告）
- 過去: 相談役の承認は approved_by の頭に印を付けて残すと決め、表示は足していない
  - メモ: docs/adr/2026-11-26-advisor-reapproval.md
- 前提: 相談役の承認は approved_by を BY_PREFIX で始め、人の承認は返事の要約をそのまま書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:950（by を作る）、plugins/spec-autopilot/scripts/advisor_approval.py:28（BY_PREFIX）
- 前提: status と朝の報告の頭の行は approved_by を読まない
  - コマンド: `git grep -n "approved_by" -- plugins/spec-autopilot/scripts` → autopilot.py:922、building.py:38・49、lineup.py:126 だけ
- 前提: morning.py は advisor_approval を import していない下の層で、import できるのは deploy・ladder・transcript・stages・state だけ
  - path: plugins/spec-autopilot/scripts/morning.py:1-2（下の層の説明）

## 作り方
この spec の ADR のとおり、status と morning._head_lines が approved_by を読み、相談役の印の文字列で始まるかで「相談役」「人」を出す。morning.py は advisor_approval を import しない（層を上げない）ので、印は ladder か state の下の層に置くか、文字列の頭の語（「相談役（」）で見分ける。どちらにするかは実装で import の層のテストに合わせて決める。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で人の承認と `--by-advisor` の承認の spec を作り、`CLI status` を打つ | 人の承認は「人」、相談役の承認は「相談役」と出る |
| R2 | 手元で実物 | 同じ 2 本で `overnight.py report` を打つ | 頭の行に人か相談役かが出る |
| R3 | 手元で実物 | 壁打ち中の spec で status と report を打ち、変える前と出力を比べる | 出力が同じ |

- 目的の確かめ: R2

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-11-29-approval-by-content
- 親の要件: R4

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件を満たす方法が無いと分かったとき（park に積む。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
