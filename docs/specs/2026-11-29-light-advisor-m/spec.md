# 軽量フローの approve が、相談役 2 段の記録で大きさ M の spec を受ける

- ADR: docs/adr/2026-11-29-light-advisor-m.md

## 目的
人の発言:「もっとスコープを広げて どの場合に確認を求める必要があるのかを整理して できるだけ自走する範囲を広げたい どうすれば広げられるかを検討して」「最適なフローを検討して」「草案を作って」「OK」（目的の spec 2026-11-29-approval-by-content の承認）。親の R4〜R9 を受け持つ。

観測: 手元の spec の state.json の approved_by では、最後の承認者が読めた 77 本のうち人が 57 本、相談役が 20 本で、runs.jsonl の light の印が付いた run は 4 本だけ。軽量フローは大きさ S だけを受けるので、依頼で要件と完了が決まる M も人の OK を待つ。

人に確かめるのは (a) 人しか持たない事実、(b) 1 操作ごとの許可、(c) 目的を変える決定の 3 つだけにする（SessionStart の相談役の規則）。できあがったら、依頼で要件と完了が決まり (a)・(b)・(c) に当たらない M は、相談役 2 段が通せば人の OK を待たずに自走を始め、block の後も相談役で承認し直せる。

## 要件
- R1: `- 大きさ: M` の spec で `light.py approve` を打ったとき、承認の起点（lint が今の中身を通した時刻）の後に、このセッションで fable-advisor、その後に advice-checker が起動し、fable-advisor の最後の返答に `承認: 可`、advice-checker の最後の返答に `判定: 反証なし（確かめられない 0 / <n>）` があるときだけ通り、承認者を、合意ありの相談役の承認と同じ相談役の印で記録する（`CLI status` と朝の報告に出すのは後の子が扱う）。満たさなければ ERROR にし、足りないものと「合意ありで人に示す」を出す。
- R2: `- 大きさ: M` の spec で、`- QA の書き込み先:` が空でないか、「## 前提」に `  - 未確認:` の確かめ方があるとき、`light.py approve` は ERROR にし、当たった行を出す。
- R3: `- 大きさ: S` の spec は、相談役の記録が無くても今までどおり `light.py approve` が通る。`- 大きさ:` が S・M でない spec は、今までどおり ERROR にする。
- R4: 軽量フローの spec が block したとき、`CLI block` と `CLI status` は相談役 2 段の承認し直し（`approve --by-advisor`）を示し、それで承認し直した spec は軽量フローの印を保つ。`## 自走の範囲` の節を変えた承認し直しは、今までどおり人の返事を求める。
- R5: SessionStart の相談役の規則は、1 段目の相談役を回す場面に、軽量フローの M の承認（`light.py approve`）を加えた 5 つを挙げる。
- R6: fable-advisor とその段（fable-advisor-high・fable-advisor-opus）の定義は、`承認:` の行を軽量フローの M の承認の相談でも書くとし、そこで `可` にするのは、spec の要件・完了条件・非目標が依頼の原文を広げも狭めもせず、`## 自走の範囲` が repo の既定のままで、取り消しにくい操作を含まないときだけとする。fable-advisor の description の場面の並びにも、軽量フローの M の承認を足す。

## 非目標
- commands/autopilot.md・README・opus-advisor の description の場面の並びを直すこと（後の子が扱う）
- `- 範囲:`・`- QA の環境:`・`- AWS の profile:` を機械で見て止めること（親の要件は QA の書き込み先と未確認の前提の 2 つだけを機械で止めると決めた。ほかは fable-advisor の `承認: 可` の条件〔自走の範囲が repo の既定のまま〕で止める）
- 承認者を `CLI status` と朝の報告に出すこと（後の子 2026-11-29-approver-shown が扱う）
- 合意ありの初回の承認を相談役で通すこと
- L を軽量フローで受けること
- 保護 path を承認の時点で新しく作るファイルに当てること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light.py（全体）
  - メモ: 1-16 の説明と 32-65 の cmd_approve
- 変える: plugins/spec-autopilot/hooks/session_start.py（全体）
  - メモ: 41-42 の相談役の規則の (3) の場面の文
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
  - メモ: 8 行目の description の場面の並びと、85 行目の `承認:` の欄
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
  - メモ: 72 行目の同じ欄（段の表で読み替える別名）
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
  - メモ: 72 行目の同じ欄
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
  - メモ: 1693-1696 の SessionStart の規則の文を確かめるテスト（hook が出す文を突き合わせる）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1027
  - メモ: block の出力が human_errors で承認し直しを示すか決める（scope_sha256 を読む）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1100
  - メモ: status の出力も同じ
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:939-952
  - メモ: 合意ありの approve の相談役の門と scope_sha256 の記録
- 手本: plugins/spec-autopilot/scripts/advisor_approval.py:119（reply_errors。M の門にそのまま使う）
- 手本: plugins/spec-autopilot/tests/test_advisor_approval.py（相談役の記録を作るテストの組み立て）
- 同じ入力: scope_sha256
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 軽量フローの S の承認は人の返事を待たない: plugins/spec-autopilot/tests/test_light.py::test_approve_needs_no_human_reply_and_marks_the_run_light
- 依る spec のある spec を断る: plugins/spec-autopilot/tests/test_light.py::test_light_approve_refuses_a_dependent_spec
- 保護 path に触れたら止まる: plugins/spec-autopilot/tests/test_light.py::test_check_stops_on_a_default_protected_path
- 範囲の節を変えた承認し直しは人に戻す: plugins/spec-autopilot/tests/test_advisor_approval.py
- light.py は import の輪の外: plugins/spec-autopilot/tests/test_import_layers.py::test_light_is_outside_the_import_cycle
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 減る人の OK は相談役が通した M の分だけで、手元の記録では fable-advisor の `承認: 可` は 52 本中 40 本、advice-checker の「反証なし（確かめられない 0）」は 96 本中 34 本（承認以外の相談も含む）なので、一部にとどまる見込み。入れた後に spec の state.json の approved_by を数えて測る
- 運用: main が依頼で要件と完了が決まると判断した M で、照合役・相談役 2 段の後に `light.py approve` を打つ。通らなければ B の 4 で人に示す（手順は後の子が commands/autopilot.md に書く）
- 普通のやり方: なし（この plugin に固有の承認の門で、外に同じ種類のものが無い）
- 過去: 相談役 2 段の承認は、block の後の承認し直しと目的の spec の子の承認で使い、記録の判定は advisor_approval.reply_errors 1 か所にある
  - メモ: docs/specs/2026-11-26-goal-split/spec.md
- 前提: 軽量フローの approve は大きさ S だけを受け、scope_sha256 を残さない
  - path: plugins/spec-autopilot/scripts/light.py:47（S でなければ ERROR）、plugins/spec-autopilot/scripts/light.py:61（light と light_base だけを足す）
- 前提: 相談役で承認し直せるのは scope_sha256 があり今の節と同じ block の spec だけで、合意ありの approve が scope_sha256 を残す
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:52-60（human_errors）、plugins/spec-autopilot/scripts/autopilot.py:952（scope_sha256 を残す）
- 前提: 相談役 2 本の記録の判定は、セッションと起点の時刻だけを受ける関数で、phase も範囲も見ない
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:119（reply_errors）、plugins/spec-autopilot/scripts/advisor_approval.py:33（since_of）
- 前提: 承認者は building.begin が受けた by を approved_by に書き、light.py は begin に軽量フローの文を渡す
  - path: plugins/spec-autopilot/scripts/building.py:49（approved_by=by）、plugins/spec-autopilot/scripts/light.py:60（lineup.begin に渡す文）
- 前提: block の後の begin は light と light_base を消さず、`approve --by-advisor` は light の spec を断らない
  - path: plugins/spec-autopilot/scripts/building.py:46（discovery から始めるときだけ消す）、plugins/spec-autopilot/scripts/autopilot.py:939-958（light を見る分岐が無い）
- 前提: 実行中の check の軽量フローの判定は、デプロイ・ロールバックのコマンドと保護 path だけを見て、大きさを見ない
  - コマンド: `grep -n "def errors" -A 12 plugins/spec-autopilot/scripts/light_rules.py` → command_errors と hits だけを呼ぶ
- 前提: 自走の範囲の節の行は deploy.scope_rows で読め、`QA の書き込み先` はその鍵の 1 つ
  - path: plugins/spec-autopilot/scripts/deploy.py:16（SCOPE_KEYS）、plugins/spec-autopilot/scripts/deploy.py:44（scope_rows）
- 前提: SessionStart の規則は 1 段目の相談役を回す場面を 4 つに限り、fable-advisor とその段は `承認:` の行を block の後の承認し直しの相談でだけ書く
  - path: plugins/spec-autopilot/hooks/session_start.py:41（4 つだけ）、plugins/spec-autopilot/agents/fable-advisor.md:85、plugins/spec-autopilot/agents/fable-advisor-high.md:72、plugins/spec-autopilot/agents/fable-advisor-opus.md:72
- 前提: 利用者の規則は、軽量フローの spec のマージを、spec の `- 範囲:` に従い 1 操作ごとの確認なしに認める
  - 未確認: 規則は repo の外の利用者の CLAUDE.md にあり、path で書けない

## 作り方
この spec の ADR のとおり、light.py の cmd_approve は、申告の大きさが M なら、advisor_approval.since_of(s, consent.origin(d, s)) の時刻で advisor_approval.reply_errors を呼び、自走の範囲の節の `QA の書き込み先` と「## 前提」の `  - 未確認:` の行を見て、どれかに当たれば ERROR で止める。通れば begin に渡す文を advisor_approval.BY_PREFIX で始める。S は今のまま通す。どちらの大きさでも、begin の後に `## 自走の範囲` の節のハッシュ（advisor_approval.scope_sha）を scope_sha256 に残す。SessionStart の規則と fable-advisor とその段の文は、場面を 1 つ足すだけにする。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | test_advisor_approval.py の組み立てで相談役の記録を作り、M の spec に light.py approve を打つ（記録なし・順が逆・承認: 否・反証あり・確かめられない 1・起点より前の記録・両方そろう） | そろうときだけ通り、state.json の approved_by が相談役の印で始まり、ほかは ERROR で phase が discovery のまま |
| R2 | 手元で実物 | M の spec の QA の書き込み先を埋めたものと、未確認の前提を足したものに、相談役の記録をそろえて light.py approve を打つ | どちらも ERROR で当たった行を出す |
| R3 | 手元で実物 | 既存の test_light.py の S の承認のテストと、`- 大きさ: L` の spec のテスト | S は相談役なしで通り、L は ERROR |
| R4 | 手元で実物 | 軽量フローで承認した spec を block し、block・status の出力を読み、範囲の節を変えない spec と変えた spec に `approve --by-advisor` を打つ | 出力が `--by-advisor` を示し、変えない spec は通って light が true のまま、変えた spec は人の返事を求める |
| R5 | 手元で実物 | SessionStart の hook を回し、出力の相談役の規則を読む | 場面が 5 つで、軽量フローの M の承認が入る |
| R6 | 手元で実物 | 3 つの定義の差分を読む | `承認:` を書く場面に軽量フローの M の承認があり、`可` の条件が R6 のとおりで、3 つの文が同じ |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-11-29-approval-by-content
- 依る spec: 2026-11-29-approval-hash-origin
- 親の要件: R4、R5、R6、R7、R8、R9
- 想定する脅威: 事故（main が、人しか決められないことを含む spec を、人の OK も相談役の検証も無いまま自走に入れる）。subagent の記録や state.json の偽造は防がない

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
