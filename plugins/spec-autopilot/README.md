# spec-autopilot

要件を人と壁打ちで詰め、要件・作り方・QA の方向性・制約・予算を 1 つの spec で 1 回合意したら、TDD 実装→レビュー→QA→PR→マージ→デプロイ→実環境の QA まで人に聞かずに進めるハーネスです（どこまで進めるかは spec の「## 自走の範囲」。既定は「マージ・デプロイ・QA まで」）。1 つの要件だけが進められないときは、その要件を積んで（park）残りを進め、朝の報告に出します。人に戻るのは、どの要件も進められないときだけです。

## 使い方

```
/autopilot ブラウザで遊べる落ち物パズルを作りたい
/spec 障害調査が賢くなるようにしたい
```

要件と完了条件が書かれていないふわっとした依頼は、`/spec`（`/autopilot` でも同じ）の速い往復の壁打ちで始まります。AI が出す具体例を選んで完了条件にし、「固めて」と言うと spec・ADR を書いて lint と照合役を 1 回通し、OK で承認に進みます。

1. **壁打ち**: なぜ欲しいのかを聞き、問いを 1 回に 1 つにして要件を詰めます。小さい依頼（S）と、新しく作る repo の M では、spec の草案と一緒に動く試作を出します
2. **合意**: `docs/specs/<日付>-<slug>/spec.md` と ADR（`docs/adr/`）を書き、1 回だけ承認を求めます
3. **自走**: Sonnet 5.5 の実装者が TDD で実装し、経緯を知らない Opus の評価役が要件ごとに自分で動かして確かめます（QA とレビューを兼ね、high none まで回し直す）。評価の結果を `qa.md` に写し、PR を作ります。範囲がマージ以上なら、CI とデプロイを `scripts/overnight.py await` で待ち（待つ間は Stop hook が止めない）、マージ・実環境の QA まで進めます（`references/after-pr.md`）

## 軽量フロー（合意を省く）

受入条件が Issue に書いてあるか、依頼文だけで要件・範囲・完了が決まる小さい修正（大きさ S）は、`scripts/light.py approve` で人との spec 合意を省いて自走できる（spec は自動で作って repo に残す）。大きさ M は、相談役 2 段（`fable-advisor` が `承認: 可`、続けて `advice-checker` が `判定: 反証なし（確かめられない 0 / <n>）`）が通したときだけ同じ approve で受け、承認者は相談役の印で記録する。M は `- QA の書き込み先:` が空でないか、「## 前提」に `  - 未確認:` があれば approve が断り、通らないときは合意ありで人に示す。自走の範囲は合意ありと同じく spec の `- 範囲:` で決まり、マージ・QA まで進む。ただし人が spec を見ないので、`- デプロイの起動:` と `- ロールバック:` をコマンドにした spec は approve が断る（マージで自動に動く workflow と revert の PR だけ。`## 自走の範囲` の見出しは 1 つだけ。spec のほかの所や節の中の閉じたコメントに書いたコマンドは機械では拾わず、agent に打たないよう指示するだけ）。デプロイの workflow が無い repo は、`- デプロイの起動: なし（マージした commit で QA）` にすると、マージの記録を起点にマージの後の QA へ進む（合意ありでも同じ）。保護された path（既定の一覧は `scripts/light.py` の `DEFAULT_PROTECTED`。IaC の主な拡張子とディレクトリ、名前に guardrails を含むもの、エージェントの規則と設定、`.github`、設定そのものの `.spec-autopilot`。起点の commit の `.spec-autopilot/protected-paths` で足せる。普通のファイルでないか読めないと止まる。Git LFS などの filter を掛けた設定は効かない）に触れたら、変更ファイルの path で機械的に止まり、人に戻る。判定するのは init の時点から PR に入りうる変更（HEAD・index・作業ツリーの差と追っていないファイル）だけで、init より前の commit・git が無視するファイル・途中の commit で触れて戻したもの・spec の置き場の中の `/` を含む pattern は見ないので、手元の設定の書き換えは防がない。手順は `references/stages/light.md`。

## かっちりさの作り方

LLM の多段レビューや人への中間確認ではなく、成果物の型と機械の検査で固めます。

| 仕組み | 中身 |
|---|---|
| 成果物の型 | spec.md（要件は `- R1: ...`、QA の方向性の表、`- 予算: <分> 分`）・tasks.md（`- [x] T1: ... [R1]`）・qa.md（`\| R1 \| pass \| <証拠> \|`。要件ごとに 1 行）・state.json |
| `scripts/autopilot.py lint` | 節の欠け・要件の確かめ方の欠け・予算の欠け・「## 前提」の行の欠けと形の誤り（確かめ方の無い前提、照合の起点の commit〔init の時点の commit。依る spec の着手では依る spec の先端〕に無い path を含む）、QA の方向性の `- 目的の確かめ:` の行（ちょうど 1 本で、`R<n>` か `マージ後（<確かめ方>）`）の欠けと形の誤り、「## 要件と作り方」の表（要件ごとの行、要件のセルが `R<n>` だけか、満たすかが `全部` か `一部（<満たせない点>）`、一部の要件の `- 緩めた案:` の行、表と緩めた案の行のほかの行）の欠けと形の誤りを誤りに、一部だけの要件の満たせない点と緩めた案、曖昧な語を警告にします |
| `scripts/autopilot.py approve` | lint が通ったときだけ承認を記録し、spec のハッシュと予算を残します。done の後に人が直しを頼んだときも、これで自走に戻ります |
| `scripts/autopilot.py check` | 要件→タスク→QA の証拠の対応、証拠のテスト名の実在、承認後の spec の変更、最後のレビューが high none であること、作り方を変える段の要件が残っていないことを検査します |
| `scripts/autopilot.py fail`・`review`・`rework` | 行き詰まりの梯子（`references/dead-end.md`）を要件ごとに数えます。QA の fail・実装の満たせなかった報告・最後のレビューの high がある巡が、同じ要件で累計 3 巡になると（high も失敗も無い巡では戻さず、作り直しと承認し直しで 0 に戻ります。承認し直しでは作り直しの回数も空になり、前の記録は state.json の history に残ります）、新しい ADR で作り方を変えるまで check が落ちます。作り直しは承認 1 回につき要件ごとに 2 回まで |
| Stop hook | 自走中は check が通るか、`block` で満たせない要件を記録するまで turn を終えさせません。予算の 2 倍で放します。止めるのは自走を引き受けたセッション（approve・resume・adopt を実行したセッション）だけで、fork や同じ repo の別のセッションは止めません（推奨か問いの返事は、記録の無いセッションも止めます）。background の agent を待つ間は、起こし直しの timer が生きていれば止めません。生きているかは、その timer の `sleep` がこの Claude Code のプロセスの下で今も動いているかを `ps` で確かめて決めます（`ps` が使えないときは、その turn に張った直後の timer だけを数えます）。done・block の後は、そのセッションの記録から spec を外します。推奨か問いの返事（最後の文に `？` で終わる問いの行か「推奨」の語〔「非推奨」を除く〕がある）は、最後の人の発言の後に反証探し役（`counter-evidence`）を前景で起動した記録が無ければ、ほかに止める理由と問いの形の押し返しが無いときに止め、下書きを渡して起動し、返った反証を踏まえて返事を直すよう求めます（同じ求めを続けて 2 回出した後と、transcript が読めないときは放します）。目的の spec を承認したセッションでは、残る子（否で断られた子を除く）か子の無い親の要件があり、自走中の spec も着手できる spec も無いとき、子を作る・相談役で承認して `lineup.py next` で進めるよう求めます（同じ求めを続けて 2 回出した後は放し、見回り役はこの求めだけでは起こしません）。1 回の判定は 20 秒までで、過ぎたら判定し終えていない spec を、判定の途中で落ちたときと同じく、最初の停止では止め、続けて止められた停止では放します。判定が答えを出さずに終わったとき（シグナル・終了コード 0 以外）も、`hooks/stop.sh` が同じように答えます（`sh` が要ります） |
| PreToolUse hook（Agent・Task） | 実装役（`autopilot-implementer`）を起動するとき、prompt の spec のディレクトリに、phase が building で、最後の dispatch を閉じた handoff が無く、その agent が起動する名前と同じものが無ければ deny し、`overnight.py dispatch` を打つよう伝えます。spec のディレクトリが無い・読めない・判定が答えを出さずに終わったときも deny します。実装役でない agent は見ません。plugin を入れ直した後に始めたセッションで効きます |
| SessionStart hook と `scripts/autopilot.py status` | 中断・compaction の後に、続きのある spec の状態（phase・予算・梯子・残り）を文脈に入れます。自走を引き受けていないセッション（fork・別のセッション・/clear の後）には、spec の場所と phase だけを出し、続ける指示を出しません |
| 自走の異常と `scripts/autopilot.py anomalies` | 承認の後に手順の約束から外れた動き（tool を呼ばない turn が続けて 3 回止められた・前景のはずの agent が裏で走った・人に聞いた・`sleep` で待った）を、Stop hook が transcript から型ごとに数え、増えた型を知らせます（止め方は変えません）。件数は state.json に残り、`done` が done の時点までの transcript で数え直して出します（「承認後に人へ問い」は、裏の agent が走っていたかを subagent の transcript の行の時刻と meta.json の finished で決めるので、数える時点に依りません。Stop hook が数えた発言は、`done` が判定し直し、走っていたと分かったものを外します）。`anomalies <transcript>...` は過去の transcript を同じ型で数えます |
| `scripts/autopilot.py adopt` | 同じ PC の別アカウントで同じ worktree を開いたときや /clear の後に、人が引き継ぐと言ったら実行して、そのセッションに自走を引き継ぎます |
| `scripts/stats.py <dir>...` | spec ごとに 1 行、実装役の起動の回数（dispatch の数）・承認から done までの分数（確かめ待ちを除く）・最初の評価役の high・巡の数・main の入力トークン・何もしないで起きた回を出します。承認し直した spec は前の巡も足し、state.json は読むだけです。読めない・承認していない spec は理由の行になります。done の報告に書きます |
| `scripts/watch.py`（見回り役） | Claude アプリの再起動などで止まった自走のセッションを、launchd から 15 分ごとに見て、同じ session id で起こし直します。起こせないとき（権限の mode が合わない、3 回起こしても進まない、セッションは開いたまま 30 分動いていない、host の記録が無い、claude を起動できない）は spec のディレクトリの `watch-report.md` とデスクトップ通知で知らせます。launchd の plist は `watch.py plist` が出し、入れるのは人です |

## 判断の相談役（同梱の agent）

判断の相談役の agent を 2 種類と、その推奨を検証する agent を 1 種類、人に出す返事の反証を探す agent を 1 種類同梱しています。1 段目の相談役（`fable-advisor`）を回すのは、目的の spec の子の承認、block の後の承認し直し、軽量フローの M の承認、人が相談役を名指ししたとき、IaC の初回の apply を含む spec の 5 つだけで、`advice-checker` で反証を探す 2 段で回します。人が `opus-advisor` を名指ししたときは、`fable-advisor` の代わりに 1 段目に使い、`advice-checker` は同じく回します。このほか、SessionStart の hook が全セッションに入れる相談役の規則が、ほかの迷いを次のように決めさせます。価値観で案が 1 つに絞れたときは、相談役も検証役も回さずに進みます。価値観で案が 2 つ以上残るとき（人に戻るときの選択肢・レビュー指摘の直し方を含む）は、相談役を回さず、main が選んだ案を、根拠に repo の事実（path:行・コード・引いた決定）があるときだけ `advice-checker` 1 本で確かめ、無ければ回さずに進みます。人に問うのは、答えを人しか持たない事実、1 操作ごとの許可、目的を変える決定の 3 つだけで、`advice-checker` が反証なしなら問わずに進みます（反証ありなら、自走中は当たる要件だけ park に積み、自走していないときは反証を添えて人に問います）。ただし目的を変える決定は、反証なしでも自走していないときは問い、自走中は当たる要件を park に積みます。その例外は、承認した spec の本文を変えずに、目的と非目標の中で要件を守りの側に強めるだけで、今の正当な振る舞いを変えないと repo の中の証拠で示せ、`advice-checker` が反証なし・確かめられない 0 と返した直しだけで、理由と証拠を記録に残します（`references/c-exception.md`）。利用する repo の規則に別の相談の規定があれば、そちらに従います。

| agent | 使う場面 |
|---|---|
| `fable-advisor` | 承認の門（目的の spec の子の承認・承認し直し・軽量フローの M の承認）、人の名指し、IaC の初回の apply を含む spec のときの相談の 1 段目（Fable・medium）。main が価値観で選んだ案が人の選びと同じかを確かめる役（main の代わりに選ぶ役ではない）として、main の案を見る前に推奨を出します |
| `advice-checker` | 相談の検証役（Opus・high）。1 段目の推奨か、main が価値観で選んだ案の根拠を repo の事実に当てて反証を探します。新しい案は出しません |
| `counter-evidence` | 返事の反証探し役（Opus・medium）。推奨か問いを人に出す前に、Stop hook の求めで main が前景で 1 回起動します。返事の下書きが前提にしていることを挙げ、依頼の Issue・既にある skill・repo の関数や設定・過去の決定を読み取りだけで探して、前提ごとに「前提 / 探した場所 / 反証」と「人に送る前に直すべきこと」を返します。Issue を `gh` で読むため Bash を持ちます。案は出さず、返事を止めるかは main が決めます |
| `opus-advisor` | 同じ相談を Opus・high で行います。人が名指ししたときに、1 段目として使います（main が Opus で動くとき、Opus の相談役を重ねても見方はあまり増えません） |

- `counter-evidence` 以外は read-only（Read・Grep・Glob だけ）です。`counter-evidence` は Bash も持ち、書き込まないことは本文の指示だけで守らせます（道具の上では止めません）。どれも model と effort を定義で固定しています。起動するときに `model` を渡しません
- 材料は要約せず、ファイルのパスや `file:line` で渡します
- 規則に書くときの例（repo 側で 2 段を回す場面を決める場合）: 「人に案を選んでもらう前に、`spec-autopilot:fable-advisor` に材料を場所で渡して 1 本相談する。返った推奨の `推奨:`・`理由:`・`引いた決定:` の欄と、依頼の原文と材料の場所だけを `spec-autopilot:advice-checker` に渡して反証を探させ、`反証あり` なら、最初の材料の場所・最初の推奨・成り立たない主張を渡して fable-advisor に 1 回だけ直させる。最初の推奨と反証の結果、直した推奨（検証していないと書く）、自分の案との食い違いを確認の本文に載せる」
- opus-advisor と fable-advisor は、工程管理つきの開発ハーネス [gate-driven-development](https://github.com/yamaguchi-tk/gate-driven-development)（GDD）の相談役から、その工程に結びついた起動条件を外して作ったものです。今はこの plugin の定義が正本で、GDD の側とは同期しません

## 役ごとのモデルの既定を変える（setup）

役ごとの model と effort の段は、既定が実装 `sonnet-high`・評価 `opus-high`・相談 `fable-medium`・検証 `opus-high`・照合 `sonnet-high` です。毎回同じ段にしたいときは、1 回だけ次を回します。

```
/spec-autopilot:setup
```

今の段と受ける段が役ごとに出るので、1 つ選びます（既定に戻す選択もあります）。選べる役は、実装・評価・相談（fable-advisor・opus-advisor の役）・検証（advice-checker の役）・照合（autopilot-spec-checker の役）の 5 つです。選んだ段は `SPEC_AUTOPILOT_HOME`（無ければ `~/.claude/spec-autopilot`）の `models.md` に `- 実装: <段>`・`- 評価: <段>`・`- 相談: <段>`・`- 検証: <段>`・`- 照合: <段>` の形で残り、plugin を更新しても消えません。command を使わず、次のように直接打つこともできます（`scripts/ladder.py`）。

- `ladder.py show`: 役ごとの受ける段・既定・手元の設定と、設定のファイルのパスを出す
- `ladder.py setup --impl <段>` / `--review <段>` / `--advisor <段>` / `--checker <段>` / `--spec-checker <段>`: その役の行を書く（受けない段は断り、ファイルを変えない）
- `ladder.py setup --reset`: 設定を消して既定に戻す。`--reset 実装`・`--reset 評価`・`--reset 相談`・`--reset 検証`・`--reset 照合` なら、その役の行だけを消す

実装・評価の段が spec に写るのは、`autopilot.py init` が spec.md を作る時点だけです。作った後の spec は変わらないので、直したいときはその spec の `## モデル` を直します。相談・検証・照合の段は spec には写らず、**次に始めたセッションから**効きます（SessionStart が、main に既定の agent の代わりに選んだ段の agent を使わせます。走っているセッションは変わりません）。照合役の読み替えは指示だけで効き、main が既定の照合役を起動しても機械では止めません。設定が読めないとき（段の名前が変わった、同じ役の行が 2 つある、など）は、init が誤りのある層（手元の設定 `models.md` かセッションの上書き）を spec に写さず（ほかの層の行は写ります）、直し方を NOTE で出します。

### このセッションだけ変える（setup --session）

既定を残したまま、今のセッションだけ役の段を変えられます。`/spec-autopilot:setup` は最初に「既定に書く」か「このセッションだけ」かを聞きます。直接打つなら次のとおりです。

- `ladder.py setup --session --impl <段>` / `--review <段>` / `--advisor <段>` / `--checker <段>` / `--spec-checker <段>`: 今のセッションの上書きを `SPEC_AUTOPILOT_HOME`（無ければ `~/.claude/spec-autopilot`）の `sessions/<セッション id>.models.md` に書く（渡していない役の行は残り、`models.md` は変わらない）。相談・検証・照合は、使う agent の読み替えの行も出す
- `ladder.py setup --session --reset`: このセッションの上書きを消す。`--session --reset 相談` のように役を渡せば、その役の行だけを消す（上書きに誤りがあれば、読めた行も持ち越さないのでファイルごと消える）
- 今のセッションが分からない（`CLAUDE_CODE_SESSION_ID` が無い、またはセッション id の形に合わない）ときは 0 以外で終わり、どのファイルも変えません

役ごとの段は、**セッションの上書き → 手元の既定（`models.md`）→ 同梱の既定**の順で決まります。`ladder.py show` は役ごとに、既定の設定の段に加えて「このセッション」の段（無ければ なし、上書きに誤りがあれば 使わない（誤りがある））を出します。誤りのある上書きに `setup --session` を打つと、元の中身を退避し、読めた行も持ち越さずに書き直します（使わないと出した段が後で効くことはありません）。手元の設定（`models.md`）に誤りがあるときは、実装・評価の欄に「誤りがあるので spec に写さない」と添えます。こちらは `setup` で書き直すと読めた行を持ち越すので、その行は以後の spec に写ります。相談・検証・照合の上書きは、compaction や resume で始まり直したセッションでも、SessionStart の読み替えの指示に同じ段で入ります（上書きのファイルが読めないときは既定の段で作り、直し方を 1 行出します）。実装・評価の上書きは、そのセッションで後から `autopilot.py init` が作る spec の `## モデル` に、既定より優先して写ります（作った後の spec は変わりません）。/clear と fork は新しいセッション id になるので、上書きは切れて既定に戻ります。既定（`models.md`）を変えても、走っているセッションには効きません。

注意: 相談と検証を同じ model にすると、検証が相談と同じ見方になり、別の目で見る効きが減ります。相談を `fable-*` にするなら検証は `opus-high`（既定）のまま、検証を `fable-high` にするなら相談は `opus-high` にするなど、model を分けるのがお勧めです。

## 前提と制限

- Python 3.9 以上が要ります（標準ライブラリだけ）
- GDD（gate-driven-development）が active な repo では、GDD の hook がこの流れを止めます。`/autopilot` は始める前に検出して知らせます。GDD の plugin を外した後に `.claude/gdd-dev.local.md` の `active:` が false 以外のまま残っていても、止めずに NOTE で知らせます（plugin が有効かは、Claude Code の user・project・local の settings.json の `enabledPlugins` で決めます。読めない設定は有効とみなします。この判定は user・project・local の settings.json だけを読みます。それ以外の経路〔`--plugin-dir`・`--setting-sources`・`--settings` など〕で GDD が読み込まれていれば、GDD の hook が止めえます）
- 承認（approve）と再開（resume）は、transcript の人の発言の行（origin が human）で確かめます。例外は、人の発言の代わりに相談役 2 本の起動の記録（このセッションで起動した fable-advisor の `承認: 可` と、その後に起動した advice-checker の `判定: 反証なし（確かめられない 0 / <n>）`。block の後の承認し直しと子の承認では、確かめられないの行のうち、行の末尾に `（spec の未確認: <前提の行の原文>）` を添えて spec の未確認の前提と同じ点を指した主張を、approve が数えずに除いた数が 0 で通り、数えなかった主張は state.json の `excused_unverified` に残して朝の報告に並べます。軽量フローの M は、未確認の前提があれば入口で人に戻るので、除く主張は無く、`確かめられない 0` のままです。どの時刻より後の起動を数えるかは `scripts/autopilot.py` の `since_of` と、目的の spec の子では `scripts/goal.py` の `child_errors`）で確かめる 3 つです。起動の prompt には、行の先頭が `spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書きます。block の後の承認し直しと子の承認では、その spec について相談役か検証役が否を返した起動が窓（block の後、子の承認では親の目的の承認の後）の中に 1 本でもあれば、spec を直して聞き直して可が出ても断ります（`advisor_approval.no_errors`。人の承認は受けます）。承認を記録した spec（人・相談役・軽量フローのどれの承認でも、最後の承認で `## 自走の範囲` の節のハッシュを残したもの。人の承認の無い軽量フローの spec も入ります）の block の後の承認し直しで、その節が最後の承認のときと同じで、「## 要件と作り方」の満たすかの列が `全部` から `一部` に動いた要件も、満たすかの列の控えが無い（この版より前に承認した）ことも無いもの（`approve --by-advisor`）、目的の spec の子の承認（`approve --queue --by-advisor`。親の記録も確かめます）、軽量フローの M の承認（`light.py approve`）。軽量フローの S の承認（`light.py approve`）は、人の発言も相談役の記録も見ません（上の「軽量フロー」）。headless の `claude -p` は origin を書かないので、そのままでは通りません。人の役を別の agent が演じる実験（`docs/experiments/spec-autopilot-existing-repo/drive.sh`）だけ、Claude Code を起動する環境に `SPEC_AUTOPILOT_TRUST_PROMPT_RECORD=1` を立て、hook の記録による確認を選びます。印は、origin のある transcript でも、origin の無い発言の行（subagent の報告の行にだけ origin がある場合の人の役の発言）で効きます。origin の付いた知らせ・subagent の報告だけでは通りません。hook が自分の環境で読んで記録に印を書くので、agent が Bash で立てても効きません。agent が記録ファイルや settings を意図して書けば通るのは、ほかの記録と同じです
- 設計の文書と ADR の判断は `docs/adr/2026-11-15-switch-harness-to-spec-autopilot.md` にあります
