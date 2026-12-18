# 範囲が「PR まで」で done になった spec を、Stop hook と起動の hook の対象から外す

## 要点
- できあがるもの: 範囲が「PR まで」の spec が check で done を記録した後は、HEAD が動いても Stop hook が turn を止めず、起動の hook も「続きのある spec」として出さない
- できないこと: すでに blocked のまま残った spec（手元の state.json）は直さない
- 例: 「PR まで」の spec が done になった worktree で別の commit を積んでも、Stop hook は check を打てと止めない

## 目的
人の依頼「C を直す」。C は、範囲が「PR まで」の spec が done の後も止め続ける不具合。終わった spec から抜けるために AI が `block` を打ち、その spec が blocked のまま残って、後の人の発言が `runs` にその spec の分として数えられる。人が進め方を見直すときに読む `runs` の数を正しくし、終わった spec で turn を止めないようにする。

## 課題
- check は「PR まで」の spec に `done_at` を記録するが、phase は building のまま残す（plugins/spec-autopilot/scripts/autopilot.py:381）
- Stop hook と起動の hook が読む `core.scan_specs` は phase だけを見て `done_at` を見ない（plugins/spec-autopilot/scripts/core.py:282）。HEAD が動くと、終わった spec でも Stop hook が check を打てと止める
- 発言を数える hook（plugins/spec-autopilot/hooks/user_prompt.py:39）は、すでに `done_at` の spec を除いており、判定が食い違う
- 実例: 業務の repo の「PR まで」の spec で、AI が理由「作業は完了済みで残りは無い」の block を打って抜けた。その spec は blocked のまま残り、0.2.11〜0.2.13 の人の発言 5 回が `runs.jsonl` にその spec の `prompt` の行として残った

## 期待する動作
- B1: 範囲が「PR まで」の spec が check で done を記録した後に commit を積んでも、その spec のために Stop hook は止めない
- B2: 同じ spec を、起動の hook は「続きのある spec」として出さない
- B3: done の前の「PR まで」の spec と、「マージまで」の building・merged の spec は、今までどおり Stop hook が止め、起動の hook が出す

## QA 方法
- B1: 一時の git repo で「PR まで」の spec を approve・lock・評価・check まで進め、別の commit を積んで Stop hook を動かし、出力が無いことを見る
- B2: 同じ repo で起動の hook を動かし、出力にその spec の名前が無いことを見る
- B3: 一時の git repo で、done の前の「PR まで」の spec と「マージまで」の spec に commit を積み、Stop hook が check を打てと止め、起動の hook が spec を出すことを見る

## 先に決めること
- D1: done の後に PR へ直しを積んでも、Stop hook はその spec で止めない（影響が大きい: 判定。done の後の直しは人の指示で進む作業で、止めると今回の不具合に戻る。取らなかった案: 「PR まで」の done でも phase を done に変える。check・resume・承認し直しが building を前提に読む所が多く、変える所が広がる）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（手元のテストの fixture で approve・lock・check と Stop hook を動かせることを、既存のテスト test_min_stop.py の構成で確かめた。ログインも許可も要らない）

## 要件
- R1: 範囲が「PR まで」で state.json に `done_at` がある building の spec は、HEAD に check の green が無くても、Stop hook の止める理由に入らない（その spec だけなら出力は無い）。
- R2: R1 の spec を、起動の hook（session_start.py）の出力の状態の行に出さない。
- R3: `done_at` の無い building の spec（「PR まで」を含む）と、merged の spec は、今までどおり Stop hook が止め、起動の hook が状態の行に出す。
- R4: 承認し直しか resume で `done_at` が消えた spec は、また Stop hook と起動の hook の対象になる。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_pr_only_done.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_pr_only_done.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_pr_only_done.py -q -k r3`（前から通る）
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_pr_only_done.py -q -k r4`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_pr_only_done.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 手元に blocked のまま残った spec の state.json を直すこと
- 「PR まで」の done で phase を done に変えること（D1）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/core.py:267（`scan_specs`）
- 読む側（変えない）: plugins/spec-autopilot/hooks/stop.py:88、plugins/spec-autopilot/hooks/session_start.py:41
- 同じ判定の手本: plugins/spec-autopilot/hooks/user_prompt.py:39（`done_at` で除く）
- `done_at` を書く・消す所: plugins/spec-autopilot/scripts/autopilot.py:223（承認し直し）、:381（check）、:427・:455（resume）
- 呼び出し元の無い関数: plugins/spec-autopilot/scripts/core.py:287（`active_specs`。grep で呼び出し元が 0 件）
- 着手前の確認: 開いている PR・Issue と、ブランチの名前に、同じ内容のものは無かった（2026-12-18）
- 手本のテスト: plugins/spec-autopilot/tests/test_min_stop.py、plugins/spec-autopilot/tests/test_min_fixtures.py（`green`・`stop_hook`）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_pr_only_done.py plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_driving_session.py plugins/spec-autopilot/tests/test_driving_session_forms.py plugins/spec-autopilot/tests/test_keep_going.py plugins/spec-autopilot/tests/test_session_start_errors.py plugins/spec-autopilot/tests/test_stop_idle_loop.py plugins/spec-autopilot/tests/test_stop_while_background.py plugins/spec-autopilot/tests/test_stop_background_status.py plugins/spec-autopilot/tests/test_runs_human_forms.py plugins/spec-autopilot/tests/test_scope_value.py -q`

## 制約
- 想定する脅威は事故だけ（終わった spec で止め続け、抜けるために block を打つこと）。state.json を意図して書き換える書き手は対象にしない
- この repo は公開しているので、業務の repo 名と個人のパスを書かない
- 予算: 60 分
