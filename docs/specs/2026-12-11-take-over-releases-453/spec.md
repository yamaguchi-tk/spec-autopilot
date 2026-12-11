# 自走を引き受けたとき、ほかのセッションの記録から spec を外す（Issue #453）

- ADR: docs/adr/2026-12-11-take-over-releases-453.md

## 目的
`autopilot.py adopt` で別のセッションが spec を引き継いだ後も、元のセッションの記録（`sessions/<元の id>.json`）に spec が残り、元のセッションの Stop hook が止め続ける（Issue #453）。2026-12-11 に、Issue #445 の spec を引き継がせた元のセッションが約 30 回同じ押し返しを受け、人の許可で記録の行を手で消して止めた。
直した後は、Stop hook が止めるのは自走を引き受けた最後のセッションだけになり（references/stages/return.md の「Stop hook が止めるのは、自走を引き受けたセッション（approve・resume・adopt を実行したセッション）だけ」のとおり）、引き継がせた元のセッションは人と別の話を続けられる。

## 要件
- R1: セッション A の記録に spec があり、セッション B が `autopilot.py adopt <dir>`・`autopilot.py approve`・`autopilot.py resume`・`light.py approve` でその spec を引き受けたとき、A の記録からその spec が外れ、B の記録には入る。A の Stop hook はその spec で止めず、B の Stop hook は今と同じに止める。
- R2: R1 のとき、A の記録にあるほかの spec と、記録の置き場のうち `<セッション id>.json` でないファイル（`.host.json`・`.prompt.json`・`.goals.json` など）は変えない。
- R3: ほかのセッションの記録が読めない・書けないとき、引き受けは止まらず、そのセッションの記録を変えずに、外せなかったことを NOTE の 1 行で出す（手元のパスは出さず、セッションの id と元の型名だけ）。

## 非目標
- 引き受けた後に、元のセッションに知らせること（元のセッションは止められなくなるだけ）
- すでに残っている古い記録を掃除すること（次に引き受けたときに外れる）
- 見回り役（watch.py）の判定を変えること（others_alive は記録を読むだけで、記録から外れた元のセッションを数えなくなるのは直した結果）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/waits.py:30-38（take_over）
- 変える: plugins/spec-autopilot/scripts/session.py:82-97（release）
  - メモ: release の動きは変えず、docstring の「take_over の対」だけを直す。ほかのセッションの記録から外す関数を release の後ろに足し（release と同じく tmp に書いて置き換える。import は stages だけのまま）、take_over から呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1007
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1082
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1182
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1191
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1203
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:87
- 別の実装: plugins/spec-autopilot/scripts/watch.py:179-193
  - メモ: others_alive はほかのセッションの記録を読むだけ。変えない
- 別の実装: plugins/spec-autopilot/hooks/stop.py:164-167
  - メモ: Stop hook はこのセッションの記録を読むだけ。変えない
- 手本: plugins/spec-autopilot/scripts/session.py:82-97
- 手本: plugins/spec-autopilot/tests/test_autopilot.py:1655
- 手本: plugins/spec-autopilot/tests/test_session_record_399.py:93
- 同じ入力: SPEC_AUTOPILOT_HOME、CLAUDE_CODE_SESSION_ID
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_session_record_399.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_session_record_453.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- adopt したセッションの Stop hook は、cwd によらず spec を止める: plugins/spec-autopilot/tests/test_autopilot.py::test_another_account_takes_over_the_spec_only_by_adopt
- adopt は自走中・確認待ち・着手待ちの spec だけを受ける: plugins/spec-autopilot/tests/test_autopilot.py::test_adopt_refuses_specs_that_are_not_running
- セッションが分からない adopt は断る: plugins/spec-autopilot/tests/test_autopilot.py::test_adopt_without_a_session_fails
- /clear の後のセッションは adopt してから止める: plugins/spec-autopilot/tests/test_autopilot.py::test_clear_starts_a_session_that_holds_only_after_adopt
- 着手待ちの spec も adopt で引き継げる: plugins/spec-autopilot/tests/test_lineup.py::test_adopt_takes_over_a_queued_spec
- 読めない記録の release の NOTE は元の型名を出す: plugins/spec-autopilot/tests/test_session_record_399.py::test_release_note_names_the_original_type_when_the_record_is_deeply_nested

## 前提
- 目的に届く: 引き受けたときに元のセッションの記録から外れるので、元のセッションの Stop hook は止めなくなる。すでに残った記録は、次に引き受けたときまで残る
- 運用: main が /autopilot の手順で approve・resume・adopt を打つと、take_over が今と同じに呼ばれる。人の操作は増えない
  - path: plugins/spec-autopilot/references/stages/return.md:9
- 前提: take_over は、引き受けるセッションの記録に spec を足すだけで、ほかのセッションの記録を変えない
  - path: plugins/spec-autopilot/scripts/waits.py:30-38
  - コマンド: `SPEC_AUTOPILOT_HOME=<一時の置き場> python3 -c <take_over を sessA と sessB で呼ぶ>` → A と B の両方の記録に同じ spec のパスが残った
- 前提: Stop hook は、このセッションの記録にある spec を見て止める
  - path: plugins/spec-autopilot/hooks/stop.py:164-167
- 前提: 記録の置き場には、記録（`<id>.json`）のほかに `.host.json`・`.prompt.json`・`.goals.json`・`.timers.json` などがあり、id は SESSION_ID の形（ドットを含まない）
  - path: plugins/spec-autopilot/scripts/stages.py:70
  - path: plugins/spec-autopilot/scripts/session.py:10-15
  - コマンド: `ls ~/.claude/spec-autopilot/sessions | sed 's/^[0-9a-f-]*//' | sort | uniq -c` → .json 143、.host.json 804、.prompt.json 954、.goals.json 13、.timers.json 7 など
- 前提: release は、このセッションの記録から spec を tmp に書いて置き換える形で外し、外せなければ NOTE を出す
  - path: plugins/spec-autopilot/scripts/session.py:82-97
- 普通のやり方: 1 つの資源の持ち主を 1 つにするときは、新しい持ち主を書くときに古い持ち主の印を外す（lock の引き継ぎと同じ。この repo の手本は session.py の release）
- 過去: Issue #453 を直す PR・spec は無い（`gh pr list --state all --search 453` は 0 件、docs/specs の git grep は rc=1 で 0 件）。take_over は #382・#399・#400 で変わったが、ほかのセッションの記録には触れていない（`git log -- plugins/spec-autopilot/scripts/waits.py plugins/spec-autopilot/scripts/session.py`）

## 作り方
session.py に、記録の置き場の `<id>.json`（stem が SESSION_ID に合うもの）のうち、引き受けるセッションのもの以外から spec の絶対パスを外す関数を足す。外す記録だけを tmp に書いて置き換え、読めない・書けない記録は飛ばして NOTE の 1 行を出す。waits.py の take_over（approve・resume・adopt・`light.py approve` が通る）は、引き受けるセッションの記録に足せた後に、この関数を呼ぶ。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | take_over が record_spec の後に、ほかのセッションの記録から spec を外す関数を呼ぶ | 全部 |
| R2 | 外す関数は stem が SESSION_ID に合う `<id>.json` だけを読み、spec のパスだけを外し、spec を含まない記録は書かない | 全部 |
| R3 | 読めない・書けない記録は飛ばし、session id と元の型名の NOTE を 1 行出す。take_over は止めない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の SPEC_AUTOPILOT_HOME で、セッション A で approve した spec を、セッション B で `autopilot.py adopt` し、A と B のセッション id で Stop hook を回す。approve・resume・`light.py approve` の入口は、同じ置き場で A の記録に spec を置いてから B で打ち、A の記録を見る | base は A の Stop hook が止め、tip は A の記録から spec が消えて止めず、B は止める。ほかの 3 つの入口でも tip は A の記録から spec が消える |
| R2 | 手元で実物 | R1 の置き場に、A の記録のほかの spec と `A.host.json`・`A.prompt.json` を置いてから adopt する | tip でほかの spec は A の記録に残り、`.host.json`・`.prompt.json` の中身は変わらない |
| R3 | 手元で実物 | ほかのセッションの記録を読めない形（JSON でない）にしたときと、記録の置き場のディレクトリを読み取りだけにして tmp を作れなくしたときに adopt する（引き受ける側の記録は先に作っておく） | adopt は rc=0 で、B の記録に spec が入り、読めない・書けない記録は中身が変わらず、NOTE の 1 行に session id と型名が出て手元のパスは出ない |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- 想定する脅威: 事故だけ（引き受けたときに、ほかのセッションの別の spec や記録でないファイルを消すこと）。記録の置き場は利用者の手元だけで、敵対的な入力は考えない
- playbook: bug-fix

## モデル
<!-- 書かなければ既定（実装 sonnet-high・評価 opus-high）。始めから上げる役だけ書く。実装: sonnet-high・opus-medium・opus-xhigh・fable、評価: opus-high・opus-xhigh・fable（評価は既定より下げない） -->

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の SPEC_AUTOPILOT_HOME
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
