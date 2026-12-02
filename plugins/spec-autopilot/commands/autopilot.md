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

`references/stages/c-build.md` を読む（done の後の直しと行き詰まりは `references/stages/c-after-done.md`）。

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
