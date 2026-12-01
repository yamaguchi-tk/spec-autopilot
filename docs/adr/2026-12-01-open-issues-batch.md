# ADR: 開いている Issue 11 件を、読み手ごとの局所の直しとして 1 本の目的の spec にまとめ、3 つの子に分けて回す

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-open-issues-batch

## Context
CLAUDE.md の 3 段目（hook・判定を変える、複数の部品にまたがる）に当たる開いた Issue が 12 件ある（#199・#187・#165・#154・#84・#70・#62・#44・#42・#41・#36・#24）。1 件ずつ spec にすると人の承認が 12 回要る。人は「目的の spec でまとめて」と頼んだ。

着手の前に今の main（4ec1129）を読み、次が分かった。

- #41 は PR 87 で直っている（state.json の `after` は依る spec のディレクトリ名だけ。scripts/lineup.py:10）。この spec からは外す
- #62 のうち `--goal` は `CLI lint` が受けている（scripts/autopilot.py:971）。残りは、まとめて承認のときに前に並ぶ spec の分だけ
- #154 のうち 1 と 3 は PR 203 で直っている（references/after-pr.md の 6、commands/autopilot.md の C の 5）。残りは 2 と 4
- 残りの 11 件は、どれも 1 つの読み手（関数か文書の 1 節）の中で直せる。ただし scripts/autopilot.py は 1493 行で、1500 行の目安まで 7 行しかない

## 選択肢
1. 目的の spec 1 本にまとめ、変えるファイルの塊で 3 つの子に分ける。子 1 は待ち・デプロイ・Stop hook の読み手（deploy.py・stages.py・overnight.py・hooks/stop.py）、子 2 は承認・lint・作り直しの文（autopilot.py・rootcause.py・premises.py・advisor_approval.py）、子 3 は人の発言の数え方と done の後と変異の印（transcript.py・stop.py の記録・commands/autopilot.md・評価役の定義）。各 Issue は、その読み手の中だけで直す
2. Issue ごとに 11 本の spec にしてまとめて承認する: 人が子を全部見る形で、人の読む量と承認の回数が増える。人は目的の spec を頼んだ
3. 読み手ごとに散った規則（qa.md のコメントの外し方、デプロイの起点の言い方、ERROR の文の起点の言い方）を 1 つのモジュールに寄せてから直す: 11 件の直しより大きな作り替えになり、子が L になる
- 価値観で退けた: 読み手を 1 つにまとめる共通の層を先に作る（今の Issue のどれも求めていない。YAGNI）

## Decision
1 を選ぶ。子は依る spec を持たず、子 1 → 子 2 → 子 3 の順に 1 本ずつ回す（子 2 と子 3 はどちらも hooks/stop.py に触れうるので、順に main へ入れて取り込み直す）。

各 Issue の直し方:

- #199: deploy.stage_failures の qa.md を、ほかの読み手と同じく `COMMENT_BLOCK` で外してから行に割る
- #44: stages.check にデプロイの起動が「なし」かを渡し、デプロイ後の要件の ERROR の文を「マージの記録」「マージの前」に分ける
- #42: overnight.poll の ci で、gh の `no checks reported` を run 0 本（待ち続ける）として扱う。exit の意味は変えない
- #70: hooks/stop.py の judge が UnreadableAwaits を見分け、ファイル名と行番号と「行を消さずに block で人に戻す」を出す
- #62: `CLI lint` に `--queue` を足し、approve --queue と同じく前に並ぶ spec の分を足して夜通しの前提を見る
- #84: 照合の ERROR の文の「init の時点の commit」を「照合の起点の commit」にし、依る spec の着手では起点が依る spec の先端であることを言う
- #154 の 2: 承認のときに「## 要件と作り方」の満たすかの列を state.json に控え、相談役の承認し直しで `全部` から `一部` に動いた要件があれば人の返事を求める
- #154 の 4: rework と check の文を「## 作り方」の節と書き、「## 要件と作り方」は直さないと言う
- #24: rework の ADR に足りない行があるときも、要件の文で退けた行ごとの park のコマンドを続けて出す
- #187: Stop hook が数えた発言の時刻を state.json に控え、done は読める transcript でその発言を判定し直す。走っていたかは subagent の transcript の行の時刻と meta.json の finished で決め、読む時点の mtime に依らない
- #165: done の後に、人が頼んだ直しの中で main が推奨つきの問いを 1 つ出したときは、「推奨で」「OK」をその問いへの答えとする。報告への返事は今までどおり相づちとして扱う
- #36: 評価役は `git apply --check` が通ってから印を書く。main は、`-R --check` が通らず patch の対象のファイルに HEAD との差分も無い印を「当たっていない」として消し、評価役を回し直す

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（どの Issue も、今の部品が人か agent に誤った案内・誤った件数・誤った block を返すもので、部品を外すと止める側の判定も消える）
- 退けた: 入力の約束を変える（qa.md・awaits.jsonl・gh の出力・ADR の形は、ほかの読み手と人が使っていて、形を変えると今の spec と記録が読めなくなる）
- 退けた: 設計を変える（選択肢 3。散った規則を 1 つに寄せても、各 Issue の誤りは読み手ごとの案内の文・判定の入力・件数の決め方にあり、寄せただけでは 1 件も消えない。結局 11 か所を直すことになる）

## Consequences
- 人の承認は親の 1 回で、子は相談役 2 段で承認する
- autopilot.py は 1500 行の目安の手前なので、子 2 は直しの前に、変える関数を下の層に移す（挙動を変えない別の commit）
- #187 の直しは、Stop hook と done の両方と state.json の欄にまたがる。前の版の state.json（控えの欄が無い）は、今までどおり記録と数え直しの大きい方を出す
- #41 は直っているので、閉じるかは人に聞く
