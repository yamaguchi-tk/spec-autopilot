# 自走の範囲の値が決まった 3 つのどれでもない spec を、新しい合意の承認の前に断る

## 要点
- できあがるもの: `- 範囲:` の値が「PR まで」「マージまで」「マージ・デプロイ・QA まで」のどれとも完全に一致しない spec を、`lint` と新しい合意の `approve` が断り、直し方を出す
- できないこと: 承認済みの spec の範囲は直さない（lock・check・merge・qa は今までどおり動き、決まった値でない範囲は「PR まで」と同じに扱う）
- 例: `- 範囲: マージ・デプロイ・QA まで（デプロイしないと確かめられない）` と書いた spec に `lint` を打つと、範囲の行を名指しして、説明を別の行に移して 3 つのどれかだけを書くよう出る

## 目的
PR 505〜507 で、範囲が「マージ・デプロイ・QA まで」の spec は、デプロイを待たない書き方では承認できないようにした。その最後の QA で、範囲の行に説明を付けるとこの検査が外れることが再現した。人が広い範囲を許したつもりで承認した spec が、デプロイの検査を受けずに通り、自走は「PR まで」で止まる。この食い違いを、承認の前に見せて直させる。

## 課題
- `scope_of` は範囲の行の値をそのまま返し、`deploy_line_errors`・`check`・`merge`・`qa` は完全一致で比べる
- 再現: `- 範囲: マージ・デプロイ・QA まで（デプロイしないと確かめられない）`、`- デプロイの起動: なし`、空の `- デプロイの確かめ:` の spec で approve・lock・check を打つと rc 0 になり、check が `done_at` を記録する（「PR まで」と同じ扱い）。merge は「自走の範囲が…なので merge しない」で rc 1
- 今の形の spec での実例はまだ無い。古い形の spec では、説明付きの範囲の行が 5 件あった
- `plugins/spec-autopilot/README.md` の流れの 6 は「評価役が QA で qa.md を書き、qa が…」の順で、`commands/autopilot.md` の 5 の 2（先に `qa` を打ち、`qa.md` が無いと出たら QA 役を起動し、もう一度 `qa`）と食い違う

## 期待する動作
- B1: `- 範囲:` の行が無い・空・3 つのどれとも完全に一致しない spec に `lint` と新しい合意の `approve`（`--by human`・`--by-advisor`）を打つと、範囲の行を名指しし、3 つの値と、説明は別の行に書くことを出して rc 1 で断る。approve は承認を記録しない。3 つの値のどれかなら、この検査では止まらない
- B2: 承認済みの合意のままの spec（範囲に説明付き）は、承認し直し・lock・check・merge・qa がこの検査で止まらず、今までと同じに動く
- B3: README の流れの 6 が、先に `qa` を打ち、`qa.md` が無いと出たら評価役が QA で書き、もう一度 `qa` を打つ順で書かれ、`commands/autopilot.md` の 5 の 2 と食い違わない

## QA 方法
- B1: 一時の git repo に、範囲の行が無い・空・説明付き・決まった 3 つの spec を作り、`lint` と `approve --by human`・`--by-advisor` を打って、rc・出力・state.json を見る
- B2: 一時の git repo で、決まった値で承認・lock した後に範囲の行に説明を付け、承認した合意の sha を今の spec に合わせ、承認し直し・lock・check・merge・qa を打って、この検査の ERROR が出ないことを見る
- B3: README と commands/autopilot.md を読み比べる

## 先に決めること
- D1: 3 つの値は完全一致だけを通す。説明付きの値を前方一致で読んで通す案は取らない（影響が大きい: 判定。読み方を 2 つ持つと、check・merge・qa と食い違う所が残る）
- D2: 止めるのは lint と新しい合意の approve だけにし、`deploy_line_errors` と同じ置き方にする（影響が大きい: 使い勝手。承認済みの spec を途中で止めない）
- D3: 範囲の行が無い・空の spec も断る（影響が大きい: 判定。今は check が黙って「PR まで」と同じに扱い、人が広い範囲を許したつもりでも PR で止まる。観測した失敗は説明付きの値だけだが、無い・空は同じ食い違いで、同じ 1 か所の比べで断れる。取らなかった案: 無い・空を今までどおり「PR まで」と読む）

## 自走の範囲
- 範囲: PR まで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（手元のテストの fixture で lint・approve・lock・check を打てることを、既存のテスト `test_deploy_lines.py` の構成で確かめた。ログインも許可も要らない）

## 要件
- R1: `## 自走の範囲` の `- 範囲:` の行が無い・空・「PR まで」「マージまで」「マージ・デプロイ・QA まで」のどれとも完全に一致しないとき、`lint` は、範囲の行を名指しし、3 つの値と、説明は別の行に書くことを含む ERROR を出して rc 1 で終わる。断る例: 説明付き（`マージ・デプロイ・QA まで（…）`）、空白の無い `PRまで`、`**マージまで**`、バッククォートで囲んだ値、範囲の行が節の外にだけある。3 つの値のどれかなら（行末の半角の空白とタブは落として比べ、全角空白は断る）、この ERROR は出ない。範囲の行が節に 2 つあるときは、今と同じく最初の行で比べる（最初が説明付きなら断り、最初が決まった値なら通す）。行末の全角空白のような見えない文字で外れたと分かるように、ERROR には読んだ値をエスケープして出す（評価役の low の指摘）。
- R2: R1 と同じ spec に、新しい合意の `approve`（`--by human`・`--by-advisor`）を打つと、R1 と同じ ERROR で rc 1 になり、phase は building にならない。
- R3: 承認した合意の sha が今の spec と同じとき、範囲に説明の付いた spec の承認し直し・lock・check・merge・qa の出力に R1 の ERROR は出ず、今までどおり動く（check は「PR まで」と同じに done を記録し、merge は範囲を理由に断る）。
- R4: README の流れの 6 は、先に `qa` を打ち、`qa.md` が無いと出たら評価役が QA で書き、もう一度 `qa` を打つ順で書く。
- R5: 文書の字数は今の上限（`tests/context-budget.json`）に収まる。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_scope_value.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_scope_value.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_scope_value.py -q -k r3`（前から通る）
- R4: なし（文書の順番。評価役が commands/autopilot.md の 5 の 2 と読み比べる）
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py -q`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_scope_value.py、plugins/spec-autopilot/tests/test_context_budget.py、plugins/spec-autopilot/tests/context-budget.json、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 承認済みの spec の範囲の読み替え（説明付きの値を広い範囲として扱うこと）
- 範囲のほかの行（QA の環境・書き込み先）の値の検査

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:104（`scope_of`）、:125（`deploy_line_errors`。同じ置き方の手本）、:141（`cmd_lint`）、:192〜197（`cmd_approve` の新しい合意だけに足す検査）
- 範囲を読む別の場所（変えない）: plugins/spec-autopilot/scripts/autopilot.py:358（check の pr_only）、:460（merge）、:643（qa）
- 変える: plugins/spec-autopilot/README.md の流れの 6（今 2,878 字〔`len` で数えた〕・上限 2,879 字。順番を書くと十数字増えるので、同じ項の重なる語を削って収める）
- 着手前の確認: 開いている PR・Issue と、リモートのブランチの名前に、同じ内容のものは無かった（2026-12-18）
- 手本: plugins/spec-autopilot/commands/autopilot.md の「5. マージの後」の 2
- 手本のテスト: plugins/spec-autopilot/tests/test_deploy_lines.py
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_scope_value.py plugins/spec-autopilot/tests/test_deploy_lines.py plugins/spec-autopilot/tests/test_min_qa.py plugins/spec-autopilot/tests/test_goal_loop.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_human_work.py plugins/spec-autopilot/tests/test_summary_section.py plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_runs_human_forms.py -q`（既存の fixture の範囲の値は、test_min_fixtures.py:35・test_goal_loop.py:95・test_summary_section.py:20・:89・test_runs_human_forms.py:154・:211 とも 3 つの値のどれかで、test_min_lint.py:14 は節ごと消して ERROR を待つので、新しい検査で落ちない見込み）

## 制約
- 想定する脅威は事故と見落としだけ（書き手が説明を付けて検査を外すこと）。わざと外す書き手は対象にしない
- この repo は公開しているので、業務の repo 名と個人のパスを書かない
- 予算: 90 分
