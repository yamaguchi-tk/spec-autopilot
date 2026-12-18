# autopilot の文書の写しと測れない規則を減らし、字数の上限を下げる

## 要点
- できあがるもの: 同じ規則の写しを 1 か所に寄せ、測れない規則を 1 か所に絞り、削った後の字数に合わせて字数の上限を下げた文書
- できないこと: 規則が守られるかは変わらない（コードの判定は変えない）。実装役の 6・評価役の 3 の作法は変えない
- 例: Fable を使えないときに Opus で起動し直す規則は fable-advisor の説明文だけに残り、commands/autopilot.md からは消える

## 目的
人の依頼「2−5も順次対応して」。2〜5 は、autopilot の見直しで出した直し方の案のうち、次の 4 つ。
- 2: A の写しを 1 か所に寄せる（正本 1 か所に残し、ほかは消すか指すだけにする。README の流れは commands を指すだけにする）
- 3: B の 1・2（同じ原因の high が続いたら設計を変える・QA で落ちた動作の原因を次の PR 本文に残す）を消すか 1 か所に絞る（測れない規則で、消しても結果は変わらないと考える）
- 4: B の 6（実装役の 6 と評価役の 3 の作法）の出どころを調べる。実例が無ければ 1 行に縮める
- 5: 削った後に字数の上限を下げる（散文がまた増えないように、上限で止める）

文書が字数の上限に貼り付き、機能を足すたびに散文を足して上限に合わせて削る、を繰り返している。読む量を減らし、また増えないようにする。

## 課題
- commands/autopilot.md は 3987/4000 字、README.md は 2873/2879 字で、上限に貼り付いている
- 同じ規則の写しがある: spec が要るかの判断（autopilot の説明文・autopilot.md の 1・spec の説明文・spec.md の 0）、Fable を使えないときの Opus での起動し直し（autopilot.md の 2・fable-advisor の説明文・README）、「起動時に model を渡さない」（agent 3 本の説明文・autopilot.md の 3）、README の「使い方」1〜6（autopilot.md の流れの写し）
- 測れない規則が複数か所にある: 「同じ原因の high が続いたら設計を変える」（autopilot.md の 4.2・5.3、README の 4）、「QA で落ちた動作は原因を確かめて次の PR 本文に残す」（autopilot.md の 5.3）
- 4 の調べた結果: 実装役の 6 の作法は、切り出す前の版（e4afa9cc の agents/autopilot-implementer.md:17-19）に「計測では、開いたまま 0 時をまたぐと印が前の日に付き、2 つのタブや同時に走らせたコマンドで先の記録が消えた。最大値から番号を決めた版では、削除の後に番号が使い回され、古い表示のタブの操作が別の項目を変えた」とあり、観測した失敗から足したもの。縮めない

## 期待する動作
- B1: 上の課題に挙げた写しが、正本 1 か所に寄り、ほかの場所からは消えるか正本を指すだけになる（main が毎回読む説明文と、それを読まずに動く command の本文の両方に要るものは、説明文を正本にする）
- B2: 測れない規則は、「同じ原因の high が続いたら設計を変える」を autopilot.md の 4.2 の 1 か所だけに残し、「QA で落ちた動作の原因を次の PR 本文に残す」は消す
- B3: 字数の上限（tests/context-budget.json）が、削った後の字数に合わせて下がり、上限と今の字数の差が小さくなる

## QA 方法
- B1: マージ後の main で、課題に挙げた 4 つの写しの語を grep し、正本の場所だけに残ること（ほかは指すだけ）を見る。commands/autopilot.md を通して読み、消した規則が無くても手順が通じるか（main が手順を追えるか）を読む
- B2: マージ後の main で「設計を変える」「設計を見直す」「PR の本文に残す」を grep し、autopilot.md の 4.2 だけに残ることを見る（docs/adr と docs/specs は過去の記録なので対象外）
- B3: マージ後の main で tests/context-budget.json の値と、test_context_budget.py の counts() の字数を並べ、全部のキーで、上限が字数以上で、差が決まった幅に収まることを見る。test_context_budget.py が通ることを見る

## 先に決めること
- D1: README の「使い方」の 1〜6 は消し、「手順は commands/autopilot.md」と指す 1 行にする。冒頭の段落・例・簡易な依頼の 1 行・block と resume の 1 行・記録と runs の段落は人向けに残す（影響が大きい: 人が最初に読む文書。取らなかった案: README を丸ごと残す。写しが増え続ける）
- D2: 字数の上限は、各文書と SessionStart の文は今の字数 + 100 字以下、合計は今の合計 + 300 字以下に下げる。上げるときは今までどおり JSON と PR 本文の理由で上げる（影響が大きい: 以後の文書の直しのたびに上限を上げる PR 本文の理由が要る。取らなかった案: 4000 字のまま。また上限まで増える）
- D3: 人に出す文の書き方（spec.md の 2 と autopilot.md の 6）は両方に残す。/spec と /autopilot はどちらも、もう一方を読まずに動くため（取らなかった案: 片方から指す。md の中の「読む」の指示の先に規則を置くことになり、CLAUDE.md の原則に反する）
- D4: 実装役の 6 と評価役の 3 は変えない（課題の 4 の調べた結果のとおり、観測した失敗から足したもの）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の worktree（マージ後の main）
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（grep と pytest だけで確かめられることを、今の main で試した。ログインも許可も要らない）

## 要件
- R1: commands/autopilot.md の字数（Python の文字数）は、3787 字以下になる（今の 3987 字から 200 字以上減る）。
- R2: plugins/spec-autopilot/README.md の字数は、2373 字以下になる（今の 2873 字から 500 字以上減る）。
- R3: tests/context-budget.json の各キーの上限は、test_context_budget.counts() のそのキーの字数以上で、各文書と SessionStart の文は字数 + 100 以下、合計（commands・agents・references の md の合計）は字数 + 300 以下になる。
- R4: B1・B2 の写しと規則の寄せ方は、評価役が文書を読んで確かめる（repo の決まりで、文書に語があるかだけを assert するテストは書かない）。commands/autopilot.md の節の番号（ruler.py と session_start.py が指す「6」など）は変えない。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_slim_prose.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_slim_prose.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_slim_prose.py -q -k r3`
- R4: なし（文書の文の有無は、repo の決まりでテストに書かない。評価役が読む）
- 守る: plugins/spec-autopilot/tests/test_slim_prose.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- hook・lint・check・approve の判定を変えること
- docs/adr と docs/specs の過去の記録を直すこと
- B の 3〜5（前提の確認・予約・別の会話の spec）を直すこと

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md（1・2・3・5.3）、plugins/spec-autopilot/README.md（使い方・前提と制限・4）、plugins/spec-autopilot/tests/context-budget.json
- 変えるかもしれない: plugins/spec-autopilot/tests/test_context_budget.py:60-63（上限が 4000・16000・800 以下かを見るテスト。下げた上限でも通る）
- 正本: spec が要るか → commands/spec.md の 0 と、spec・autopilot の説明文。Opus での起動し直し → agents/fable-advisor.md の description。model を渡さない → agent 3 本の description
- 節の番号を名指しする所: plugins/spec-autopilot/scripts/ruler.py:143（autopilot.md の 6）、plugins/spec-autopilot/hooks/session_start.py:13（autopilot.md のパス）
- README を読むテスト: plugins/spec-autopilot/tests/test_ci_workflow.py:87-92（「Python <版> 以上が要ります」の行）
- 着手前の確認: 開いている PR は無く、同じ内容のブランチも無かった（2026-12-18）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_slim_prose.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_ci_workflow.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q`

## 制約
- この repo は公開しているので、業務の repo 名と個人のパスを書かない
- 予算: 60 分
