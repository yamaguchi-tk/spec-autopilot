---
description: 要件を人と壁打ちで詰め、要件・作り方・QA の方向性・制約・予算を 1 つの spec で 1 回合意したら、TDD 実装→レビュー→QA→PR 作成まで人に聞かずに進める。人に戻るのは合意した要件を満たす方法が無いときだけ。spec・ADR・QA の証拠を repo に残し、完了は script で機械的に検査する。
argument-hint: <やりたいこと>
---

# /autopilot

依頼: $ARGUMENTS

この本文の `CLI <sub> ...` は、`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/autopilot.py" <sub> ...` をそのまま実行することを指す（シェル変数に入れない。zsh では分割されない）。`NIGHT <sub> ...`（本文で `overnight.py <sub>` と書くものも）は、同じく `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/overnight.py" <sub> ...` を指す。`lineup.py <sub>` も同じく `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/lineup.py" <sub>` を指す。工程は 3 つで、人と話すのは A と B だけ（小さい修正〔大きさ S〕と、相談役 2 段が通した M で A・B を省く軽量フローは L）。

| 段 | 人 | 成果物 | 機械の検査 |
|---|---|---|---|
| A 壁打ち | 話す | （まだ無い） | なし |
| B 合意 | 1 回承認する | spec.md・ADR | `CLI lint`（誤りがあれば承認に進めない）→ `CLI approve` |
| C 自走 | 聞かない | tasks.md・コード・テスト・qa.md・PR | `CLI check`。通るまで Stop hook が turn を終えさせない |
| L 軽量フロー | 聞かない（A・B を省く。範囲は spec の `- 範囲:`） | spec.md・ADR と C と同じもの | `light.py approve`（M は先に相談役 2 段）→ `CLI check`（保護 path に触れたら止まる） |

ユーザーの CLAUDE.md の安全規則（インフラ操作の 1 操作ごとの確認など）は、この本文より優先する。

人に問う・示す文は、done より前のどの段でも `commands/spec.md` の「問いの書き方」を読んで従う。

## 0. 準備

`references/stages/prepare-a.md` を読む。

## A. 壁打ち

`references/stages/prepare-a.md` を読む。

## B. 合意

`references/stages/b-agree.md` を読む。

## C. 自走

ここからは人に確認しない。implementer と reviewer（評価役）の agent は、Agent の呼び出しに `run_in_background: false` を明示して前景で起動し、返ってきた結果をそのまま使う。background で起動して、ファイル・出力・commit を poll して待たない（shell のループ・sleep・待ちのスクリプトも使わない）（終わりの通知は前景の tool が終わるまで届かない）。前景を選べない環境（Claude Desktop など）で結果が `Async agent launched` で返ったら、ファイルを見に行かず、ほかの tool を呼ばずに turn を終える。Stop hook が起こし直しの timer を求めたときだけ、Bash で `sleep 900` を `run_in_background: true` で 1 本張って終える（これは待ちの例外で、poll ではない。Stop hook は、時計の上で生きている timer が 1 本でもあれば止めないので、agent ごとに張らない。待っている agent が残る間は、張った timer を止めない）。turn を終える時点で待っている agent が無ければ（次の agent を起動しない・done・block・wait・人への問いに進むときを含む）、前に張ってある timer を、その turn のうちに TaskStop で止める（止めないと、timer が切れるたびに何もしない turn が出る。timer の id が分からなければ止めずに進む）。timer の終わりの通知で起きたときに、待っている agent が無ければ、問いや報告を繰り返さずに turn を終える。ほかの Bash は前景で走らせ、長くかかるものは Bash ツールの `timeout` 引数（ミリ秒、最大 600000）を付ける（シェルの `timeout` コマンドは macOS に無い。background の Bash を待つ間は Stop hook が止める。例外は、下の 5 の `gh pr checks --watch` と、`references/after-pr.md` の `overnight.py await` だけ）。「続けてよいか」「どちらにするか」を聞かない。迷ったら、先に価値観（repo と利用者の CLAUDE.md の設計原則、spec・ADR の人の決定、目的・非目標）を読み、反する案は並べず退けた理由を 1 行だけ残し（ADR の `- 価値観で退けた:` の行かタスクのメモ。案の数をそろえるために案を作らない）、残る案が 1 つならその案で進み、理由を残す。残る案が複数なら、main が価値観で選んだ案の `推奨:`・`理由:`・`引いた決定:` の欄を、根拠に repo の事実（path:行・コード・引いた決定）があるときだけ `spec-autopilot:advice-checker` に 1 本で渡して反証を探させ（相談役は回さない。根拠が無ければ回さずに進む）、`判定: 反証なし` なら進む。反証ありなら、その要件だけ `overnight.py park` に積んで他を続ける。(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる）は、検証役が反証なしでも自走で決めず、その要件を park に積む。spec を根拠に決め、設計を変える決定だけ ADR に書き（spec の「作り方」の節も直してよい）、それ以外は tasks.md の該当タスクの下に `  - メモ: <決めたこと>` の行で残す。承認した spec を変える必要があるなら、1 つの要件だけなら `overnight.py park` でその要件を積んでほかを進め、どの要件も進められないときだけ `CLI block` で記録して「人に戻るとき」に進む（`CLI check` のエラー文と同じ使い分け）。

承認した「## 自走の範囲」の中の操作（範囲がマージ以上ならその PR のマージ、範囲に書いたデプロイの起動と確かめ・ロールバック、QA の書き込み先への書き込み）は、人に確かめずに進める（global の規則の、spec-autopilot の承認による例外）。範囲の外の操作（agent が自分で打つ `terraform apply` など）は実行せず、`overnight.py park` に積んで残りを進める（`references/after-pr.md`）。人がいる間にその場で確かめたいときだけ、`CLI wait <dir> --reason "<確認すること>"` を実行してから人に確かめる。wait の間は Stop hook が止めない。返事を受けたら `CLI resume <dir>` で戻る（返事の記録が無いと通らない）。

1. **計画**: tasks.md に `- [ ] T1: <やること> [R1, R2]` の形でタスクを書く。A の 0 で先頭に写した playbook のタスクは消さずに残し、R の番号が埋まっていることを確かめる。すべての要件をどれかのタスクが受け持つ（QA は 3 の評価役が行うので、タスクにしない）。新しく作る repo の M では、全要件 `[R1, R2, …]` を受け持つタスクを 1 つだけ書く（playbook のタスクがあれば、今のとおり先頭に残す）
2. **実装**: 実装役を起動する直前に、毎回 `NIGHT dispatch <dir> --task T<n>`（受け持たせるタスクの番号）で渡す時点の HEAD を記録する（直しで同じタスクを渡し直すときも打つ）。`NIGHT dispatch` が最後の行に出した名前の agent（既定は `autopilot-implementer`）を起動する（model は渡さない。渡すのは spec のディレクトリと受け持つタスクの番号だけ。実装役は spec 1 本につき 1 本で、tasks.md のタスクを全部渡す〔`NIGHT dispatch <dir> --task T1 --task T2 …`〕。S も既存の repo の M 以上も同じ。評価役の high の直しは、直すタスクの番号だけを渡して 1 本で直させる。同じ checkout で並行に書かせない）。main は書かない（既定の実装役は Sonnet 5.5 の effort high。spec-autopilot の repo の 5 本の spec で、effort low より実装の直後のレビューの high が少なかった〔effort high は 4 回だけで、直しの巡のみ〕。計測と数え方は spec-autopilot の repo の docs/adr/2026-11-25-implementer-default-high.md。high が 1 回出ると評価と直しが 1 巡増える。読み方で分かれる点と遊べない不具合は 3 の評価役が拾う）
   - テスト（既存の repo では spec の回帰テストと、足したテスト）が通ったら、ブラウザや CLI で触れるものなら「遊べます: <開き方>。評価を続けます」と 1 行だけ出す（問いではない。人はここから触り始められ、評価と直しは続ける）
3. **評価（QA とレビュー）**: 対象の repo に verify skill があれば（この spec のために作ったものを除く）、評価役の起動の prompt にそのパスを足し、`手元で実物` の確かめはその手順で行わせる（夜の QA の前と、想定外の失敗の後は、その Doctor を通すまで操作させない）。`NIGHT agent <dir> --role review` が出した名前の agent（既定は `autopilot-reviewer`）を起動する（渡すのは spec のディレクトリと差分の base・tip と、既存の repo では起動の前に main が実行した `CLI size <dir> --tip <tip>` の出力の 1 行と、下の観点だけ。評価役はこの「観点 8 の大きさ」で、要件の外の欠陥を探すかを決める）。評価役は、要件ごとに自分の検査スクリプトとヘッドレスのブラウザで動かして確かめ、要件ごとの結果の行と high を返す
   - 評価役を起動する前に、実装役が返るたびに `NIGHT handoff <dir> --task T<n>`（2 の dispatch と同じ番号）を、Bash の `timeout` を上限の 600000 ms にして実行する（判定が通ると、handoff が spec の `- 回帰テスト:` のコマンドを HEAD で最大 540 秒回し、sha・コマンド・終了コード・passed・failed・error の件数を state.json の handoffs の行の `regression` に残す。記録は判定と終了コードを変えない。行が無い spec には記録しない）。handoff は、最後の dispatch がまだ閉じていなければ、その時点から commit が増えたか（その時点が今の HEAD の祖先か）を見る。実装役の「commit した」「[x] にした」を信じない（試走では、どちらも事実と違った）。あわせて、その dispatch の後に、dispatch したセッションで起動した実装役の記録（host が書く meta.json と transcript）を読み、dispatch が出した名前の実装役が、agent 定義の model と effort で動いたかを見る（定義と違う版の model で動いた起動が実際にあった）。通らなければ、出力をそのまま渡して実装役に直させる。起動の記録が合わない（実装役を起動しなかった、別の段の実装役を起動した、model・effort が定義と違う、記録が読めない）ときは、spec の外のファイルを前の dispatch の base に戻して commit し（`git restore --source=<base> --staged --worktree -- . ':(exclude)docs/specs' ':(exclude)docs/adr' ':(exclude).autopilot-qa'`。base は state.json の最後の dispatch の `base`）、`NIGHT dispatch` を打ち直して、出た名前の agent を model を渡さずに起動し直す（戻さないと、起動し直した実装役に作り直すものが無く、commit が無いまま止まる）。`CLAUDE_CODE_SESSION_ID` が無くて確かめられないと言われたときは、実装役には直せないので人に戻す。見るのは起動した実装役の agent・model・effort が定義と合うかだけで、想定するのは事故（model の渡し間違い・effort の継承・段の取り違え）である。handoff で閉じた後に HEAD が動いたときは、増分も起動も見ない。dispatch を打たずに起動した実装役は、起動の入口の hook（`hooks/agent_gate.py`）が dispatch を打つよう deny して止める。閉じた後に main が spec の外に書いたコードは、閉じたときの tip と中身が違うファイル（統合先が変えたファイルを除く）があれば handoff が拒み、そのファイルを閉じた tip に戻して commit するか dispatch から実装役に直させる。rebase・統合先の merge・spec のファイルだけの変更は通す。見分けないのは、統合先も変えたファイルへの main の書き込み（rebase の衝突の解消と区別できない）で、定義と違う model が書いた commit も handoff は取り除かない。取り除くのは上の戻しの手順で、main が spec の外に書いてよいのはこの戻しの commit だけである（ほかは「main は書かない」を 2 のとおり守る）。`CLI review` は、最後の dispatch を今の HEAD で handoff が閉じていないと記録を拒む
   - 返った要件ごとの行を qa.md に写す（やり直したら行を足さず、その要件の行を最新の結果に書き換える）。証拠は評価役の行の欄をそのまま写し、形を書き直さない（`CLI check` が読む形は `templates/qa.md` のコメント）。評価役がブラウザを使えなかった要件は `unverified`（理由を書く）にする。止まる理由にしない
   - 結果を `CLI review <dir> --high none` か `--high R1,R3`（high を受けた要件の番号）で記録する。high は要件ごとの失敗として記録され、失敗か high のあった巡の累計（high も失敗も無い巡では戻さない）で `references/dead-end.md` の段に進む。評価役を起動したら、返るたびに必ず記録する（記録しないと、次の `NIGHT dispatch` と実装役の起動が hook で止まる）。`review` を記録できない状態では評価役の起動が hook で止まるので、`NIGHT handoff` を打ち直してから起動する）。high があれば直し、確かめ直す。評価役が返ったら、直しを起動する前に `find .autopilot-qa -type f | sort | xargs shasum` を実行して出力を控える（配下のファイルを全部見る）。評価役が返るたびに（high none の巡も、`rm -rf .autopilot-qa` の前に）、`find .autopilot-qa -name '*.applied'` で評価役の変異の印が残っていないかを見る。残っていれば、印ごとに同じ名前の patch を `git apply -R --check` で確かめ、通れば `git apply -R` で戻してから印を消し、その巡の結果を使わずに `rm -rf .autopilot-qa` してから評価役を回し直す。`-R --check` が通らない印は、同じ名前の patch の `+++ b/` の行が名指しするファイルが 1 つ以上あり、そのどれにも `git diff --quiet HEAD -- <そのファイル>` が通る（HEAD との差分が無い。一度も当たっていない）なら、印を消し、その巡の結果を使わずに `rm -rf .autopilot-qa` してから評価役を回し直す。差分のあるファイルを名指しする印と、名指しするファイルが 1 つも無いか patch を読めない印は、実装役を起動せずに `CLI block` で人に戻す（印の無い変更は戻さない）。high がすべて `確かめ方: 再実行` なら、評価役を起動せず、main が同じコマンドを回し直す。控えが会話にあり、回し直しが成功して空でなく、出力が控えと一致したときだけ、評価役の `再実行:` のコマンドを Bash で回す（Bash ツールの `timeout` 引数を付ける）。それ以外（控えが無い・失敗・空・不一致。直しで検査スクリプトが変わった場合を含む）は、`rm -rf .autopilot-qa` してから評価役を回し直す（変わったスクリプトを評価役が引き継がず、spec から検査を書き直すため）。終了コードが 0 で、high の要件ごとに `R<n> pass` の行があり、`fail` の行が無ければ通ったとする（どれかが欠けたら、評価役を回し直す）。通れば、high の要件の qa.md の行を、そのコマンドと結果で書き換え、段が手元で実物の要件は、頭に `- commit: <今の HEAD>` を書き、その下に `$ <コマンド>` の行と出力を書いて `evidence/R<n>.txt` を書き直してから、`CLI review <dir> --high none` を記録する（`CLI check` は、要件が最後に high になった巡より後の巡の tip の出力だけを数える）。落ちたら、落ちた要件で `CLI review --high R..` を記録し、出力を指摘として直しに戻る。`確かめ方: 評価役` の high があるか、`再実行: なし` なら、評価役を回し直す（渡すのは前の巡の high と、前の tip から今の tip までの差分）
   - 評価役に差し込む観点は、spec の playbook の「評価役の観点」と、変更の性質で決まる次の 2 つから当たるものだけを選ぶ（main がその場で作らない。名前は `NIGHT lens --name` で夜をまたいで数えるので変えない）: 権限・認証に触る →「権限の境界をまたぐ呼び出し」、本番に直接効く変更 →「失敗したときに本番に何が残るか」。見落としが痛い場面（IaC の初回の apply・権限・認証・本番に直接効く）だけ、別の観点を渡した評価役をもう 1 本、同じメッセージで起動する。評価役の指摘（high も low も）は、main が同じコマンドを回し直して再現したものだけを採る。巡ごとに、観点ごとの指摘の数・再現した数・直した数を `NIGHT lens <dir> --name <観点> --found <n> --reproduced <n> --fixed <n>` で残す（効かない観点を外すため）
   - **段を上げる**: 実装役の段は、要件ごとに CLI が自動で上げる（main は何も呼ばない）。`CLI fail --from impl`（実装役が満たせなかった）を記録した時点で上がり、次のレビューを待たずに上げた段で作り直す。`CLI review` が巡を記録するときも、`references/dead-end.md` の 1（原因を調べる）か 2（作り方を変える）に入った要件を上げる。どちらも、上げた段をまだ渡していなければ上げない（1 巡に 1 段、上げた段で渡し直して満たせなければ同じ巡でももう 1 段）。タスクの段は、受け持つ要件の段の最大で、tasks.md を書き直しても要件に残る。段は Sonnet 5.5 high → Opus medium → Opus xhigh の順に上げ、Opus xhigh で 2 回落ちたら Fable を 1 回だけ試す（Fable で渡した後にその要件の失敗が記録されたら、一番上を超えたとみなす）。一番上でも通らなければ、review・dispatch・agent がその要件だけを挙げて park を言うので、その要件を積む。積んだ要件は渡さず、同じタスクの残りの要件の段で渡し直す。評価役の判定が決まらない（同じ要件で pass と fail が巡ごとに入れ替わる、原因を書けない）ときだけ `NIGHT raise <dir> --role review --reason 判定が決まらない` で評価役を 1 段上げる（Fable は 1 回のレビューで Opus xhigh に戻る）。上げた段と理由、段を上げたタスクの数と上げた後のレビューで通った割合は朝の報告に出る
   - **直し方**: 指摘をそのまま渡して、`NIGHT dispatch` が出した名前の実装役を新しく起動して直させる（S も M 以上も同じ）。implementer が要件を満たせなかったと報告したら `CLI fail <dir> --req R<n> --from impl --evidence "<内容>"` で記録する（TDD の途中の red は記録しない）
   - 評価役が `原因: 差分の外`（認証・権限・backend が無いなど）の fail を返したら、implementer に渡さず、その要件を `overnight.py park` で積んで、ほかの要件を進める（`references/dead-end.md` の 3）。QA の方向性の不足（IaC の plan が無い）の high も同じにする。積んでいない要件が 1 つも進められないときだけ `CLI block` で記録して「人に戻るとき」に進む
   - high none になるまで続け、止めるのは `references/dead-end.md` の梯子と予算の 2 倍と、最後の承認の後の high のあった巡の上限（要件によらず 4 巡。`CLI review` がその巡の出力に上限と `CLI block` のコマンドを出し、`NIGHT dispatch` と `CLI check` が断る。出たら直しを続けず block で人に戻す）だけ。low は直さず PR 本文に書く
4. **完了の検査**: `rm -rf .autopilot-qa` で評価役の検査スクリプトを消し、`CLI check <dir> --stage pr` が通るまで直す（最後のレビューが high none であること、作り方を変える段の要件が残っていないこと、最後のレビューの後にテスト・文書の外のコードが変わっていないことも見る）。「## 自走の範囲」がマージ以上なら、ここでは done にせず、5 で PR を作ってから `references/after-pr.md` のループに進む（`CLI check` の既定は、マージ・デプロイ・実環境の QA の記録が無いと通らない）。範囲が「PR まで」なら、通ったら `CLI done <dir>` を実行し、書き換わった qa.md・tasks.md を commit する（state.json・awaits.jsonl は git に載せない。done が commit しないと知らせたら commit しない）
5. **PR**: 作業ブランチを push して PR を作る。`CLI check <dir> --stage pr`（4）か `CLI done` が「大きさが L になった」と NOTE を出したら（自走の途中で差分が育ったときと、合意し直しで L にしたとき）、PR を 1 本にせず、呼び出しの関係でまとまるファイルの塊ごとに commit をブランチに分け、stacked PR にする（1 本目の base は既定のブランチ、2 本目以降は前の PR のブランチ）。各 PR の本文に、マージの順番を書く。本文に、spec と ADR へのリンク（commit しなかったものは、リンクの代わりに要件と作り方の選択の要約）、要件ごとの QA の結果、自分で決めたこと、unverified と直していない low を書く。作り直した要件（`autopilot.py rework` で新しい ADR を記録したもの。state.json の `reworks` と、承認し直しで移った `history[].reworks` の両方から拾う）があれば、その要件と、「## 要件と作り方」の節がその要件について承認のときのままであることも書く（`references/dead-end.md` の 2 の 3）。repo の PR テンプレートがあれば従う（`git ls-files | grep -i -E '(^|/)pull_request_template'` で探す。大文字・小文字と、`.github/`・`docs/`・root・`PULL_REQUEST_TEMPLATE/` の置き場を拾う。グロブで探さない。zsh では一致しないグロブがコマンドごと失敗し、在るテンプレートを見落とした事例が 2 件あった）。PR を作るコマンド（`gh pr create`）は、`CLI check <dir> --stage pr` が通った後に、この C の 5 の PR と、マージの後の後続の PR（`references/after-pr.md` の 6）のどちらも、コマンドの直前に `PRE_PR_REVIEW_SKIP=autopilot` を置いて打つ（`PRE_PR_REVIEW_SKIP=autopilot gh pr create ...`）。debug-and-review の pre-pr-review の hook が、独立レビューを起動していないこのセッションの PR 作成を止めないための印で、評価役のレビューを記録した PR だけに付け、ほかの PR・コマンドには付けない。範囲がマージ以上なら、PR を作ったら `references/after-pr.md` に進む（CI の待ち・マージ・デプロイ・実環境の QA・朝の報告）
   - 範囲が「PR まで」の既存の repo では、手元で回したのは回帰テストだけなので、PR を作ったら `gh pr checks <PR> --watch` を Bash の `run_in_background: true` で回し、ほかの tool を呼ばずに turn を終えて、終わりの通知で起きる（前景の Bash は 10 分で打ち切られ、長い CI を待てない。done の後なので Stop hook は止めない）。落ちたら、原因が差分の中なら implementer に直させて push し、差分の外なら報告に書く。push や PR を作れない環境では、そのことを報告に書く
6. **報告**: 要件ごとの充足、QA の結果、`CLI done` が出した承認から・着手からの時間、`python3 <plugin>/scripts/stats.py <dir>` の出力（実装役の起動の回数・承認から done までの分数・最初の high・巡。前と後を人が比べる）、自分で決めたこと、残したこと。次にやる作業の選択肢は付けない（「推奨で」の返事が、頼まれていない low の修正などの作業を始めてしまう）。done の後に返事が来たら、main が直前に出した文の種類で分ける。人が頼んだ直しの中で main が推奨つきの問いを 1 つ出していたとき（直し方の選択、承認し直しの提示）は、「OK」「推奨で」をその問いへの答えとして、推奨で進む。報告（問いの無い文）への「OK」「推奨で」は、相づちとして作業しない。main は報告に、頼まれていない作業の問いを付けない。人がこの PR の直しを頼んだら、下の「done の後に直しを頼まれたとき」に進む

### done の後に直しを頼まれたとき

PR のレビューや人の指摘で直しを頼まれたら、done のまま直さず、自走に戻ってから直す（評価役・qa.md の証拠・`CLI check` を通すため）。CI の失敗の直しだけは、上の 5 のとおり done のまま行う。

- 直しが今の要件の中に収まるなら、spec.md を触らずに、tasks.md に直しのタスクを `- [ ] T<n>: <直すこと> [R<n>]` で足し、`CLI approve <dir> --by "<依頼の要約>"` で自走に戻る。approve は、done の後にこのセッションで人の発言が記録されているときだけ通る
- 要件・QA の方向性・制約を変える直しなら、spec を直し（変えた要件が頼る前提を、B の 1 のとおりコマンドかコードで確かめて前提の節に足すか直す）、`CLI lint` を通し、下の「合意し直しの照合」を回してから変えた点を人に示し、返事を受けてから approve する（spec.md を直すと、その前の発言では approve が通らない。大きさが上がったときも同じ）
- 戻ったら C の 1〜4 をやり直す。5 では PR を作り直さず、同じブランチに push して PR の本文を更新する。ただし `CLI check <dir> --stage pr` か `CLI done` が L の NOTE を出し、PR がまだ 1 本なら、C の 5 のとおり塊ごとのブランチに分けて stacked PR にし、元の PR を 1 本目にする。もう分けてあるなら、直した commit をその塊のブランチに積み、分け直さない。マージ済みの PR の直しなら戻らず、`CLI init` で新しい spec にし、「## 制約」に `- 手戻り元: <元の spec のディレクトリ名>` を書く（手戻りの PR の数を `runs.jsonl` で数えるため）（範囲がマージ以上の spec の、done の前の同じ要件の中の直しは、`references/after-pr.md` の 5・6 のとおり同じ spec のまま直す）
- done の後に人に確認するだけなら、`CLI wait` を使わずにそのまま聞く（done の後は Stop hook が止めない）。直し方の選択や承認し直しの提示は、推奨つきの問いを 1 つだけ出す（人の「推奨で」「OK」は、C の 6 のとおりその問いへの答えになる）
- この版より前に作った spec に「## 制約」の `- playbook:` が無いと、`CLI approve` と `lineup.py next` の着手が lint で止まる（着手では block になる）。A の 0 の索引で選んで書き足し、`CLI lint` を通してから人に示して承認を受ける
- この版より前に作った spec に「## 前提」が無いと、spec.md を触らない直しでも `CLI approve` が lint で止まる。前提の節を足して（`- 前提:` は B の 1 のとおりコマンドかコードで確かめて書く）`CLI lint` を通し、下の「合意し直しの照合」を回してから、足した前提を人に示し、返事を受けてから approve する
- state.json を手で書き換えない
- 合意し直しの照合: `autopilot-spec-checker` を前景で 1 回起動し、渡すのは spec のディレクトリと「合意し直し」の語だけにする。実装が進んだ後の作業ツリーには、既存のコードに当てる項目（1〜4・6）を当てられないので、照合役は今のコードに依らない項目（5・7・8・9・10・11）だけを見る。返った `ng` を直してから示す（人に戻るときも同じ）

### 行き詰まり

`references/dead-end.md` に従う。人に聞かずに作り直す。1 つの要件だけが進められないときは、そこに書いたとおり `overnight.py park` で積んでほかを進める。人に戻るのは、どの要件も進められないときだけで、そのときは `CLI block` で記録してから 1 通で示す。

## 中断・引き継ぎ・compaction の後の再開

状態は repo のファイル（spec.md・tasks.md・qa.md・state.json）が正本で、会話の記憶に頼らない。

- 中断: いつ止めてもよい（Esc・利用の上限・PC の終了）。止める前に、書きかけのコードは commit しておく。セッションを開き直したとき（起動・再開）は、最後の活動〔CLI の記録と turn の終わり〕から今までを予算から外す。開いたままのセッションで止めて続けた時間は外れないので、長く止めるときはセッションを開き直す。最後の活動の後に作業していた時間も外れる
- 再開: 同じセッションを開き直す・compaction の後、SessionStart hook が続きのある spec（壁打ち中を含む）の状態（`CLI status <dir>` と同じ）を文脈に入れる。その「残り」を消す段から、C の手順を人に聞かずに続ける（phase が wait なら返事を受けてから `CLI resume`、blocked なら、`--outside` の block は `CLI resume` を先に試し、それ以外と resume が断った後は「人に戻るとき」の承認し直しを先に試し、通らなければ人の返事を待つ）
- Stop hook が止めるのは、自走を引き受けたセッション（approve・resume・adopt を実行したセッション）だけ。fork・同じ repo で開いた別のセッション・/clear の後のセッションは止めない。SessionStart hook は、そうしたセッションには spec の場所と phase だけを出し、続ける指示を出さない
- 別アカウントへの引き継ぎ・/clear の後: 新しいセッションを同じ worktree で開き（/clear の後はそのまま）、人がそのセッションで引き継ぐと言ったら（`/autopilot` の起動を含む）、`CLI adopt <dir>` を実行してから続ける。以後は cwd を移しても Stop hook が止める。人に言われずに adopt しない（fork が止まり続けるため）。hook の文脈が無いときは `CLI status <dir>` を実行して同じ状態を得る

## L. 軽量フロー（人との spec 合意を省く）

入れるのは、受入条件が Issue に書いてあるか、依頼文だけで要件・範囲・完了が決まる、大きさ S の spec と、相談役 2 段が通した大きさ M の spec だけ（決まらないなら A・B の合意ありのフローで進める）。範囲がセキュリティ境界まで広がりそうな作業は、初めから合意ありで進める。

1. 「## 0. 準備」の 5（Issue の重複の確かめ）を済ませてから、A の 0 と同じく `CLI init <slug>` で spec を作り、Issue・依頼文から spec.md・ADR を埋めて repo に残す（ADR を commit するなら、名前を `*guardrails*` などの保護の pattern に当たらない名前にする）。`- 範囲:` は合意ありの草案と同じく repo の既定にする。`- デプロイの起動:` と `- ロールバック:` はコマンドにしない（マージで自動に動く workflow と revert の PR だけ）。デプロイの workflow が無い repo は、`- デプロイの起動:` を「なし（マージした commit で QA）」にし、マージの後に QA へ進む（打つコマンドは無い）。人の返事は待たない
2. `CLI lint <dir>` を通し、`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/light.py" approve <dir> --source "<Issue の URL か依頼文の要約>"` で自走を始める（人の発言の記録は要らない。判定の起点〔init の時点の commit〕を記録する）。`- 大きさ:` が M の spec は、approve の前に次の順で回す: 照合役（B の 3 と同じ）→ `spec-autopilot:fable-advisor`（spec のディレクトリと ADR の場所を渡し、prompt に行の先頭が `spec のディレクトリ: <spec のディレクトリ>` の行を 1 本書き〔advice-checker の prompt も同じ〕、main の案は渡さず、`承認:` の行を求める）→ `spec-autopilot:advice-checker`（推奨の欄と依頼の原文と場所を渡す）。lint の後に回す。通らないときは、軽量フローをやめ、B の 4 で人に示す（合意ありで進める）
3. ここからは C の自走と同じ（TDD・評価役・QA の証拠・`CLI check --stage pr`・PR、範囲がマージ以上なら `references/after-pr.md` のマージ・QA、`CLI done`）。違いは次の 2 つだけ
   - **止まる条件**: 保護された path に触れたら `CLI check` が通らない。判定は `scripts/light_rules.py` の `DEFAULT_PROTECTED` と、利用する repo が起点の commit の `.spec-autopilot/protected-paths` に 1 行 1 pattern で足したものに、PR に入りうる変更の path を当てて行う（LLM が判断しない）。利用する repo は、起点の commit の `.spec-autopilot/protected-paths` に 1 行 1 pattern（前後の空白を除いて `#` で始まる行はコメント）で足せる。前後の `/` を外し、`/` を含まない行はどの深さにも、含む行は repo の root から当て、どちらも配下のファイルに当たる（`**` は git の glob のとおり。大文字と小文字は区別しない）。起点の設定かその置き場が普通のファイル・ディレクトリでない（symlink など）か、中身を読めない（UTF-8 でない、ゼロ幅空白など表示できない文字がある）ときは、approve が断り check が止まる（普通のファイルにして commit し、spec を init から作り直す）。触れたら、範囲が広がった（spec.md を変える必要がある。check が止める）、受入条件を満たす方法が無いときと同じく、`CLI block` で記録して「人に戻るとき」に進む
   - **コマンドを打たない**: 止まったら `CLI block` で記録して人に戻る。spec のほかの所に書いたコマンドは機械では拾わないので、軽量フローの run では `references/after-pr.md` の 3・5 のとおり、spec のどこに書いてあっても起動・戻しのコマンドを打たない
4. block・done の後の `CLI approve` でも、軽量フローの印は外れない（その返事は spec の全体を見たものではない）。合意ありで進めるなら、人と A・B を回して spec を作り直す
5. 限界: 設定の中身は、Git LFS などの filter を掛けると pointer を読むので、足した pattern が効かない。守るのは PR に入りうる変更だけ。init より前から branch にある commit と、spec 自身の置き場の中は `/` を含む pattern では判定しない（`CLAUDE.md` など `/` を含まない名前は置き場の下にも当てる）。git が無視するファイル（`.claude/settings.local.json`・`CLAUDE.local.md` など）、途中の commit で触れて後で戻したもの、merge の中だけの変更は判定しない（手元の設定や規則の書き換えは防がない。防ぐなら編集を断る hook が要る）。統合先を merge・rebase で取り込むと、統合先が init の後に変えた保護 path でも止まる（止める側）。自走の範囲の節の外（綴りの違う見出し〔空白の数・閉じの `#`・setext など〕の節・散文）と閉じたコメント（節の中を含む）に書いたコマンドは機械では拾わず、agent への指示（after-pr.md の 3・5）だけで止める（守れているかは機械で確かめられない）。逆に、コードブロックやコメントの中に `## 自走の範囲` の行を引いた spec も、節が 2 つとして断る（止める側）。runs.jsonl の行は `light` で軽量フローの run を区別する

## 人に戻るとき

`CLI block <dir> --req R<n> --reason "<理由>" --evidence "<証拠>"` を実行する。

原因が spec の外（差分の外のテストの赤など、spec を直す所が無い）なら、`--outside` を付けて block する。外の原因が消えたのをコマンド（赤だったテストの再実行など）で確かめてから、`CLI resume <dir>` で戻る。spec.md・ADR の先頭・`## 自走の範囲` の節が最後の承認のときと同じで、この承認の巡で 1 回目の `--outside` の block なら、人の発言も相談役も要らずに自走（wait から block したなら wait）に戻る。`--no-rollback` を付けた block、2 回目の `--outside` の block、spec を変えた後は resume が断る。断られたら、次の承認し直しの手順に進む。spec を直す所がある原因に `--outside` を付けない。

`--outside` でない block と、resume が断った block は、時刻や人がいるかによらず、まず下の承認し直しの手順（1〜5）を回す。通らないとき（`承認: 否`・反証あり・確かめられない 1 以上〔spec の未確認の前提と同じ点を指す主張を除く〕・`## 自走の範囲` を変える直し・満たすかを `全部` から `一部（…）` に下げる直し・直す文が無い）だけ、次の 1 通にまとめて人に示し、`lineup.py next` で行列の次に進む。

- 満たせない要件（番号と、要件の中身を一言）と、満たせない理由（役の名前でなく、何を試して何が見えたかで書く）
- 試したこと（ADR）と、その証拠（コマンドの出力・テストの結果）
- 選択肢（要件を緩める・制約を外す・作り方を変える）と推奨。選択肢は、先に価値観（repo と利用者の CLAUDE.md の設計原則、spec・ADR の人の決定、目的・非目標）を読み、価値観に反する案（例: 依頼を縮める「要件を狭めて承認する」）は並べず、退けた理由を 1 行ずつ添える。案の数をそろえるために案を作らない。残る案が 1 つなら選択肢にせず、その案を推奨として理由つきで示す（相談役も検証役も回さない）。残る案が複数なら、main が選んだ案を推奨として示す前に、根拠に repo の事実があるときだけ `spec-autopilot:advice-checker` に 1 本で確かめさせ、反証があれば、その判定と根拠を選択肢に添える。人が手で入れる値の形（secret の登録の形・フォームの入力など）とコードの読み方が食い違ったときは、相談役の定義の § 選ぶときの基準 の 8 に従い、人に入れ直させる案を推奨にしない

この 1 通で人に問うのは、(a) 答えを人しか持たない事実、(b) 利用者の規則が 1 操作ごとに求める操作の許可、(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる）の 3 つに当たる点だけにする。それ以外の迷いは、人に問わず、価値観で案が 1 つに絞れたら何も回さずに進み、2 つ以上残るときは main が選んだ案を、根拠に repo の事実があるときだけ advice-checker 1 本で確かめ（無ければ回さずに進む）、反証なしなら進む。反証ありなら、自走中は当たる要件だけ park に積んで他を続け、自走していないときは反証（判定と根拠）と自分の案を添えて人に問う。

block の後の承認し直し（承認を記録した spec〔人の承認の無い軽量フローの spec を含む〕を、相談役 2 段で承認し直す）は、次の手順で通す。この相談は、`references/advisor-rule.md` の「2 段の相談」（1 つの確認に 1 回）に数える。人に示すときに重ねて回さない。初回の承認（discovery・queued）と、`## 自走の範囲` の節を変える承認し直しと、「## 要件と作り方」の満たすかを `全部` から `一部（…）` に動かす承認し直しと、軽量フローの spec で大きさが S でも M でもない・M で「## 前提」に `  - 未確認:` の行か `- QA の書き込み先:` の値がある承認し直しは、この手順で通らない（人の返事を待つ）。`CLI block` の出力が承認し直しを示さない spec（最後の承認のときの `## 自走の範囲` の節か満たすかの列の記録が無い。この版より前に承認した spec）も、この手順を飛ばして人に 1 通で示す。

1. spec を直し、`CLI lint` と上の「合意し直しの照合」を済ませる。直す文が無いときは、通らないときに進む
2. `spec-autopilot:fable-advisor` を前景で 1 本起動し、承認し直しの相談だと伝えて、spec のディレクトリ・直した点・ADR の場所を渡す。prompt には、行の先頭が `spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書く。返答の最後に `承認: 可` か `承認: 否` の行が出る。spec を直して `CLI lint` を通した後に起動する
3. 返った推奨を、`references/advisor-rule.md` の「2 段の相談」のとおり `spec-autopilot:advice-checker` に渡して反証を探させる（fable-advisor の起動より後に起動する。prompt には 2 と同じ `spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書く）
4. `CLI approve <dir> --by "<要約>" --by-advisor` を打つ。通らなければ（ERROR になり、spec は blocked のまま残る）、直して 2 からやり直さず、そのまま `lineup.py next` で行列の次の spec に進み、上の 1 通で人に示して返事を待つ
5. 通った巡は、approved_by（`相談役（fable-advisor・advice-checker 反証なし）: <要約>`）を、朝の報告（done の後の人への報告）に 1 行書く。人が読み直す

返事を受けたら spec を直し（この版より前に作った spec なら「## 前提」の節も足す）、変えた要件が頼る前提を、B の 1 のとおりコマンドかコードで確かめて前提の節に足すか直し、`CLI lint` を通し、上の「合意し直しの照合」を回してから、直した点を人に示す。返事を受けてから `CLI approve <dir> --by "<返事の要約>"` をやり直して C に戻る。done の後に直しを頼まれたときは、上の「done の後に直しを頼まれたとき」に従う（block は要らない）。軽量フローの run は、approve をやり直しても軽量フローのまま（保護 path の判定が残る）なので、保護 path に触れて止まったときは、人と A・B を回して spec を作り直すことを選択肢に入れる。
