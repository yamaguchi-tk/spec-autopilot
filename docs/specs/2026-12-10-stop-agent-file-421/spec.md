# Stop hook の待ちの判定が、別の session id の側にある agent の記録を読む（#421）

- ADR: docs/adr/2026-12-10-stop-agent-file-421.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「根本的に修正して」。直す Issue は #421。

Stop hook の待ちの判定（plugins/spec-autopilot/hooks/stop.py の `wait_state`・`_running`）は、裏で走る agent の記録を、今の transcript と同じ session id のディレクトリだけで探す。host は同じ agent の記録を、複数の session id のディレクトリに写すことがある。今は、記録が別の側にだけあると「待ち中なし」になり、待ちの timer を求めずに turn を止める側の判定に進む。anomalies（transcript.py）は #207 で別の側も探すようにしたが、自分の側を先に読み、無ければ名前順の先頭を読むので、古い写しを読みうる。

できあがったら、記録がどの側にあっても、写しがいくつあっても、Stop hook と anomalies が同じ 1 つの規則で、host が書いた中身がいちばん新しい記録を読む。写しで判断がつかない形では、Stop hook は待つ側に倒れる。

## 要件
- R1: 裏で起動した agent の、中身がいちばん新しい jsonl（同じ project の全 session id の `<session>/subagents/` にある同じ名前の写しのうち、いちばん大きいもの。大きさが同じなら更新が新しいもの、それも同じなら path が後のもの）が更新したばかりで、終わっていない（R4 の終わった時刻が無い）とき、`wait_state` は None 以外（timer が無ければ "timer"）を返す。記録が別の側にだけあるとき、自分の側に古い写しがあり別の側が新しいとき、別の側に写しが 2 つ以上あり名前順の先頭が古いとき、古い中身を後から写した写しの更新がいちばん新しいときを含む。
- R2: 記録が同じ session id の側だけにあるとき（走っている・jsonl が古い・起動より後の finished がある・interim の知らせが最後に届いた・どこにも無い・meta.json が無いか読めないのに jsonl が新しい）の `wait_state` の結果は今と同じにする。別の側にあっても、同じ形なら同じ値にする。
- R3: 自分の側に記録の無い agent が 1 本の transcript に多くあっても（手元の最大は 225 個）、1 回の `wait_state` と、1 回の anomalies の走査が、同じ project の記録を探す glob は 1 回だけにする。
- R4: agent の終わった時刻は、R1 と同じ規則で選んだ meta.json（同じ名前の写しのうちいちばん大きいもの）が finished のとき、それと中身が同じ meta.json の写しのうち、更新がいちばん古いものの時刻にする（写した時刻で終わった時刻をずらさない）。起動・再開より前の時刻と、interim の agent は終わっていないとみなす。Stop hook と anomalies はこの同じ終わった時刻を使う。
- R5: anomalies（`autopilot.py anomalies`・Stop hook の異常の知らせ・done・block）は、R1 と同じ中身がいちばん新しい jsonl の行と R4 の終わった時刻で、裏の agent が走っていたかを決める。記録が自分の側だけにあるときの件数は今と同じにする。

## 非目標
- anomalies の窓・poll・agent の種類の数え方（#207 で直した）
- 待ちの記録・承認の記録の探し方（overnight.py の launches、advisor_approval.py。session id で探す別の用途）
- 見回り役（watch.py）の静かさの判定（起こし直しを決める別の判定で、観測した失敗が無い。後続の Issue にする）
- 版数を上げること（版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/transcript.py:341-347（_agent_file）
  - メモ: 同じ project の `*/subagents/agent-*` を st ごとに 1 回だけ glob した索引（名前 → 写しの path の一覧）から、R1 の規則（いちばん大きい写し）で path を返す。stat は問われた名前の写しだけに当てる。自分の側を先に読む分岐と名前順の先頭はやめる（R1・R3）
- 変える: plugins/spec-autopilot/scripts/transcript.py:350-363（_finished_at）
  - メモ: R1 と同じ規則で選んだ meta.json が finished なら、中身が同じ写しのうちいちばん古い mtime を終わった時刻にする（R4）
- 変える: plugins/spec-autopilot/hooks/stop.py:369-379（_running）
  - メモ: `transcript._finished_at` と、`transcript._agent_file` の jsonl の mtime で決める。選んだ meta.json が無いか読めないときは今と同じく走っていないとする（探し方と終わりの判定を 1 つにする）
- 変える: plugins/spec-autopilot/hooks/stop.py:382-404（wait_state）
  - メモ: transcript.py に st を作る関数を 1 つ置き、anomalies と同じ形（subagents・project・interim・started）を 1 回作って `_running` に渡し、索引を使い回す
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:484
  - メモ: main（Stop hook）が、止める理由があるときに wait_state を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:371
  - メモ: _last_row（anomalies）が _agent_file で jsonl を読む
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:384-402
  - メモ: _alive（anomalies）が _finished_at と _last_row を使う
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:386
  - メモ: launches は session id で記録を探す（別の用途。変えない）
- 別の実装: plugins/spec-autopilot/scripts/watch.py:128
  - メモ: 見回り役の quiet は、同じ session id の側の jsonl の更新時刻で静かさを見る（変えない。非目標）
- 同じ入力: subagents、meta.json
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_json_recursion_410.py plugins/spec-autopilot/tests/test_json_recursion_410_3.py plugins/spec-autopilot/tests/test_anomalies.py -q -n auto

## 変えない挙動
- ps が読めないときは、同じ turn の timer だけで放す: plugins/spec-autopilot/tests/test_autopilot.py::test_wait_state_asks_for_a_timer_when_processes_cannot_be_read
- 予算を過ぎたら止める側に倒す: plugins/spec-autopilot/tests/test_stop_bounds.py::test_wait_state_falls_to_the_stopping_side_when_the_budget_has_passed
- anomalies は別の session id の記録を読む: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_reads_the_subagent_record_kept_under_another_session_id
- anomalies は別の session id の finished の meta.json を読む: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_reads_the_finished_meta_kept_under_another_session_id

## 前提
- 目的に届く: R1・R4 で、記録がどの側にあっても Stop hook が走っている agent を待つ。R5 で anomalies も同じ記録を読む。R2 で今の判定を保ち、R3 で予算の中に収める
- 運用: なし（コードの直しだけ）
- 普通のやり方: 同じ入力を読む探し方と判定は 1 か所にまとめる（出典: 利用者の CLAUDE.md の設計原則の DRY）
- 過去: #207（PR 428）で、anomalies に `_agent_file` を足した。Stop hook の判定は範囲の外にして #421 にした（`gh issue view 421` で確かめた）
- 前提: Issue の再現の手順で、今のコードの `wait_state` は None を返し、同じ記録を同じ session id の側に置くと "timer" を返す
  - コマンド: `python3 repro421.py <worktree>` → Issue の手順 1〜3 を組んだ script で、別の id の側は None、同じ id の側は timer
- 前提: 1 つずつ glob すると、Stop hook の予算（BUDGET_SEC の 20 秒）の半分を超えうる。project の記録をまとめて 1 回 glob すれば 0.05 秒ほどで済む
  - コマンド: `python3 glob421.py` → 手元でいちばん大きい project（session のディレクトリ 379 個）で、無いファイルの glob 1 回が 0.026 秒
  - コマンド: `python3 count421.py` → 手元の transcript 14,993 本で、自分の側に meta.json の無い裏の agent は 1 本あたり最大 225 個（1 つずつ 2 回 glob すると約 12 秒）
  - コマンド: `python3 both421.py` → 索引に使う `*/subagents/agent-*` の glob は、いちばん遅い project（6,042 ファイル）で 0.033 秒
  - path: plugins/spec-autopilot/hooks/stop.py:54（BUDGET_SEC）
- 前提: 同じ名前の jsonl の写しが 2 つ以上の session id の側にあることは多く、自分の側を先に読む規則や名前順の先頭では、古い写しを読む形が手元にある（後から数えた件数で、Stop hook が回った時点の取り違えは測っていない）
  - コマンド: `python3 both421.py` → jsonl の名前が 2 つ以上のディレクトリにある組 1,953、うち更新時刻が 1 秒より違う組 1,953
  - コマンド: `python3 both421b.py` → 起動した transcript の自分の側に写しがあり、別の側の写しのほうが 1 秒より新しい起動 2,982 件。自分の側に無く、別の側に 2 つ以上あり、名前順の先頭が古い起動 30 件
- 前提: jsonl は追記だけで、写しは写した時点の中身なので、いちばん大きい写しが中身もいちばん新しい。更新がいちばん新しい写しは、古い中身を後から写したものでありうる
  - コマンド: `python3 meta421b.py` → jsonl の 1,953 組すべてで、いちばん大きい写しがほかの全部を先頭に含む
  - コマンド: `python3 prefix421.py` → 2 つ以上のディレクトリにある jsonl の組 1,953 のうち、いちばん大きい写しの選び方とずれる組（更新がいちばん新しい写しが、ほかの写しを先頭に含まない組）1。その組は、226 行の写しの更新が 435 行の写しより新しい。更新時刻が同じ組 0
- 前提: meta.json も写される。写しの mtime は写した時刻になりうるので、終わった時刻に写しの mtime をそのまま使うと後ろにずれる
  - コマンド: `python3 meta421.py` → meta.json の名前が 2 つ以上のディレクトリにある組 162、うち中身が同じで更新時刻が 1 秒より違う組 1（finished）
  - コマンド: `python3 meta421b.py` → 中身が違う meta.json の組 161、うち finished と終わっていない写しが混ざる組 3。3 組とも、いちばん大きい写しを選ぶと finished の側
- 前提: Stop hook は `transcript` を import できる（今も scan と anomaly_notice で import している）
  - path: plugins/spec-autopilot/hooks/stop.py:249
  - path: plugins/spec-autopilot/hooks/stop.py:514

## 作り方
transcript.py の `_agent_file(st, name)` を、同じ project の `*/subagents/agent-*` を st ごとに 1 回だけ glob した索引（名前 → 写しの一覧）から、いちばん大きい写し（大きさが同じなら更新が新しいもの、それも同じなら path が後のもの）の path を返す関数にする（索引に無いときと、st に project が無いときは自分の側の path）。`_finished_at(st, agent)` は、同じ規則で選んだ meta.json が finished なら、索引の中で中身が同じ meta.json の写しのうち、更新がいちばん古いものの mtime を終わった時刻にする（起動・再開より前と interim は今と同じく None）。Stop hook の `_running` は、`wait_state` が 1 回作る st（subagents・project・interim・started）で `transcript._finished_at` が None で、かつ `transcript._agent_file` が返す jsonl の mtime が ALIVE_SEC の中なら走っているとする（選んだ meta.json が無いか読めないときは今と同じく走っていない）。ALIVE_SEC は transcript.py の 1 つを使う。探し方と終わりの判定は transcript.py の 1 か所になり、Stop hook と anomalies が同じ規則で読む。写しで判断がつかない形（中身が同じ finished が再開の前後で書かれた形など）では、終わった時刻が起動より前になり、Stop hook は待つ側に倒れて、jsonl が ALIVE_SEC を過ぎれば解ける。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | `_agent_file` が索引からいちばん大きい jsonl を返し、`_running` がそれで生きているかを見る | 全部 |
| R2 | 自分の側だけにあるときは、写しが自分の側の記録だけなので今と同じファイルを読む。meta.json が読めない形は今と同じ扱いを残す | 全部 |
| R3 | 索引を st ごとに 1 回だけ作る | 全部 |
| R4 | `_finished_at` が中身の同じ写しのうちいちばん古い mtime を返す | 全部 |
| R5 | anomalies の `_last_row`・`_alive` は同じ `_agent_file`・`_finished_at` を使う | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | Issue の再現の手順 1〜3 の transcript と記録を作り、`stop.wait_state` を呼ぶ。自分の側に古い写しがあり別の側が新しい形、別の側に 2 つあり名前順の先頭が古い形、古い中身を後から写した写しの更新がいちばん新しい形でも呼ぶ。同じ形で、止める理由のある spec の Stop hook（stop.py の decide）を回す | 別の側にあり中身が新しい 3 形は base で None、tip で "timer"。古い中身の写しの更新が新しい形は、大きい写しの mtime で決まる。Stop hook は tip で TIMER_HINT の block |
| R2 | 手元で実物 | 記録を同じ id の側だけに置いた 6 形（走っている・jsonl が古い・起動より後の finished・interim・無い・meta.json が無いか読めないのに jsonl が新しい）と、同じ 6 形を別の id の側に置いた形で `wait_state` を呼び、回帰テストを回す | 自分の側の 6 形は base と同じ値。別の側の 6 形は自分の側の同じ形と同じ値。回帰テストが通る |
| R3 | 手元で実物 | 自分の側に記録の無い agent を 200 個起動した transcript で `wait_state` と `autopilot.py anomalies` を回し、project の glob の回数と所要時間を数える | どちらも glob は 1 回で、agent は見つかる。所要時間を evidence に残す |
| R4 | 手元で実物 | 自分の側に終わっていない meta.json、別の側に起動より後の finished の meta.json（大きい方）を置き、jsonl を新しくして `wait_state` を呼ぶ。また、自分の側に起動より前の finished の meta.json、別の側に中身が同じで起動より後の mtime の写しを置き、jsonl を新しくして `wait_state` を呼ぶ。同じ形で、終わった後に人が話す transcript を anomalies で数える | 前の形は `wait_state` が None（終わっている）。後の形は "timer"（今の自分の側だけの形と同じ）。anomalies の承認後に人へ問いは、写しが無いときと同じ件数 |
| R5 | 手元で実物 | 自分の側に古い jsonl、別の側に新しい jsonl があり、agent が走る間に人が話す transcript を anomalies で数える | 走る間の発言を承認後に人へ問いに数えない（base は数える） |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（待ちの判定と異常の数えの取り違え）。敵対的に置いた記録は対象にしない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック:
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
