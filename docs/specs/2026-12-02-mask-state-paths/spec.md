# state.json に書く自由文と証拠のパスから、手元のパスを伏せる（#250）

- ADR: docs/adr/2026-12-02-mask-state-paths.md

## 目的
人の発言:「#250 も直して」。

state.json は、利用する repo では git が追ったままなら commit されうる（init は `.gitignore` を足して NOTE を出すだけで、追跡を外さない）。lineup.py の block・wait は理由の文を `masked` で伏せてから state.json に書くが、`CLI block` の理由・証拠と、`overnight.py qa`・`rolled-back` の証拠のパスは伏せずに書く。できあがったら、state.json に人や agent が CLI の引数で渡した自由文と証拠のパスは、どの入口（block・wait・fail・qa・rolled-back・park・merged --rollback）から書いても repo の root・git の dir・ホームが `<repo>`・`<git-dir>`・`~` に替わる。

## 要件
- R1: `CLI block` に、repo の root かホームの下の絶対パスを含む `--reason`・`--evidence`・`--no-rollback` を渡したとき、state.json の `blocked` の `reason`・`evidence`・`no_rollback` は、そのパスを `<repo>`・`~` に替えた文になる。
- R2: `overnight.py qa` に repo の root かホームの下の証拠のファイルを絶対パスで渡したとき、state.json の `qa_runs` の `evidence` は `<repo>`・`~` に替えたパスになる。同じファイルを同じ更新の時刻で 2 回渡したとき、2 回目は今までどおり「qa: 記録済み」と出して行を足さない。
- R3: `overnight.py rolled-back` に repo の root かホームの下の証拠のファイルを絶対パスで渡したとき、state.json の `rolled_back` の `evidence` と `reason` は `<repo>`・`~` に替えた文になる。同じファイルを同じ更新の時刻でもう記録したかの判定は、今までどおり同じファイルで真になる。
- R4: `CLI wait` の `--reason` と `CLI fail` の `--evidence` に、repo の root かホームの下の絶対パスを含む文を渡したとき、state.json の `wait` の `reason` と `fails` の `evidence` は `<repo>`・`~` に替えた文になる。
- R5: `overnight.py park` の `--op`・`--reason` と、`overnight.py merged --rollback` の `--reason` に、repo の root かホームの下の絶対パスを含む文を渡したとき、state.json の `parked` の `op`・`reason` と `merges` の `reason` は `<repo>`・`~` に替えた文になる。同じ操作をもう積んだかの判定は、今までどおり同じ `--op` で真になる。
- R6: tests/test_lineup.py の、パスを書かない理由のコメントは「利用する repo では、追ったままの state.json が commit されうる」と書く（「state.json は commit されるので」と書かない）。

## 非目標
- state.json に書くほかの欄（dispatch の base、spec のディレクトリ名など）を伏せること
- repo・ホーム・git の dir の外の絶対パス（/tmp・/var/folders の下など）を伏せること
- 前から state.json にある伏せていない値を書き直すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:38-50（masked）
  - メモ: 下の層の stages.py へ移し、lineup.py は stages から import して `lineup.masked` の名前を残す（テストが読む）
- 変える: plugins/spec-autopilot/scripts/stages.py:68（repo_root）
  - メモ: masked を足す場所。repo_root そのものは変えない
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1158-1180（cmd_block）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1183-1196（cmd_wait）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1307-1310（add_fail）
- 変える: plugins/spec-autopilot/scripts/overnight.py:612-617（cmd_merged）
  - メモ: --rollback の reason を伏せる
- 変える: plugins/spec-autopilot/scripts/overnight.py:715-725（cmd_park）
- 変える: plugins/spec-autopilot/scripts/overnight.py:626-652（cmd_qa）
- 変える: plugins/spec-autopilot/scripts/overnight.py:655-669（cmd_rolled_back）
- 変える: plugins/spec-autopilot/scripts/overnight.py:693-695（rolled_back_already）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:55
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:241
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_rollback.py -q -n auto

## 変えない挙動
- lineup.py の block・wait が理由の文を伏せる: plugins/spec-autopilot/tests/test_lineup.py
- qa が、最後のデプロイ（なしならマージ）より前に書いた証拠を断る: plugins/spec-autopilot/tests/test_merge_qa.py
- rolled-back が、宣言と違うコマンド・記録済みの証拠を断る: plugins/spec-autopilot/tests/test_overnight_equivalence.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 伏せるのは repo の root・git の dir・ホームの下だけ。/tmp などに置いた証拠のパスは残る（非目標）
- 運用: main が /autopilot の手順で block・qa・rolled-back を打つ。人の手順は変わらない
  - path: plugins/spec-autopilot/commands/autopilot.md:155（block の手順）
- 普通のやり方: ログや記録に残す前に、利用者の環境のパスを置き換える（lineup.py の masked がこの repo の既存のやり方）
  - メモ: plugins/spec-autopilot/scripts/lineup.py:38
- 過去: PR 251 でコメントの理由を「利用する repo では commit されうる」に直し、そのレビューで #250 の経路が見つかった。docs/specs/2026-11-27-lineup-relative-after で、手元のパスが公開の main に入った事例がある。gh pr list --state all --search "250" は PR 251（本文で挙げただけ）だけで、docs/specs の git grep は 0 件だった
  - メモ: https://github.com/yamaguchi-tk/spec-autopilot/issues/250
- 前提: `CLI block` は reason・evidence を伏せずに state.json に書く
  - コマンド: `python3 -m pytest <一時の再現テスト> -s` → 一時の repo で approve した spec に repo の下の絶対パスを渡して CLI block を回すと、 `blocked` の `reason`・`evidence` に repo の絶対パスがそのまま入った
  - path: plugins/spec-autopilot/scripts/autopilot.py:1172
- 前提: `overnight.py qa` は証拠のパスを伏せずに書く
  - コマンド: `python3 -m pytest <一時の再現テスト> -s` → マージを記録した spec に spec の下の evidence/R1.txt を絶対パスで渡して qa を回すと、 `qa_runs[0].evidence` に repo の絶対パスがそのまま入った
  - path: plugins/spec-autopilot/scripts/overnight.py:645
- 前提: rolled-back は証拠のパスと理由を伏せずに書き、記録済みの判定は `str(f)` で比べる
  - path: plugins/spec-autopilot/scripts/overnight.py:666、plugins/spec-autopilot/scripts/overnight.py:695
- 前提: qa_runs・rolled_back の evidence を読んでファイルを開く部品は無い（時刻と smoke だけを読む）
  - コマンド: `grep -rn 'qa_runs\|rolled_back' plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks` → deploy.py・carry.py・morning.py は at・smoke・reason だけを読み、evidence は overnight.py の重複の判定だけが読む
- 前提: `CLI wait` の reason、`CLI fail` の evidence、park の op・reason、merged --rollback の reason も伏せずに書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1193、plugins/spec-autopilot/scripts/autopilot.py:1309、plugins/spec-autopilot/scripts/overnight.py:617、plugins/spec-autopilot/scripts/overnight.py:723
- 前提: masked は stages.repo_root と stages.try_git だけに依る
  - path: plugins/spec-autopilot/scripts/lineup.py:38-50

## 作り方
この spec の ADR のとおり、lineup.py の masked を stages.py へ移し、state.json に CLI の引数の自由文と証拠のパスを書く入口で同じ masked を通す。

- R1: cmd_block の `reason`・`evidence`・`no_rollback` を `stages.masked(d, …)` で伏せてから書く
- R2: cmd_qa は `stages.masked(d, str(f))` を書き、重複の判定も同じ伏せた値で比べる
- R3: cmd_rolled_back は evidence と reason を伏せて書き、rolled_back_already も伏せた値で比べる
- R4: cmd_wait の reason と add_fail の evidence を伏せて書く
- R5: cmd_park の op・reason と cmd_merged の --rollback の reason を伏せて書き、park の重複の判定も伏せた op で比べる
- R6: tests/test_lineup.py のコメントを直す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_block が reason・evidence・no_rollback を stages.masked で伏せて書く | 全部 |
| R2 | cmd_qa が伏せた evidence を書き、重複の判定も伏せた値で比べる | 全部 |
| R3 | cmd_rolled_back が evidence・reason を伏せて書き、rolled_back_already も伏せた値で比べる | 全部 |
| R4 | cmd_wait と add_fail が reason・evidence を stages.masked で伏せて書く | 全部 |
| R5 | cmd_park と cmd_merged が op・reason を伏せて書き、park の重複の判定も伏せた op で比べる | 全部 |
| R6 | tests/test_lineup.py のコメントを直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で approve した spec に、repo の下とホームの下の絶対パスを含む reason・evidence を渡して `CLI block` を回すテスト | base で落ち、tip で通る。state.json の blocked に repo とホームの絶対パスが無く、`<repo>`・`~` がある |
| R2 | 手元で実物 | 一時の repo でマージを記録した spec に、spec の下の証拠を絶対パスで渡して qa を 2 回回すテスト | base で落ち、tip で通る。qa_runs の evidence に repo の絶対パスが無く `<repo>` で始まり、2 回目は「記録済み」で行が 1 本のまま |
| R3 | 手元で実物 | ロールバックのコマンドを宣言した spec に、repo の下の証拠を絶対パスで渡して rolled-back を回し、同じ証拠で rolled_back_already を見るテスト | base で落ち、tip で通る。rolled_back の evidence・reason に repo の絶対パスが無く、同じ証拠の判定は真 |
| R4 | 手元で実物 | 一時の repo で building の spec に、repo の下の絶対パスを含む文を渡して `CLI wait` と `CLI fail` を回すテスト | base で落ち、tip で通る。wait の reason と fails の evidence に repo の絶対パスが無く、`<repo>` がある |
| R5 | 手元で実物 | 一時の repo で building の spec に、repo の下の絶対パスを含む op・reason を渡して park を 2 回回すテストと、revert の PR を merged --rollback で記録するテスト | base で落ち、tip で通る。parked と merges の文に repo の絶対パスが無く、2 回目の park は「記録済み」 |
| R6 | 手元で実物 | `git grep -n "state.json は commit されるので" -- plugins/spec-autopilot` | 0 件 |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- autopilot.py は 1496 行なので、1500 行を超えない（行を増やすなら同じ変更で減らす）
- 想定する脅威: 事故（利用する repo で、追ったままの state.json に手元のパスが入り、公開の repo に commit される）。敵対的に作ったパスで伏せを外す入力は扱わない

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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
