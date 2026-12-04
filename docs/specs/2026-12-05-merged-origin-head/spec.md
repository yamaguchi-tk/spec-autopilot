# origin/HEAD を引けない repo では、handoff が既定のブランチの取り込みを見分けられないまま通さない

- ADR: docs/adr/2026-12-05-merged-origin-head.md

## 目的
done の後の `overnight.py merged` は、handoff が記録した「この spec が変えたファイル」で、PR がこの spec のものかを見分ける（PR #322）。記録から既定のブランチを取り込んだだけのファイルを除くのは `autopilot.main_only` で、統合先として `refs/remotes/origin/HEAD` を読む。origin の remote があるのに `origin/HEAD` を引けない repo（push だけで fetch をしていない repo など）では、`main_only` が空を返し、取り込んだファイルもこの spec のファイルとして記録される。すると、取り込んだファイルだけを変える別の spec の PR を、merged がこの spec のマージとして runs.jsonl に記録する（判定できないときに通す形。PR #322 の後の独立レビューの high）。

できあがると、見分けられない repo では handoff が止まり、`git remote set-head origin --auto` を打てば続けられる。merged は、取り込んだファイルを除いた記録だけを読む。

## 要件
- R1: origin の remote があり `refs/remotes/origin/HEAD` が無い repo で、`overnight.py handoff` を打ったとき（この spec が既定のブランチを取り込んだかによらない）、handoff は `git remote set-head origin --auto` を打ってから handoff し直す案内を含む ERROR を出して終了コード 1 を返し、state.json の handoffs に行を足さない。
- R2: R1 の repo で `git remote set-head origin --auto` を打ってから handoff を打ち直したとき、handoff は通り、handoffs の行の files に、既定のブランチから取り込んだだけのファイルが入らない。
- R3: init の時点に起点（start）の無い repo で、origin/HEAD があり、この spec のブランチが既定のブランチを取り込んでいるとき、この spec が変えたファイルだけを変える PR に `overnight.py merged` を打つと、merged は終了コード 0 で、unreviewed の印を付けずに記録する。

## 非目標
- origin/HEAD が、この spec 自身の commit を含む branch を指す repo（空の repo に spec の branch を先に push して既定にした形）。spec 自身のファイルも除かれて自分の PR を断るが、止める側に倒れるだけで、観測した失敗が無い
- remote の名前が origin でない repo（main_only は origin だけを読む。今のまま）
- remote の無い repo の handoff（PR を GitHub から読めないので merged の見分けに届かない。今のまま通す）
- この版より前に handoff した記録（origin/HEAD が無いまま取り込んだファイルを files に残した行）。直さず、merged は今のまま読む。気づいたら、人が handoff の記録を見て判断する
- lint の大きさの数え方（origin/HEAD を引けなければ全部数える厳しい側のまま。existing-repo.md の案内も今のまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:526-536（changed_files）
  - メモ: origin の remote があり origin/HEAD を引けないとき、RuntimeError を投げる（cmd_handoff が ERROR にする）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:367-382（main_only）
  - メモ: docstring の start の説明だけを直す（init の時点で docs/specs・docs/adr の外を追っていない repo）
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:515
  - メモ: cmd_handoff が changed_files を呼び、RuntimeError を ERROR の文にする
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:399
  - メモ: diff_size が main_only を呼ぶ（変えない）
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:635-668
  - メモ: pr_file_verdict が handoff の files を読む（変えない）
- 変える: plugins/spec-autopilot/tests/test_after_done.py:534-553（test_merged_after_done_refuses_a_pr_with_only_files_taken_in_from_main_in_a_repo_without_a_start）
  - メモ: 手本。同じ準備で R3 の受ける側のテストを隣に足す
- 同じ入力: refs/remotes/origin/HEAD
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_test_dir_iac.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_main_progress.py -q -n auto

## 変えない挙動
- remote の無い repo では handoff が通り、merged がこの spec の PR を記録する: plugins/spec-autopilot/tests/test_after_done.py::test_merged_records_the_merge_on_a_done_spec
- 起点のある repo で origin/HEAD があれば、fetch の前のこの spec の PR を記録する: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_accepts_the_spec_pr_before_the_origin_is_fetched
- 起点の無い repo で取り込んだファイルだけを変える別の spec の PR を断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_pr_with_only_files_taken_in_from_main_in_a_repo_without_a_start

## 前提
- 目的に届く: 見分けられない repo の handoff が止まるので、取り込んだファイルを含む記録が残らず、merged がそれを読むことも無い。origin/HEAD が spec 自身の branch を指す形は届かない（非目標）
- 運用: /autopilot の実装役の後に main が handoff を打つ。ERROR が出たら、main が案内どおり `git remote set-head origin --auto` を打って打ち直す
  - path: plugins/spec-autopilot/references/existing-repo.md:18（lint の数え方で同じ直し方を案内している）
- 普通のやり方: `git remote set-head origin --auto` は、remote の既定のブランチを問い合わせて refs/remotes/origin/HEAD を作る git の標準のコマンド
- 過去: PR #322 で merged を、handoff が記録したファイルで見分けるようにした。その後の独立レビューが、この fail-open を high として出した（gh pr view 322 と、このブランチの独立レビュー）
- 前提: origin の remote があり origin/HEAD が無いと、main_only は空の集合を返す
  - path: plugins/spec-autopilot/scripts/autopilot.py:372-374
  - コマンド: `一時の repo（bare の origin に push だけをし、fetch しない）で autopilot.main_only('.', None, 'HEAD')` → origin/HEAD の rev-parse は rc 1、main_only は set()
- 前提: git 2.54 では `git fetch` が origin/HEAD を作るので、止まるのは fetch をまだしていない repo が主になる
  - コマンド: `同じ一時の repo で git fetch -q origin の後に git rev-parse -q --verify refs/remotes/origin/HEAD` → rc 0
- 前提: origin/HEAD を `git remote set-head origin --auto` で作れば、main_only は取り込んだファイルを返す
  - コマンド: `一時の repo で git remote set-head origin --auto の後に autopilot.main_only('.', None, 'HEAD')` → {'other.js'}
- 前提: 手元の、origin の remote がある clone 39 本のうち、origin/HEAD が無いのは 1 本
  - コマンド: `~/repository/*/*/ の git repo ごとに git remote と git rev-parse -q --verify refs/remotes/origin/HEAD` → has 38、missing 1

## 作り方
`overnight.changed_files` の先頭で、origin の remote があり（`git remote get-url origin` が通る）、`refs/remotes/origin/HEAD` を引けないなら、`git remote set-head origin --auto` を案内する RuntimeError を投げる。cmd_handoff は今も changed_files の RuntimeError を「この spec が変えたファイルを git で引けない（…）」の ERROR にして、handoffs に行を足さない。`main_only` の docstring の start の説明を、init の時点で docs/specs・docs/adr の外を追っていない repo と直す（docs/adr/2026-12-05-merged-origin-head.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | changed_files が、origin があって origin/HEAD を引けないとき RuntimeError を投げ、cmd_handoff が ERROR にする | 全部 |
| R2 | set-head の後は origin/HEAD を引けるので、今の main_only が取り込んだファイルを除く | 全部 |
| R3 | 今の実装で満たす。受ける側のテストを足して確かめる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo（bare の origin に push だけをし、spec のブランチが origin の main を取り込む）で、この spec を init して handoff を打つ | base で handoff が rc 0 で取り込んだファイルを files に残し、tip で rc 1・set-head の案内を出し、handoffs が増えない |
| R2 | 手元で実物 | R1 の repo で `git remote set-head origin --auto` を打ってから handoff を打ち直す | tip で rc 0、files に取り込んだファイルが無い |
| R3 | 手元で実物 | 追加した受ける側のテストを回す | tip で通る |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- PR: low 3 件の直し（ブランチ claude/merged-pr-files-lows）と同じ PR に入れる（人の発言「この PR で直す」）
- 想定する脅威: 事故（fetch をしていない repo で、取り込んだファイルをこの spec のファイルとして記録する）だけ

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
