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
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:99
  - メモ: 子の承認の起点の説明（呼ぶのは autopilot.py）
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
  - コマンド: `git grep -n "full_sha" -- plugins` → consent.py の中と test_consent.py だけ
- 前提: 保護 path の設定は、起点の commit の `.spec-autopilot/protected-paths` の 1 行 1 pattern で足せ、`/` を含む行は repo の root から当て、配下のファイルに当たる
  - path: plugins/spec-autopilot/scripts/light_rules.py:15（置き場）、plugins/spec-autopilot/scripts/light_rules.py:32-49（patterns）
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

## 自走の範囲` が repo の既定のままで、取り消しにくい操作を含まないときだけとする。
- R10: commands/autopilot.md の L は、M の道（照合役 → fable-advisor → advice-checker → `light.py approve`。通らなければ B の 4 で人に示す）と R5 の止まる条件を書き、B の 3 の「4 つの場面」を 5 つに直し、block の後の承認し直しの節から「軽量フローの spec は飛ばす」を外す。plugins/spec-autopilot/README.md の軽量フローの節も、M を相談役 2 段で受けることを書く。
- R11: この repo の `.spec-autopilot/protected-paths` に承認の門のコード（plugins/spec-autopilot の scripts の autopilot.py・consent.py・advisor_approval.py・goal.py・ladder.py・light.py・light_rules.py、hooks、相談役・検証役の agent の定義〔agents の fable-advisor*・opus-advisor・advice-checker*〕）を載せ、その後に init した軽量フローの spec がそれらに触れたとき、`CLI check` が止める。

## 非目標
- 合意ありの初回の承認（discovery・queued）を相談役で通すこと（軽量フローの M で受ける）
- 承認の後に中身を直した spec を、block を経ずに相談役で承認し直すこと（人の OK の回数は減らない）
- 依る spec が block のとき後の spec を待ちにすること、子ごとに worktree を分けること
- 大きさ L を軽量フローで受けること
- 保護 path を承認の時点で新しく作るファイルに当てること（今どおり、実行中の check で止める）
- 草案を人に示すのと同時に相談役を回すこと
- lint を通さずに見せた中身 B に人の OK をもらい、lint が通した A に戻した spec を止めること（B の 3 の手順に反する場合。前の spec の非目標の A' と同じ扱いにする）
- runs.jsonl に承認者の欄を足すこと（測るときは spec の state.json の approved_by を読む）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/consent.py:59-110（valid、origin、record）
- 変える: plugins/spec-autopilot/scripts/light.py:1-65（cmd_approve）
- 変える: plugins/spec-autopilot/hooks/session_start.py:41-42（全体）
  - メモ: 相談役の規則の (3) の場面の文
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
  - メモ: 85 行目の `承認:` の欄
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
  - メモ: 72 行目の `承認:` の欄（段の表で読み替える別名で、同じ文）
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
  - メモ: 72 行目の同じ欄
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 20 行目の軽量フローの節
  - メモ: `承認:` の行を書く場面と `可` の条件の文
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: 137-147 の L と 159 の block の後の承認し直し。ほかのセッションの spec もこのファイルを変えるので、マージの前に main を取り込み直す
- 変える: plugins/spec-autopilot/tests/test_consent.py（全体）
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
  - メモ: SessionStart の規則の文を確かめるテスト（hook が出す文とコードを突き合わせる）
- 新規: .spec-autopilot/protected-paths
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:946
  - メモ: cmd_approve が consent.origin を起点にする
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:123
  - メモ: 子の承認が reply_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1027
  - メモ: block の出力が human_errors で承認し直しを示すか決める
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1100
  - メモ: status の出力も同じ
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:939-952
  - メモ: 合意ありの approve の相談役の門と scope_sha256 の記録
- 手本: plugins/spec-autopilot/scripts/advisor_approval.py:119（reply_errors。M の門にそのまま使う）
- 手本: plugins/spec-autopilot/tests/test_advisor_approval.py（相談役の記録を作るテストの組み立て）
- 同じ入力: consent、scope_sha256、light、approved_by、protected-paths
  - メモ: state.json の欄と、spec.md の自走の範囲・前提・大きさの節、repo の .spec-autopilot/protected-paths
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 合意ありの初回の承認は人の発言が要る: plugins/spec-autopilot/tests/test_consent.py::test_approve_asks_for_a_new_reply_when_text_other_than_the_adr_number_changes
- lint(A)→lint(B) の後に A に戻すと断る: plugins/spec-autopilot/tests/test_consent.py::test_approve_refuses_going_back_to_the_first_linted_content_after_the_relinted_one_was_shown
- 範囲の節を変えた承認し直しは人に戻す: plugins/spec-autopilot/tests/test_advisor_approval.py
- 目的の spec の子の承認: plugins/spec-autopilot/tests/test_goal_child.py
- 軽量フローの保護 path と依る spec の扱い: plugins/spec-autopilot/tests/test_light.py::test_light_approve_refuses_a_dependent_spec
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: R1 で mtime だけの OK の求め直しは消える。R4 で減る人の OK は、相談役が通した M の分だけで、手元の記録では fable-advisor の `承認: 可` は 52 本中 40 本、advice-checker の「反証なし（確かめられない 0）」は 96 本中 34 本（承認以外の相談も含む）なので、一部にとどまる見込み。どれだけ減るかは、入れた後に spec の state.json の approved_by を数えて測る
- 運用: main が依頼で要件と完了が決まると判断した M で、照合役・相談役 2 段の後に `light.py approve` を打つ。通らなければ B の 4 で人に示す。この repo の規則（CLAUDE.md の 3 段目）が人の合意を求める門のコードは、R11 の保護 path で軽量フローを止める
- 普通のやり方: 承認の対象を中身のハッシュで決める（git も中身のハッシュで同じ版を見分け、mtime は checkout で変わる）
- 過去: 承認の起点を lint の記録で決めた spec（2026-11-28-lint-origin）は、lint を通さずに見せた B に OK をもらって A に戻す場合を守るために mtime を条件に入れ、連番だけ違う A' に戻す場合は守れないと非目標に書いた
  - メモ: docs/specs/2026-11-28-lint-origin/spec.md の非目標
- 前提: spec.md の中身が違う枝へ git switch して戻ると、中身は元のままで mtime だけが新しくなる
  - コマンド: `git switch x && git switch -` → spec.md の中身は同じで、st_mtime が 1795957614 から 1795957615 に進んだ
  - メモ: x は spec.md を変えて commit した枝。一時の repo で確かめた
- 前提: consent.origin は、ハッシュが同じでも mtime が記録と違い本文全体のハッシュが同じなら、spec.md の mtime を起点にする
  - path: plugins/spec-autopilot/scripts/consent.py:73（`mtime == rec["mtime"] or full_sha(text) != rec["full"]` の条件）
- 前提: consent の記録は lint の CLI が通ったときだけ書き、最後に lint を通した中身のハッシュ 1 つだけを持つので、lint(A)→lint(B)→A に戻すと記録 B と合わない
  - path: plugins/spec-autopilot/scripts/autopilot.py:862（lint の CLI の後の consent.record）、plugins/spec-autopilot/scripts/consent.py:110（記録を上書きする）
  - 未確認: origin をハッシュだけにした写しで test_advisor・test_goal・test_light・test_consent を回すと 248 通過、落ちたのは mtime だけの場合と lint を通さずに見せた B の後に A に戻す場合の 2 本だけ。写しは消したので、着手の前の repo では確かめ直せない
- 前提: 軽量フローの approve は大きさ S だけを受け、scope_sha256 を残さない
  - path: plugins/spec-autopilot/scripts/light.py:47（S でなければ ERROR）、plugins/spec-autopilot/scripts/light.py:61（light と light_base だけを足す）
- 前提: 相談役で承認し直せるのは scope_sha256 があり今の節と同じ block の spec だけで、合意ありの approve が scope_sha256 を残す
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:52-60（human_errors）、plugins/spec-autopilot/scripts/autopilot.py:952（scope_sha256 を残す）
- 前提: 相談役 2 本の記録の判定は、セッションと起点の時刻だけを受ける関数で、phase も範囲も見ない
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:119（reply_errors）
- 前提: 実行中の check の軽量フローの判定は、デプロイ・ロールバックのコマンドと保護 path だけを見て、大きさを見ない
  - path: plugins/spec-autopilot/scripts/light_rules.py:15（設定の置き場）
  - コマンド: `grep -n "def errors" -A 12 plugins/spec-autopilot/scripts/light_rules.py` → command_errors と hits だけを呼ぶ
- 前提: SessionStart の規則は 1 段目の相談役を回す場面を 4 つに限り、fable-advisor は `承認:` の行を block の後の承認し直しの相談でだけ書く
  - path: plugins/spec-autopilot/hooks/session_start.py:41（4 つだけ）、plugins/spec-autopilot/agents/fable-advisor.md:85（承認し直しの相談だけ書く）
- 前提: この repo には `.spec-autopilot/protected-paths` が無く、承認の門のコードは既定の保護 path に当たらない
  - コマンド: `ls .spec-autopilot` → 無い
  - path: plugins/spec-autopilot/scripts/light_rules.py:12-14（DEFAULT_PROTECTED）
- 前提: 利用者の規則は、軽量フローの spec のマージを、spec の `- 範囲:` に従い 1 操作ごとの確認なしに認める
  - 未確認: 規則は repo の外の利用者の CLAUDE.md にあり、path で書けない（2026-11-25 に軽量フローを足した例外の節）

## 作り方
この spec の ADR のとおり、consent.origin はハッシュだけで起点を決め、記録から full と mtime を外す。軽量フローの approve は、大きさ M のときだけ advisor_approval.reply_errors で相談役 2 段の記録を確かめ、QA の書き込み先と未確認の前提で人に戻し、S は今のまま通す。どちらの大きさでも scope_sha256 を残し、block の後の相談役の承認し直しを合意ありと同じ道に乗せる。文書は SessionStart の規則・fable-advisor とその段・commands/autopilot.md・README の軽量フローの所だけを直し、門のコードは repo の保護 path に載せる。

承認の後に子 3 本へ分け、この順に回す。子 1 は R1〜R3・R11（consent.py と保護 path の設定とそのテスト。M）。門のコードを守る設定を、軽量フローが M を受けるより先に入れる。子 2 は R4〜R9（light.py・SessionStart の規則・fable-advisor とその段の定義とそのテスト。M）。子 3 は R10（commands/autopilot.md と plugins/spec-autopilot/README.md。M）。子 2・3 は子 1 のコードに依らない（相談役の門は今の起点のまま動く）が、着手は子 1 のマージの後にする。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec を lint し、人の発言を記録し、別のブランチに switch して戻して spec.md の mtime だけを変えてから、手元の版の `autopilot.py approve` を打つ。テストも足す | approve が通り、phase が進む |
| R2 | 手元で実物 | 同じ repo で連番の外を 1 文字変えた spec と、lint(A)→lint(B)→A に戻した spec に approve を打つ。テストも足す | どちらも「人の発言が記録されていない」で断り、phase が discovery のまま |
| R3 | 手元で実物 | 前の版の 4 つの欄の consent を持つ state.json で origin を呼ぶテストと、lint の後の state.json を読むテスト | 前の版の記録で起点が記録の時刻になり、新しい記録の欄が sha256 と at だけ |
| R4 | 手元で実物 | test_advisor_approval.py の組み立てで相談役の記録を作り、M の spec に light.py approve を打つ（記録なし・順が逆・承認: 否・反証あり・確かめられない 1・起点より前の記録・両方そろう） | そろうときだけ通り、approved_by が相談役の印で始まり、ほかは ERROR で phase が discovery のまま |
| R5 | 手元で実物 | M の spec の QA の書き込み先を埋めたものと、未確認の前提を足したものに、相談役の記録をそろえて light.py approve を打つ | どちらも ERROR で当たった行を出す |
| R6 | 手元で実物 | 既存の test_light.py の S の承認のテストと、`- 大きさ: L` の spec のテスト | S は相談役なしで通り、L は ERROR |
| R7 | 手元で実物 | 軽量フローで承認した spec を block し、block・status の出力を読み、範囲の節を変えない spec と変えた spec に `approve --by-advisor` を打つ | 出力が `--by-advisor` を示し、変えない spec は通って light が true のまま、変えた spec は人の返事を求める |
| R8 | 手元で実物 | SessionStart の hook を回し、出力の相談役の規則を読む | 場面が 5 つで、軽量フローの M の承認が入る |
| R9 | 手元で実物 | fable-advisor.md の差分を読む | `承認:` を書く場面に軽量フローの M の承認があり、`可` の条件が R9 のとおり |
| R10 | 手元で実物 | commands/autopilot.md の差分を読む | L に M の道と R5 の止まる条件があり、承認し直しの節から軽量フローを飛ばす文が消えている |
| R11 | 手元で実物 | 一時の git repo の起点の commit に、この PR の `.spec-autopilot/protected-paths` を置いて軽量フローで承認し、consent.py と hooks の下のファイルに触れて check を打つ | どちらも check が保護 path で止める |

- 目的の確かめ: R1

## 制約
- 予算: 120 分
- 大きさ: L
- playbook: feature
- 想定する脅威: 事故（main が、中身の違う spec や、人しか決められないことを含む spec を、人の OK も相談役の検証も無いまま承認する）。subagent の記録や state.json の偽造は防がない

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
