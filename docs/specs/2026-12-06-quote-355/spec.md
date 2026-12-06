# 反証探しの Stop hook が、かぎ括弧・コードの中の「推奨」で止めないようにする

- ADR: docs/adr/2026-12-06-quote-355.md

## 目的
人の発言（順に）:「1,2　は実施」「順次実施して」「特段予定通りだったら自律で進めて」。直す Issue は #355。

観測した事実: 反証探しの Stop hook（`counter_evidence_demand`）は、最後の返事に「推奨」の語があれば止める。2026-12-06 に、推奨も問いも無い報告の返事が 3 回止まった。当たったのは「「非推奨」の中の「推奨」は数えない」のように、語をかぎ括弧で引いただけの文だった（Issue #355）。1 回あたり約 2〜3 万トークン・1〜2 分かかる。

できあがったら、「推奨」の語をかぎ括弧かコードで引いただけの返事は止まらず、かぎ括弧とコードの外で「推奨」を書いた返事は今のとおり止まる。

## 要件
- R1: 最後の返事の「推奨」の語が、どれも「」・『』の中か、`` ` `` で囲んだ中か、``` のブロックの中にあり、問いの行が無いとき、Stop hook は反証探しを求めない。
- R2: 最後の返事に、「」・『』・コードの外の「推奨」の語（「非推奨」の中のものを除く）があるとき、Stop hook は今のとおり反証探しを求める。

## 非目標
- 問いの行の条件を変えること
- 勧める形（`推奨:`・`（推奨）` など）だけを数えるように絞ること（docs/adr/2026-12-06-quote-355.md）
- 反証探し役の起動済みの判定と、2 回押し返した後に放す判定を変えること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py:547-562（counter_evidence_demand）
  - メモ: 558 行の `re.search("(?<!非)推奨", body)` の前に、かぎ括弧とコードの中身を除く
  - メモ: 14 行のモジュールの docstring と、548 行の counter_evidence_demand の docstring の止める条件の書き方も合わせる
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 33 行の止める条件の書き方を合わせる。README は字数の上限ちょうどなので、同じ行を削って上限の内に収める
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:439
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/transcript.py:174-185（question_lines）
  - メモ: 行頭の ``` でコードブロックを切り替える読み方を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_counter_evidence.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- 問いの行がある返事は止める: plugins/spec-autopilot/tests/test_counter_evidence.py::test_stop_demands_counter_evidence_for_a_well_shaped_question_in_a_recorded_session
- 「非推奨」の中の「推奨」だけなら止めない: plugins/spec-autopilot/tests/test_counter_evidence.py::test_stop_does_not_demand_counter_evidence_when_the_only_recommend_word_is_inside_deprecated
- 「推奨は」「（推奨）」「推奨:」は止める: plugins/spec-autopilot/tests/test_counter_evidence.py::test_stop_still_demands_counter_evidence_for_recommend_forms_other_than_deprecated

## 前提
- 目的に届く: Issue の 3 回の返事は、案 A の条件では止まらない。同じ日に別のセッションで止まった本物の推奨は、案 A の条件でも止まる
- 運用: なし（判定を直すだけ）
- 普通のやり方: なし（この plugin の hook の中の語の数え方で、外の慣行は当たらない）
- 前提: 今の条件は、かぎ括弧で囲んだ「推奨」も数える
  - コマンド: `python3 -c 'import re; print(bool(re.search("(?<!非)推奨", "「非推奨」の中の「推奨」は数えない")))'` → True
- 前提: 2026-11-29〜12-05 の、人の発言の直前の返事 971 件で、今の条件が語だけで止めた返事は 117 件、案 A は 113 件。案 A が外した 4 件はどれも人に推奨を出した返事ではなく、本物の推奨の見落としは 0 件だった
  - 未確認: 測った記録は手元の transcript で、repo の外にある。本物か引用かの判定は 1 人の判断
- 前提: 案 B（勧める形だけを数える）は語だけの止まりを 90 件に減らすが、7 日分で本物の推奨を約 7 件見落とす（表の行の中・見出しの中・相談役の推奨を示す文）
  - 未確認: 上と同じ記録による
- 前提: 止める条件は stop.py の 558 行の 1 か所だけで、ほかに同じ正規表現の写しは無い
  - path: plugins/spec-autopilot/hooks/stop.py:558
- 過去: Issue #355 を直す PR・spec は無かった（gh pr list --search 355、docs/specs の git grep で確かめた）

## 作り方
stop.py に、本文から ``` のブロック（行頭の ``` で切り替える）、1 行の中の `` `...` ``、「」・『』の中身（入れ子を数え、行ごとに数え直す）を除いた文を返す関数を足し、558 行の `re.search("(?<!非)推奨", ...)` にその文を渡す。問いの行の条件（`transcript.question_lines(body)`）は元の本文のまま読む。stop.py の 14 行と README の 33 行の止める条件の書き方を合わせる（docs/adr/2026-12-06-quote-355.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | かぎ括弧とコードの中身を除いてから「推奨」を探す | 全部 |
| R2 | 除いた後の文で、今と同じ `(?<!非)推奨` を探す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | Issue の再現の文（「非推奨」の中の「推奨」は数えない）・`` `推奨:` `` の説明・``` の中の `推奨:` だけを最後の返事にした transcript で、stop.py を回す | base では反証探しを求め、tip では求めない |
| R2 | 手元で実物 | かぎ括弧の外の「推奨は」「（推奨）」「推奨:」と、かぎ括弧の中と外の両方に「推奨」がある返事の transcript で、stop.py を回す | base でも tip でも反証探しを求める |

- 目的の確かめ: マージ後（次の数本のセッションで、語を引いただけの報告で反証探しが求められないことを見る）

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ。返事を書くのは main 自身なので、敵対的な入力は考えない。除きすぎると本物の推奨を止めなくなる（止める側に倒すため、閉じていないかぎ括弧・``` は、そこから先を除かない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の transcript と、この worktree の plugin
- QA の書き込み先: 手元の一時のファイルと、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
