# 既定のブランチを見分けられない残りの 3 つの形で、handoff と merged を止める

- ADR: docs/adr/2026-12-05-merged-nongoals.md

## 目的
done の後の `overnight.py merged` は、handoff が記録した「この spec が変えたファイル」で、PR がこの spec のものかを見分ける。記録から既定のブランチを取り込んだだけのファイルを除くのは `autopilot.main_only` で、統合先として `refs/remotes/origin/HEAD` を読む。PR #330 は、origin の remote があり origin/HEAD を引けない repo の handoff を止めた。その spec（docs/specs/2026-12-05-merged-origin-head）が非目標に回した次の 3 つの形が残っている（人の発言「非目標も修正して」）。

1. origin/HEAD がこの spec のブランチを指す repo（空の repo に spec のブランチを先に push し、それが既定になった形）。main_only が spec 自身のファイルも除くので、handoff の記録が空になり、merged がこの spec 自身の PR を断る。
2. remote の名前が origin でない repo。main_only は origin しか読まないので、何も除かず、取り込んだファイルもこの spec のファイルとして記録する。取り込んだファイルだけを変える別の spec の PR を、merged がこの spec のマージとして記録する。
3. PR #330 より前の版で handoff した記録。origin/HEAD が無いまま取り込んだファイルを残した行かを見分けられないのに、merged がそのまま読む。

できあがると、1・2 の repo では handoff が直し方を案内して止まり、3 の記録では merged が記録せずに断る。どの形でも、見分けられない記録で別の spec の PR を記録することが無くなる。

## 要件
- R1: origin/HEAD がこの spec のブランチを指し、この spec の commit を含む repo（空の repo に spec のブランチを先に push し、それが既定になった形）で `overnight.py handoff` を打ったとき、handoff は、origin/HEAD がこの spec のブランチを指していて見分けられないと言い、既定のブランチを直してから `git remote set-head origin --auto` を打つ案内を含む ERROR を出して終了コード 1 を返し、state.json の handoffs に行を足さない。
- R2: remote が 1 つ以上あり、origin という名前の remote が無い repo で `overnight.py handoff` を打ったとき、handoff は、origin が無いので見分けられないと言い、PR を出す remote を origin の名前にする案内（`git remote rename <名前> origin`）を含む ERROR を出して終了コード 1 を返し、handoffs に行を足さない。
- R3: 評価役の commit の handoff の記録が、取り込んだファイルを見分けたかを残す版より前のものである spec に `overnight.py merged` を打ったとき、merged は、古い版の記録なので見分けられないと言って終了コード 1 を返し、merges に行を足さない。この版の handoff の記録なら、今と同じく見分けて記録する。

## 非目標
- remote の無い repo の handoff（PR を GitHub から読めないので merged の見分けに届かない。今のまま通す）
- origin/HEAD が、名前の違う別のブランチを指していて、そのブランチがこの spec の commit を含む形（名前で比べる。観測した失敗が無い）
- 断った古い記録を直すこと（handoff は評価役の commit で打ち直せない。人が記録を見て判断する）
- lint の大きさの数え方（origin/HEAD を引けなければ全部数える厳しい側のまま）
- origin 以外の remote から既定のブランチを読むこと（plugin の着手の fetch も origin を読む）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:526-539（changed_files）
  - メモ: R1・R2 の RuntimeError を足し、除きに使った origin/HEAD の sha も返す
- 変える: plugins/spec-autopilot/scripts/overnight.py:514-520（cmd_handoff）
  - メモ: handoffs の行に main_head を足す
- 変える: plugins/spec-autopilot/scripts/overnight.py:638-650（pr_file_verdict）
  - メモ: 最後の行に main_head の欄が無ければ断る
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:515
  - メモ: cmd_handoff が changed_files を呼び、RuntimeError を ERROR の文にする
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:706
  - メモ: cmd_merged が pr_file_verdict を呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:367-382
  - メモ: main_only が origin/HEAD を読む（変えない）
- 手本: plugins/spec-autopilot/tests/test_after_done.py:523-531（test_merged_after_done_refuses_a_spec_without_the_record_of_its_files）
- 手本: plugins/spec-autopilot/tests/test_after_done.py:585-593（test_handoff_stops_and_points_to_set_head_when_origin_head_is_missing）
- 変える: plugins/spec-autopilot/tests/test_after_done.py:534-549（branch_taking_in_main）
  - メモ: 手本の準備。R1・R2 の形を作る準備を隣に足す
- 変える: plugins/spec-autopilot/tests/overnight_equivalence_expected.json（全体）
  - メモ: handoff が通った後の handoffs の行（942 行目ほか）に main_head が増えるので、期待値を作り直す
- 呼び出し元: plugins/spec-autopilot/tests/test_overnight_equivalence.py:511
  - メモ: 上の期待値と、入口の関数の戻り値・書いたファイルを突き合わせる
- 同じ入力: refs/remotes/origin/HEAD
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_test_dir_iac.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_main_progress.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_overnight_equivalence.py -q -n auto

## 変えない挙動
- remote の無い repo では handoff が通り、merged がこの spec の PR を記録する: plugins/spec-autopilot/tests/test_after_done.py::test_merged_records_the_merge_on_a_done_spec
- origin があり origin/HEAD が無い repo では handoff が set-head を案内して止まる: plugins/spec-autopilot/tests/test_after_done.py::test_handoff_stops_and_points_to_set_head_when_origin_head_is_missing
- set-head の後の handoff は取り込んだファイルを記録に入れない: plugins/spec-autopilot/tests/test_after_done.py::test_handoff_after_set_head_passes_and_leaves_files_taken_in_from_main_out_of_the_record
- 起点のある repo で origin/HEAD があれば、fetch の前のこの spec の PR を記録する: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_accepts_the_spec_pr_before_the_origin_is_fetched
- files の記録の無い古い spec は断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_spec_without_the_record_of_its_files

## 前提
- 目的に届く: 1・2 の repo では見分けられない記録が残らず、3 の記録は merged が読まない。名前の違うブランチを指す形は届かない（非目標）
- 運用: /autopilot の実装役の後に main が handoff を打つ。ERROR が出たら、main が案内どおりに直して打ち直す。既定のブランチを GitHub で変えるのは人
  - path: plugins/spec-autopilot/references/existing-repo.md:18（lint の数え方で set-head を案内している）
- 普通のやり方: `git remote set-head origin --auto` は remote の既定のブランチを問い合わせて refs/remotes/origin/HEAD を作り、`git remote rename` は remote の名前を変える git の標準のコマンド
- 過去: PR #330 で origin/HEAD を引けない repo の handoff を止めた。その spec の非目標が、この 3 つの形
- 前提: PR #330 の spec は、この 3 つの形を非目標に書いた
  - path: docs/specs/2026-12-05-merged-origin-head/spec.md:17-21
- 前提: origin/HEAD が spec のブランチを指すと、main_only は spec 自身のファイルを返し、changed_files は空になる
  - path: plugins/spec-autopilot/scripts/autopilot.py:372-382
  - コマンド: `一時の repo（bare の origin の HEAD を feat にし、feat を push して set-head --auto）で main_only と changed_files` → main_only は {'a.py', 'b.py'}、changed_files は []
- 前提: origin の無い repo（remote は upstream だけ）では、changed_files は止まらず、ファイルを全部返す
  - path: plugins/spec-autopilot/scripts/overnight.py:535
  - コマンド: `一時の repo（git remote add upstream の後）で changed_files` → ['a.py']
- 前提: handoffs の行を手で組むテストは test_overnight_equivalence の 2 か所だけで、どちらも files の欄が無い（今も古い記録として断られる）。handoff を通した行は期待値の JSON に入っている
  - path: plugins/spec-autopilot/tests/test_overnight_equivalence.py:191
  - path: plugins/spec-autopilot/tests/test_overnight_equivalence.py:216
  - path: plugins/spec-autopilot/tests/overnight_equivalence_expected.json:942
- 前提: テストの repo はブランチの名前を決めずに git init する。init.defaultBranch が main の環境では、テストの spec のブランチが origin/HEAD と同じ名前 main になるが、origin/HEAD は起点（start）の祖先で、spec の commit を含まない
  - path: plugins/spec-autopilot/tests/test_after_done.py:405-418（done_with_origin）
- 前提: 前の spec の非目標の残りの 2 つ（remote の無い repo の handoff・lint の大きさの数え方）は、見分けを誤らない形なので、この spec でも非目標に残す（人の発言「非目標も修正して」は PR #330 の報告の「直していないこと」の 3 つへの返事。残す 2 つは承認のときに人に確かめる）
  - path: docs/specs/2026-12-05-merged-origin-head/spec.md:16-21

## 作り方
`overnight.changed_files` の先頭の確かめを 3 つにする。remote があり origin が無ければ R2 の RuntimeError、origin があり origin/HEAD を引けなければ今の RuntimeError を投げる。この spec の実装役の commit（state.json の dispatch ごとの最後の commit。閉じた dispatch はその handoff の tip、閉じていない最後の dispatch は今の HEAD）のうち、state.json の merges に記録したマージの head の祖先でないもの（マージを記録していないもの）のどれかが origin/HEAD に入っているなら、R1 の RuntimeError を投げる（ブランチの名前と upstream では比べない。早送り・rebase・merge で取り込んだ既定のブランチの commit は、実装役の commit ではないので数えない）。changed_files は (files, 除きに使った origin/HEAD の sha か None) を返し、cmd_handoff は handoffs の行に `main_head` の欄として残す（remote の無い repo では null）。`pr_file_verdict` は、評価役の commit と同じ tip の最後の行に `main_head` の欄が無ければ、古い版の記録として断る（docs/adr/2026-12-05-merged-nongoals.md。R1 の作り方は作り直しの docs/adr/2026-12-05-merged-nongoals-r1.md）。

作り直しの後の読み替え（承認の後は、承認の記録が「## 作り方」の外の節の変更を止めるので、ここに書く）: 「## 要件と作り方」の表の R1 の行、非目標の「origin/HEAD が、名前の違う別のブランチを指していて」、前提の「名前の違うブランチを指す形は届かない」は、作り直す前の、名前で比べる作り方の文である。今の作り方は名前で比べないので、名前の違うブランチが既定になった形も止まる。止めるのは、commit のある dispatch のうち、merges に記録したマージの head の祖先でない dispatch の最後の commit のどれかが、origin/HEAD に入っている形だけである（マージを記録した dispatch の commit、dispatch の途中の commit、最初の dispatch の base までの commit、squash・rebase で sha の変わった写しだけが入った形は止めない）。R1 は state.json の dispatches・handoffs・merges も読む。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | changed_files が origin/HEAD の symbolic-ref の先と今のブランチを比べ、同じで spec の commit を含むなら RuntimeError を投げ、cmd_handoff が ERROR にする | 全部 |
| R2 | changed_files が、remote があって origin が無いとき RuntimeError を投げる | 全部 |
| R3 | handoff の行に main_head を足し、pr_file_verdict が欄の無い行を断る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo（bare の origin の HEAD を spec のブランチにし、push して set-head --auto）で、この spec を init して handoff を打つ | base で handoff が rc 0 で files が空、tip で rc 1・set-head の案内を出し、handoffs が増えない |
| R2 | 手元で実物 | 一時の repo（remote は upstream だけで、spec のブランチが upstream の main を取り込む）で handoff を打つ | base で rc 0 で取り込んだファイルを files に残し、tip で rc 1・rename の案内を出し、handoffs が増えない |
| R3 | 代役 | テストの一時の repo で done の spec を作り、gh の pr view を代役の答えにして、handoffs の行から main_head を消した spec と消さない spec に merged を打つ | 消した spec は rc 1・merges が増えない。消さない spec は rc 0 で記録する |

- 代役の理由: R3（merged は gh pr view で MERGED の PR を読む。一時の repo には GitHub の PR が無く、実在の PR に向けると runs.jsonl に記録が残る）

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故（見分けられない記録で、別の spec の PR をこの spec のマージとして記録する）だけ

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
