# 着手の lint で、統合先にマージ済みの変更を数えない

- ADR: docs/adr/2026-12-01-cna-8-fetch-before-start.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。前の子のマージを数えて着手が block になり、人が承認し直す道を無くす。Issue #208 の 1 のうち着手の数え方を受け持つ

## 要件
- R1: `lineup.py next` が queued の spec に着手するとき、着手の lint は、spec の init の後に統合先（origin）へマージ済みの変更（同じ worktree で前に回した子の変更を含む）を、手元の origin が古くても、その spec の大きさと変えるファイルに数えない。統合先の最新を手元に取れないときは今のとおり数え、block の理由に取れなかったことを書く。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R4・R5・R6・R8・R9）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:134-155（start）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:233
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/lineup.py:84-90（put_on の fetch）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py -q -n auto

## 変えない挙動
- 着手の時点で lint が通らない spec は block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_whose_check_at_the_start_fails
- 依る spec の先端の上に載せ替えて着手する: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R7 を満たし、親の目的のうち着手の数え方による承認し直しを無くすところに届く。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: 統合先の取り寄せは、載せ替えの put_on と同じ引数の `git fetch --quiet --no-prune`（remote を名指ししない）で打ち、timeout を受ける。put_on は確かめる ref（依る spec の先端）があるので終了コードでなくその有無で決めるが、着手には確かめる ref が無いので、終了コードと timeout で決める（出典: plugins/spec-autopilot/scripts/lineup.py:84-93）
- 過去: 載せ替えの fetch は、設定の prune で remote の ref を消さないよう `--no-prune` を付けた（commit 00524d3、#202 を `git log -S` で確かめた。今の形は plugins/spec-autopilot/scripts/lineup.py:88）
- 前提: 着手の lint と大きさは、state.json の start（init の時点の commit。依る spec があれば依る spec の先端）から数え、手元の refs/remotes/origin/HEAD だけが変えたファイル（main_only）を除く。着手のときに fetch しないので、手元の origin/HEAD が前の子のマージより古いと、前の子の変更を数える
  - path: plugins/spec-autopilot/scripts/autopilot.py:391-406
  - path: plugins/spec-autopilot/scripts/autopilot.py:418-425
  - path: plugins/spec-autopilot/scripts/autopilot.py:443-450
  - path: plugins/spec-autopilot/scripts/lineup.py:140-147
- 前提: main_only は手元の refs/remotes/origin/HEAD が引けないと空集合を返すので、R1 が効くのは origin/HEAD が引ける repo だけで、引けない repo では fetch しても数え方は変わらない
  - path: plugins/spec-autopilot/scripts/autopilot.py:396-398

## 作り方
1. 着手（lineup.py の start）で lint の前に `git fetch --quiet --no-prune` を打つ（put_on と同じ引数）。数え方（main_only）は変えない
2. fetch できなければ（終了コード・timeout）今のとおり数え、lint で block になったときは block の理由に fetch できなかったことを書く

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 着手の lint の前に origin を fetch し、既存の main_only で統合先にマージ済みの変更を数えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo（bare の origin つき）で、子 A・B を同じ worktree で init して承認し、A を origin の既定のブランチにマージした後、手元の origin/HEAD を古いまま `lineup.py next` で B に着手する。origin を外した repo でも回す | 前者は B の着手の lint の変えるファイルに A のファイルが入らず、B が building になる。後者は今のとおり数え、block の理由に fetch できなかったことが出る |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R7
- マージ後の予算: 30 分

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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
