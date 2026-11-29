# 承認の起点を中身のハッシュだけで決め、門のコードを軽量フローの保護 path に載せる

- ADR: docs/adr/2026-11-29-approval-hash-origin.md

## 目的
人の発言:「毎回OKが必要になっているのも修正して 実装速度が落ちるだけ」「草案を作って」「OK」（目的の spec 2026-11-29-approval-by-content の承認）。親の R1〜R3・R11 を受け持つ。

観測: git switch・merge --ff-only で spec.md の mtime だけが変わると、中身が lint の記録と同じでも `approve --queue` が「承認の起点の後に人の発言が記録されていない」で断り、人に OK を求め直した。

できあがったら、中身の変わらない spec に OK を求め直さない。あわせて、後の子で軽量フローが M を受ける前に、承認の門のコードに触れる軽量フローの run を止める設定を入れる。

## 要件
- R1: 人に示す前に lint が通した spec.md の中身（先頭の `- ADR:` 行の連番の桁を除く）と今の中身が同じとき、checkout・merge で mtime だけが変わっていても、lint の後の人の発言で `approve` が通る。
- R2: 今の spec.md の中身が最後に lint が通した中身と違うとき（連番の外を 1 文字でも変えた、lint(A)→lint(B) の後に A に戻した）、spec.md の最後の変更の後に人の発言が無ければ `approve` は断る。
- R3: 前の版の lint が残した記録を持つ spec でも、R1・R2 と同じく決まる（入れた直後に、承認待ちの spec で OK を求め直さない）。
- R4: この repo の `.spec-autopilot/protected-paths` に承認の門のコード（plugins/spec-autopilot の scripts の autopilot.py・consent.py・advisor_approval.py・goal.py・ladder.py・light.py・light_rules.py、hooks、相談役・検証役の agent の定義〔agents の fable-advisor*・opus-advisor・advice-checker*〕）を載せ、その設定を起点の commit に持つ repo で軽量フローの spec がそれらに触れたとき、`CLI check` が止める。

## 非目標
- 軽量フローで M を受けること（後の子が扱う）
- lint を通さずに見せた中身 B に人の OK をもらい、lint が通した A に戻した spec を止めること（B の 3 の手順に反する場合。前の spec の非目標の A' と同じ扱いにする）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/consent.py（全体）
  - メモ: 1-15 の説明、59 の valid、65 の origin、110 の record
- 変える: plugins/spec-autopilot/tests/test_consent.py（全体）
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
  - メモ: R4 のテストを足す
- 新規: .spec-autopilot/protected-paths
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:862
  - メモ: lint の CLI の後の consent.record
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:946
  - メモ: approve が consent.origin を起点にする
- 手本: plugins/spec-autopilot/tests/test_light.py:137（起点の commit の設定で保護 path を足すテスト）
- 同じ入力: consent
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_goal_child.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 連番の外を変えたら人の発言を求め直す: plugins/spec-autopilot/tests/test_consent.py::test_approve_asks_for_a_new_reply_when_text_other_than_the_adr_number_changes
- lint(A)→lint(B) の後に A に戻すと断る: plugins/spec-autopilot/tests/test_consent.py::test_approve_refuses_going_back_to_the_first_linted_content_after_the_relinted_one_was_shown
- 壊れた記録は脇に残して門を開けない: plugins/spec-autopilot/tests/test_consent.py::test_a_broken_record_is_kept_aside_and_replaced_and_does_not_open_the_gate
- 目的の spec の子の承認: plugins/spec-autopilot/tests/test_goal_child.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: mtime だけの OK の求め直しは消える。人の OK の残りは初回の承認で、後の子の軽量フローの M で減らす
- 運用: 利用者は変わらず lint を通してから spec を示す。この repo で軽量フローを使う agent は、門のコードに触れたら check に止められ、合意ありで回す
- 普通のやり方: 承認の対象を中身のハッシュで決める（git も中身のハッシュで同じ版を見分け、mtime は checkout で変わる）
- 過去: 承認の起点を lint の記録で決めた spec は、lint を通さずに見せた B に OK をもらって A に戻す場合を守るために mtime を条件に入れ、連番だけ違う A' に戻す場合は守れないと非目標に書いた
  - メモ: docs/specs/2026-11-28-lint-origin/spec.md の非目標
- 前提: spec.md の中身が違う枝へ git switch して戻ると、中身は元のままで mtime だけが新しくなる
  - コマンド: `git switch x && git switch -` → spec.md の中身は同じで、st_mtime が 1795957614 から 1795957615 に進んだ
  - メモ: x は spec.md を変えて commit した枝。一時の repo で確かめた
- 前提: consent.origin は、ハッシュが同じでも mtime が記録と違い本文全体のハッシュが同じなら、spec.md の mtime を起点にする
  - path: plugins/spec-autopilot/scripts/consent.py:73（`mtime == rec["mtime"] or full_sha(text) != rec["full"]` の条件）
- 前提: consent の記録は lint の CLI が通ったときだけ書き、最後に lint を通した中身のハッシュ 1 つだけを持つので、lint(A)→lint(B)→A に戻すと記録 B と合わない
  - path: plugins/spec-autopilot/scripts/autopilot.py:862（lint の CLI の後の consent.record）、plugins/spec-autopilot/scripts/consent.py:101-110（同じハッシュでなければ上書きする）
- 前提: 記録の形の検査は 4 つの欄がちょうどそろうことを求めるので、欄を減らすなら検査も直す
  - path: plugins/spec-autopilot/scripts/consent.py:59-62（valid）
- 前提: full_sha と記録の mtime を読むのは consent.py の中だけ
  - コマンド: `git grep -n "full_sha" -- plugins` → consent.py の 46・73・110 だけ
- 前提: 保護 path の設定は、起点の commit の `.spec-autopilot/protected-paths` の 1 行 1 pattern で足せ、`/` を含む行は repo の root から当て、配下のファイルに当たる
  - path: plugins/spec-autopilot/scripts/light_rules.py:15（置き場）、plugins/spec-autopilot/scripts/light_rules.py:32-49（patterns）
- 前提: 軽量フローの check は、state.json の light と light_base があるときだけ保護 path を見る
  - path: plugins/spec-autopilot/scripts/light_rules.py:118-129（errors）
- 前提: この repo には `.spec-autopilot/protected-paths` が無い
  - コマンド: `ls .spec-autopilot` → 無い

## 作り方
この spec の ADR のとおり、consent.origin は、記録のハッシュが今の中身のハッシュと同じなら記録の時刻（spec.md の mtime より前のときだけ）を起点にし、違えば mtime を起点にする。record は sha256 と at だけを書き、valid は sha256 と at の形だけを見て、前の版が残した full・mtime の欄は読まずに受ける。保護 path の設定は、門のコードを root からの path で 1 行ずつ書く。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec を lint し、人の発言を記録し、spec.md の中身が違う枝へ switch して戻してから、手元の版の `autopilot.py approve` を打つ。テストも足す | approve が通り、phase が進む |
| R2 | 手元で実物 | 連番の外を 1 文字変えた spec と、lint(A)→lint(B)→A に戻した spec に approve を打つテスト | どちらも「人の発言が記録されていない」で断り、phase が discovery のまま |
| R3 | 手元で実物 | 前の版の 4 つの欄の記録を持つ state.json で、mtime だけ変えた spec に approve を打つテスト | 記録の後の人の発言で通る |
| R4 | 手元で実物 | 一時の git repo の起点の commit にこの repo の `.spec-autopilot/protected-paths` を写して軽量フローで承認し、consent.py と hooks の下のファイルと agents/advice-checker.md に触れて check を打つテスト | どれも check が保護 path で止める |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-11-29-approval-by-content
- 親の要件: R1、R2、R3、R11
- 想定する脅威: 事故（main が、中身の違う spec を人の OK も無いまま承認する。軽量フローの run が門のコードを緩める）。state.json の偽造は防がない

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
