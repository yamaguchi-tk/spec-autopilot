# test_lineup.py の CLI の呼び出しを、入口のテストを残して同じプロセスにする

- ADR: docs/adr/2026-12-02-faster-runs-test-inproc.md

## 目的
人の発言:「段ごとの時間の内訳を測って改善を模索して」「マージしながら計画を全部実装して」「このセッションで出した改善で良い」。

目的の spec（docs/specs/2026-12-01-faster-runs）の R3・R4 を受け持つ子。全量のテストは `-n auto` で約 8 分で、遅いテストは test_lineup.py に集まり、1 件で lineup.py を十数回 subprocess で起動して 10〜13 秒かかっていた。docs/adr/2026-11-26-test-time.md は、入口の確かめが抜けるとして同じプロセスで呼ぶ案を退けたが、利用者はこの改善も進めると決めた。できあがったら、入口のテストを残したまま test_lineup.py の時間が減り、効果を測った数値で、ほかのファイルに広げるかを決められる。

## 要件
- R1: test_lineup.py のテストのうち、lineup.py の入口（`__main__`・引数の読み取り・環境変数 `CLAUDE_CODE_SESSION_ID`・終了コード・標準出力と標準エラー）を確かめるテストは、サブコマンドごと（next・hold）に 1 本以上 subprocess のまま残り、ほかのテストは、所要時間が減る形に変わる。変えたテストは、同じ入力に対して、変える前と同じ終了コードと出力を確かめる。
- R2: R1 の前と後で、test_lineup.py の所要時間と全量のテストの所要時間を、同じ機械で続けて測り、spec のディレクトリの evidence に残す。test_lineup.py の所要時間が減らないなら、R1 の書き換えを外す。

## 非目標
- test_lineup.py 以外のテストのファイルを書き換えること（効果を測ってから別の spec で決める）
- test_autopilot.py の `run` を変えること（37 ファイルが読む）
- lineup.py・autopilot.py・overnight.py のコードを変えること
- CI の回し方を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_lineup.py:23-26（line）
  - メモ: 同じプロセスで lineup.main を呼ぶ道具をこのファイルの中に置く。cwd・環境変数・stdout と stderr・SystemExit を、subprocess と同じ形の結果（returncode・stdout・stderr）にして返す
- 呼び出し元: plugins/spec-autopilot/tests/test_carry.py:11
  - メモ: test_carry.py・test_consent_adr.py・test_origin_wording.py・test_prototype_gate.py が test_lineup から line ほかを import する。line の返り値の形を変えない
- 呼び出し元: plugins/spec-autopilot/tests/test_consent_adr.py:6
- 呼び出し元: plugins/spec-autopilot/tests/test_origin_wording.py:7
- 呼び出し元: plugins/spec-autopilot/tests/test_prototype_gate.py:12
- 呼び出し元: plugins/spec-autopilot/tests/test_runlog.py:119
  - メモ: LINEUP（パス定数）だけを読み、自前の subprocess で起動する。LINEUP を変えない
- 手本: plugins/spec-autopilot/tests/test_lineup.py:1137-1154
  - メモ: sys.path.insert・import lineup・monkeypatch.setenv・monkeypatch.chdir で同じプロセスから呼ぶ既存のテスト
- 手本: plugins/spec-autopilot/tests/test_lineup.py:1172-1191
  - メモ: capsys で標準出力を読む既存のテスト。lineup.py:317-329 の main は変えない
- 同じ入力: CLAUDE_CODE_SESSION_ID
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_origin_wording.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_runlog.py -q -n auto

## 変えない挙動
- lineup.py の挙動: plugins/spec-autopilot/tests/test_lineup.py
- test_lineup から import するテスト: plugins/spec-autopilot/tests/test_carry.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: test_lineup.py だけを変えるので、全量のテストの時間は一部しか減らない。CLI を subprocess で呼ぶ残りのテスト（test_autopilot.py の run を読む 37 ファイル）は、効果を測ってから別の spec で決める
- 運用: 人は今までどおり spec を承認する。開発者は今までどおり pytest でテストを回す
  - 人の発言: 「段ごとの時間の内訳を測って改善を模索して」
- 普通のやり方: CLI のテストは、入口を確かめる少数の end-to-end のテストと、main を同じプロセスで呼ぶ多数のテストに分ける（pytest の capsys・monkeypatch で標準出力と環境変数を扱う。https://docs.pytest.org/en/stable/how-to/capture-stdout-stderr.html）
- 過去: docs/adr/2026-11-26-test-time.md で「テストの CLI を同じプロセスで呼ぶ」を、入口の確かめが抜けるとして退けた。利用者はこの会話で進めると決めた
- 前提: 同じプロセスで呼ぶ案は、入口の確かめが抜けるとして退けてある
  - path: docs/adr/2026-11-26-test-time.md:15
- 前提: test_lineup.py は lineup.py を `subprocess.run([sys.executable, LINEUP, ...])` で起動し、環境変数 CLAUDE_CODE_SESSION_ID と git の identity を渡す
  - path: plugins/spec-autopilot/tests/test_lineup.py:23-26
- 前提: lineup.py の main は argv を受け、サブコマンドの関数の返り値を終了コードにする。lineup.py は環境変数 CLAUDE_CODE_SESSION_ID を読む
  - path: plugins/spec-autopilot/scripts/lineup.py:317-329、plugins/spec-autopilot/scripts/lineup.py:250
- 前提: lineup.py は終了を `sys.exit(<文字列>)` でも行う。SystemExit の code が文字列のとき、subprocess では returncode は 1 で、文字列は標準エラーに出る
  - path: plugins/spec-autopilot/scripts/lineup.py:308、plugins/spec-autopilot/scripts/out.py:23-24
- 前提: 今の test_lineup.py は 104 件で、`-n auto` で 84.83 秒
  - コマンド: `.venv/bin/python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py -q -n auto` → 104 passed in 84.83s

## 作り方
この spec の ADR のとおり、入口のテスト以外は lineup.py の main を同じプロセスで呼ぶ。test_lineup.py の中に、lineup.main を同じプロセスで呼ぶ道具を置く。道具は、cwd を一時的に移し、環境変数を monkeypatch と同じ形で差し替え、標準出力と標準エラーを取り込み、SystemExit を終了コードにして（code が None なら 0、整数ならその値、文字列なら 1 にして文字列と改行を標準エラーに足す）、subprocess.run の結果と同じ欄（returncode・stdout・stderr）を返す。line は今の名前と返り値の形のまま、この道具を使う。入口のテスト（next・hold のサブコマンドごとに 1 本以上）は subprocess のまま残し、`line_subprocess` のような名前で分ける。lineup.py が import の時点で読む値があれば、同じプロセスで呼ぶ前に読み直す形にするか、そのテストを subprocess に残す。

前と後の時間は、書き換えの前の commit と後の commit で、test_lineup.py と全量を同じ機械で続けて測り、evidence/R2.txt に `$ <コマンド>` と出力を残す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | test_lineup.py の中に同じプロセスで main を呼ぶ道具を置き、line をそれに替え、サブコマンドごとの入口のテストを subprocess のまま残す | 全部 |
| R2 | 前と後の commit で test_lineup.py と全量を続けて測り、evidence に残す。減らなければ書き換えを外す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 変えた test_lineup.py と、test_lineup から import する 5 ファイルを回す。subprocess のまま残ったテストを数える | 全部通り、next と hold のそれぞれに subprocess のテストが 1 本以上残る |
| R2 | 手元で実物 | 前と後の commit で、test_lineup.py と全量を同じ機械で続けて測る | evidence に前と後の時間があり、test_lineup.py の時間が減っている（減らなければ書き換えが外れている） |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-01-faster-runs
- 親の要件: R3、R4
- 想定する脅威: 事故（同じプロセスで呼ぶとき、テストの間で環境変数・cwd・モジュールの状態が漏れて、別のテストの結果を変える）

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
