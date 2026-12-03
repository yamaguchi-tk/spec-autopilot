# 手順書の対応表（`commands/autopilot.md` の旧版の文の行き先）

親 spec（docs/specs/2026-12-02-handbook-router/spec.md）の R2 の対応表。行は、子が外した・消した・動かした文ごとに 1 つ。

- 列: `旧版の段と項` は `commands/autopilot.md` の旧版の段と項（行は括弧に書く）、`文の頭` はその文の最初の 20 字ほど、`行き先` は新しい置き場・script か hook の path:行・ADR の path のどれか、`読まれる phase` は旧版でその文が読まれた phase
- 行の数え方: hr-1-cut の T1 が外した行は、T1 の前の版（9265b6c の親）の行番号。T2 が消した行は、T2 の前の版（9265b6c）の行番号
- 行き先の path:行 は、hr-1-cut の T2 の時点で Read して、その規則を止める・通す判定のコードであることを確かめたもの
- 子 2 以降が、残りの規則の文の行を足す

## hr-1-cut T1: 経緯の文（行き先は ADR の「## 経緯」）

ADR は docs/adr/2026-12-02-handbook-router.md。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| 0. 準備 の 1（worktree で始める）（25 行） | 事例では、spec を commit しない repo の | ADR の「## 経緯」の 1 項目め | discovery |
| 0. 準備 の 5（Issue の重複の確かめ）（29 行） | 事例では、別の worktree のブランチにだけ | ADR の「## 経緯」の 2 項目め | discovery |
| A. 壁打ち の 3（まとめて承認を選んだとき）（63 行） | 事例では、L のまま 1 本の PR にした spec | ADR の「## 経緯」の 3 項目め | discovery |
| B. 合意 の 1（QA の方向性の E2E）（73 行） | 計測では、S の implementer の約半分 | ADR の「## 経緯」の 4 項目め | discovery |
| B. 合意 の 1（時間や状態で変わる要件）（73 行） | 計測では、「次の落下のタイミングで固定する」 | ADR の「## 経緯」の 5 項目め | discovery |
| B. 合意 の 1（「## 前提」を確かめてから書く）（76 行） | 計測では、「push のたびに動く」と書いた | ADR の「## 経緯」の 6 項目め | discovery |
| B. 合意 の 3（照合役と 1 段目の相談役）（84 行） | 事例では、承認の前の相談の決着に 38 分 | ADR の「## 経緯」の 7 項目め | discovery |
| C. 自走 の冒頭（agent は前景で起動し、poll しない）（94 行） | 計測では待ちだけで約 11 分失った | ADR の「## 経緯」の 8 項目め | building |
| C. 自走 の冒頭（timer を TaskStop で止める）（94 行） | 事例では合計 21 回出て、同じ問いが | ADR の「## 経緯」の 9 項目め | building |
| C. 自走 の 1（計画）（98 行） | 計測では、新しい repo の M を 2 タスクに | ADR の「## 経緯」の 10 項目め | building |
| C. 自走 の 3（評価役の起動）（101 行） | 計測では、実装した側の QA が pass にした | ADR の「## 経緯」の 11 項目め | building |
| C. 自走 の 3（結果の記録と評価役の回し直し）（104 行） | 計測では、直しの後の評価役の巡が 1 本 | ADR の「## 経緯」の 12 項目め | building |

## hr-1-cut T2: script・hook が判定している規則の文（行き先は判定の path:行）

path は plugins/spec-autopilot の下。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| A. 壁打ち の 3（L の項）（62 行） | （M のままだと `approve --goal` が「大きさ M は… | script: scripts/autopilot.py:487（申告が数えた大きさより小さいと「大きさ {stated} は{detail}より小さい」で止める） | discovery |
| A. 壁打ち の 3（まとめて承認を選んだとき）（63 行） | 初回の合意（discovery）では、`CLI lint`・`CLI approve` が… | script: scripts/autopilot.py:480・559・607（SPLIT_L は L の申告か数えた大きさを初回の合意で ERROR にする。`--goal` は :1451 で外す） | discovery |
| A. 壁打ち の 3（目的の spec）（64 行） | `--goal` を付けない approve は L で止まる | script: scripts/autopilot.py:559・607 | discovery |
| A. 壁打ち の 3（目的の spec の (1)）（64 行） | 違えば承認が ERROR | script: scripts/goal.py:166-167（`## 自走の範囲` の節が親の承認のときと違えば子の承認を断る） | discovery |
| A. 壁打ち の 3（目的の spec の (3)）（64 行） | 子の承認の起点（lint が通した中身を lint が… | script: scripts/goal.py:174（起点は承認の起点と先に承認した子の相談の後）・:168-170・176（親の目的の承認より後のこの子についての否を数え、あれば断る）・scripts/consent.py:3-5・97-107（起点は ADR 行の連番を外したハッシュ）・scripts/advisor_approval.py:242-257（否の後は聞き直しても断る） | discovery |
| A. 壁打ち の 3（目的の spec の (5)）（64 行） | （親の要件ごとの子と phase を出す。全部の要件が… | script: scripts/goal.py:245-252（子の無い要件と done でない子を ERROR にし、無ければ親を done にする） | discovery |
| A. 壁打ち の 3（目的の spec の末尾）（64 行） | このセッションが目的として承認した親に、受け持つ子の… | hook: hooks/stop.py:461-495（goal_demand。残る子か子の無い要件があれば求め、同じ文を 2 回押し返した後は放す）・scripts/goal.py:206-220（remaining。断られた子と、子のある要件を残りに数えない）・scripts/watch.py:156-176（reasons。見回り役は stop.judge と lineup_demand だけで起こし、goal_demand を読まない） | discovery |
| A. 壁打ち の 3（既存の repo）（65 行） | （差分が無い S は、lint は NOTE、`CLI approve` は ERROR… | script: scripts/autopilot.py:481-486（S で差分が無いと、承認では ERROR、lint では NOTE） | discovery |
| A. 壁打ち の 3（既存の repo）（65 行） | 大きさの行は 1 行だけ、`- 大きさ: <S\|M\|L>` の形だけを… | script: scripts/stages.py:163-174（stated_size。2 行・形の違いを ERROR にする） | discovery |
| B. 合意 の 1（要件と作り方の表）（74 行） | 要件のセルは `R<n>` だけにし、節には表と… | script: scripts/stages.py:269（表と緩めた案のほかの行を ERROR）・scripts/stages.py:285（要件のセルが `R<n>` でない行を ERROR） | discovery |
| B. 合意 の 1（自走の範囲の 6 行）（80 行） | （承認の lint が、その profile の SSO が見込みの… | script: scripts/preflight.py:131-159（sso。夜の終わりより前に切れるなら ERROR、2 倍より前なら NOTE、refresh token の形は :149-152） | discovery |
| B. 合意 の 3（lint と ADR の行）（82 行） | （無いと approve が通らない） | script: scripts/consent.py:34-41・50-57（先頭の `- ADR:` 行とそのファイルが無いと approve を断る） | discovery |
| B. 合意 の 3（lint と ADR の行）（82 行） | 本文（作り方の節を除く）では自分の ADR を名前や… | script: scripts/autopilot.py:563-566・608（本文が自分の ADR を名前・番号で指すと lint が ERROR にする） | discovery |
| B. 合意 の 4（夜通しの前提）（85 行） | GDD のワークフローが有効なら ERROR、refresh token の SSO で… | script: scripts/preflight.py:33-47（GDD の ERROR・NOTE と、夜の NOTE を出す条件）・:29（60 分）・:96-100（バッテリー）・:103（macOS の更新）・:118（keep-awake）・:131-159（SSO）・:46・51-58（keep-awake・バッテリー・更新・見回り役の NOTE は、見込みが 60 分を超えるか予算が読めないか `--goal` のときだけ）・:76-86（見回り役の NOTE）・scripts/autopilot.py:580・991-997（見込みに前に並ぶ spec の分を足す） | discovery |
| B. 合意 の 5（承認）（86 行） | approve は、承認の起点（人に示す前に `CLI lint` が通した… | script: scripts/autopilot.py:230-257・1098-1099（人の発言が起点より後に無ければ approve を断る。origin が無い transcript も断る）・scripts/consent.py:1-12・97-107（起点）・:78-81（content_sha。`- ADR:` 行の連番の桁だけを外すので、ほかの 1 文字で起点が動く）・hooks/user_prompt.py:29 | discovery |
| B. 合意 の 5（まとめて承認する）（87 行） | 依る spec のある spec は `--queue` でだけ承認でき… | script: scripts/consent.py:44-48（`--queue` なしの承認を断る）・scripts/autopilot.py:556-559（依る spec の承認は書式だけを見る）・scripts/lineup.py:155-158（承認の後に spec.md が変われば着手せず block）・:159-170（着手のときに依る spec の先端に載せ、lint を当て直し、通らなければ block） | discovery・queued |
| B. 合意 の 5（夜通しの前提の見回り役）（88 行） | 起こすのは、セッションを動かしていた claude の… | script: scripts/watch.py:1-20・37-40（QUIET_SEC・SILENT_SEC・MAX_WAKES・MODES）・:262-275（mode と回数）・:278-304（host が生きているか・書かれた時刻）・:156-176（reasons。Stop hook がそのとき止める判定になるセッションだけ）・:252-259（host の記録が無いセッションは、spec が 30 分書かれていなければ起こさずに報告する） | building |
| C. 自走 の冒頭（94 行） | （tasks.md はタスクの行・見出し・この形のメモの行だけ… | script: scripts/autopilot.py:651-654（tasks.md の行の形が読めなければ ERROR） | building |
| C. 自走 の冒頭（94 行） | 要件・QA の方向性・制約などほかの節は、承認の後に… | script: scripts/autopilot.py:713-722（check。承認の後の spec.md の変更と、`- ADR:` 行とファイル名の不一致を ERROR にする）・scripts/building.py:20-26（sha。`- ADR:` 行の連番の桁を外すので、改番では落ちない） | building |
| L. 軽量フロー の 1（145 行） | （ADR を commit するなら、…当たると check が止める） | script: scripts/light_rules.py:12-14・148-160（保護 path に触れると check が止める。`*guardrails*` は既定の保護） | 軽量フロー（discovery） |
| L. 軽量フロー の 1（145 行） | （人が見ないまま打たないよう approve が断る。 | script: scripts/light_rules.py:134-137（`デプロイの起動`・`ロールバック` が許可の値以外だと断る） | 軽量フロー（discovery） |
| L. 軽量フロー の 2（146 行） | fable-advisor の最後の返答が `承認: 可` の 1 行で… | script: scripts/light.py:42-44（m_errors。M は reply_errors の記録が揃うときだけ通す）・scripts/advisor_approval.py:214-220（`承認: 可` がちょうど 1 本でなければ ERROR）・:221-238（`判定: 反証なし` の行の検査） | 軽量フロー（discovery） |
| L. 軽量フロー の 2（146 行） | M は `- QA の書き込み先:` が空でないか、「## 前提」に… | script: scripts/light_rules.py:97-110・scripts/light.py:67-69（M は書き込み先と未確認の前提があれば approve を断る） | 軽量フロー（discovery） |
| L. 軽量フロー の 3（止まる条件）（148 行） | 判定は、init の時点の commit（承認の前の試作の commit も… | script: scripts/light_rules.py:12-85（既定の保護・設定の読み方・pathspec・起点との差・spec の置き場の扱い）・scripts/light.py:74-80（init の時点の commit を起点にし、init より後の変更が承認の前から保護 path に当たっていれば approve を断る） | 軽量フロー（discovery・building） |
| L. 軽量フロー の 3（コマンドを打たない）（149 行） | `## 自走の範囲` の見出し（この綴りのまま数える）は 1 つだけ… | script: scripts/light_rules.py:113-137（見出しの数・行の形・デプロイの起動とロールバックの許可の値。approve は scripts/light.py:70、check は scripts/light_rules.py:152） | 軽量フロー（building） |
| L. 軽量フロー の 5（限界）（151 行） | 依る spec のある spec と、`- 大きさ:` が S か M でない… | script: scripts/light.py:62-63（依る spec のある spec を断る）・scripts/light_rules.py:101-102（S か M だけを受ける） | 軽量フロー（discovery） |
| L. 軽量フロー の 5（限界）（151 行） | `- デプロイの起動:`・`- ロールバック:` をコマンドにした spec は… | script: scripts/light_rules.py:113-137・152（approve が断り、再承認の後も check が止める） | 軽量フロー（discovery・building） |
| 夜の間の承認し直し（167 行） | （`CLI approve --by-advisor` が ERROR で動いた要件の番号を… | script: scripts/advisor_approval.py:65-71（満たすかが `全部` から `一部` に動いた要件の番号を出し、`一部` から `全部` は通す） | blocked |
| 夜の間の承認し直し の 2（170 行） | （無い起動・2 本以上の起動は、どの spec についての… | script: scripts/advisor_approval.py:12-13・105（prompt に `spec のディレクトリ:` の行がちょうど 1 本ある起動だけを数える） | blocked |
| 夜の間の承認し直し の 2（170 行） | 数えられるのは、承認の起点（lint が通した中身を… | script: scripts/advisor_approval.py:7・268（reply_errors は since より後の起動だけを数える）・scripts/consent.py:97-107（起点）・scripts/autopilot.py:1042-1046（since_of。block の後は block の時刻を起点にする） | blocked |
| 夜の間の承認し直し の 3（171 行） | `判定: 反証なし（確かめられない <k> / <n>）` の行が出て… | script: scripts/advisor_approval.py:221-238（`判定: 反証なし（確かめられない <k> / <n>）` の形と、k から未確認の前提と同じ点を指す主張を引いた数が 0 でなければ ERROR）・:260-290（reply_errors が両方の返答を見る） | blocked |
| 夜の間の承認し直し の 4（172 行） | 2 と 3 の記録が揃っていないか、`承認: 否`・`反証あり`… | script: scripts/advisor_approval.py:242-257（否の後は聞き直しても断る）・:260（reply_errors が記録の不足・否・反証ありで ERROR にする） | blocked |

## hr-2 T2: 動かした項（行き先は段のファイル references/stages/prepare-a.md の path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-2 の T2 の前の版（1c3c40a4）の commands/autopilot.md の行。文は 1 文字も変えず、元の見出しと項の番号を保つ。「0. 準備」「A. 壁打ち」の見出しと「読む」の 1 行は振り分け役 commands/autopilot.md に残る。hr-1-cut の表の同じ項の行（消した文）は、そのまま行き先が判定のコードや ADR である。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| 0. 準備 の 1（25 行） | worktree で始める（main・m | 段のファイル: references/stages/prepare-a.md:5（文は動かしただけ） | discovery |
| 0. 準備 の 2（26 行） | 既存の repo（docs/specs・ | 段のファイル: references/stages/prepare-a.md:6（文は動かしただけ） | discovery |
| 0. 準備 の 3（27 行） | `.claude/gdd-dev.loc | 段のファイル: references/stages/prepare-a.md:7（文は動かしただけ） | discovery |
| 0. 準備 の 4（28 行） | 対象の repo の `.claude/ | 段のファイル: references/stages/prepare-a.md:8（文は動かしただけ） | discovery |
| 0. 準備 の 5（29 行） | 依頼が Issue の番号を名指ししたら | 段のファイル: references/stages/prepare-a.md:9（文は動かしただけ） | discovery |
| A. 壁打ち の冒頭（33 行） | 最初の依頼は、本当に欲しいものを正しく表 | 段のファイル: references/stages/prepare-a.md:13（文は動かしただけ） | discovery |
| A. 壁打ち の最初に分ける（35 行） | 最初に分ける: 最初の返事の前に、依頼に | 段のファイル: references/stages/prepare-a.md:15（文は動かしただけ） | discovery |
| A. 壁打ち の 0（37 行） | 何を作るかの見当が付いたら、すぐに `C | 段のファイル: references/stages/prepare-a.md:17（文は動かしただけ） | discovery |
| A. 壁打ち の 0（playbook の索引）（38 行） | 作業の種類が分かったら、最初の草案より前 | 段のファイル: references/stages/prepare-a.md:18（文は動かしただけ） | discovery |
| A. 壁打ち の 0（playbook の置き場）（48 行） | 置き場は `references/pla | 段のファイル: references/stages/prepare-a.md:28（文は動かしただけ） | discovery |
| A. 壁打ち の 1（49 行） | 依頼を自分の言葉で言い直し、なぜ欲しいの | 段のファイル: references/stages/prepare-a.md:29（文は動かしただけ） | discovery |
| A. 壁打ち の 2（50 行） | 問いは 1 回に 1 つ。人に問うのは、 | 段のファイル: references/stages/prepare-a.md:30（文は動かしただけ） | discovery |
| A. 壁打ち の 2（明示された依頼）（51 行） | 要件と完了条件が明示された依頼では、最初 | 段のファイル: references/stages/prepare-a.md:31（文は動かしただけ） | discovery |
| A. 壁打ち の 2（草案を後回しにしない）（52 行） | 草案を後回しにして問いだけを返すと、承認 | 段のファイル: references/stages/prepare-a.md:32（文は動かしただけ） | discovery |
| A. 壁打ち の 2（S と新しい repo の M の試作）（53 行） | S と、新しく作る repo の M（` | 段のファイル: references/stages/prepare-a.md:33（文は動かしただけ） | discovery |
| A. 壁打ち の 3（大きさの表）（54 行） | 大きさを決める。深さと予算の既定は次のと | 段のファイル: references/stages/prepare-a.md:34（文は動かしただけ） | discovery |
| A. 壁打ち の 3（L）（62 行） | L の依頼で spec を分けるときの既 | 段のファイル: references/stages/prepare-a.md:42（文は動かしただけ） | discovery |
| A. 壁打ち の 3（まとめて承認を選んだとき）（63 行） | まとめて承認を選んだとき: L は 1  | 段のファイル: references/stages/prepare-a.md:43（文は動かしただけ） | discovery |
| A. 壁打ち の 3（目的の spec）（64 行） | 目的の spec（人が 1 回承認し、夜 | 段のファイル: references/stages/prepare-a.md:44（文は動かしただけ） | discovery |
| A. 壁打ち の 3（既存の repo）（65 行） | 既存の repo では、大きさを `CL | 段のファイル: references/stages/prepare-a.md:45（文は動かしただけ） | discovery |
| A. 壁打ち の 3（feature の草案）（67 行） | 機能を足す・変える spec（playb | 段のファイル: references/stages/prepare-a.md:47（文は動かしただけ） | discovery |
| A. 壁打ち の 4（68 行） | 作り方の案を、先に価値観（repo と利 | 段のファイル: references/stages/prepare-a.md:48（文は動かしただけ） | discovery |
| A. 壁打ち の 5（69 行） | 明示された依頼の壁打ちは S なら 1〜 | 段のファイル: references/stages/prepare-a.md:49（文は動かしただけ） | discovery |

## hr-3 T2: 動かした項（行き先は段のファイル references/stages/b-agree.md の path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-3 の T2 の前の版（604addf）の commands/autopilot.md の行。文は 1 文字も変えず、元の見出しと項の番号を保つ。「B. 合意」の見出しと「読む」の 1 行は振り分け役 commands/autopilot.md に残る。hr-1-cut の表の同じ項の行（消した文）は、そのまま行き先が判定のコードや ADR である。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| B. 合意 の 1（33 行） | A の 0 で作った `docs/spe | 段のファイル: references/stages/b-agree.md:5（文は動かしただけ） | discovery |
| B. 合意 の 1（要件と作り方の表）（34 行） | 「## 作り方」の後ろに「## 要件と作 | 段のファイル: references/stages/b-agree.md:6（文は動かしただけ） | discovery |
| B. 合意 の 1（影響範囲と変えない挙動）（35 行） | 既存の repo では「## 影響範囲」 | 段のファイル: references/stages/b-agree.md:7（文は動かしただけ） | discovery |
| B. 合意 の 1（前提）（36 行） | 「## 前提」を埋める（`CLI lin | 段のファイル: references/stages/b-agree.md:8（文は動かしただけ） | discovery |
| B. 合意 の 1（IaC）（37 行） | IaC（Terraform など）で環境 | 段のファイル: references/stages/b-agree.md:9（文は動かしただけ） | discovery |
| B. 合意 の 1（QA の方向性の表）（38 行） | QA の方向性の表の段の列（`\| 要件  | 段のファイル: references/stages/b-agree.md:10（文は動かしただけ） | discovery |
| B. 合意 の 1（外部サービス）（39 行） | 外部サービス（AWS・Slack・LLM | 段のファイル: references/stages/b-agree.md:11（文は動かしただけ） | discovery |
| B. 合意 の 1（自走の範囲の 6 行）（40 行） | 「## 自走の範囲」の 6 行を埋める（ | 段のファイル: references/stages/b-agree.md:12（文は動かしただけ） | discovery |
| B. 合意 の 2（41 行） | 作り方の選択を ADR にする（`ref | 段のファイル: references/stages/b-agree.md:13（文は動かしただけ） | discovery |
| B. 合意 の 3（42 行） | `CLI lint <dir>` を通す | 段のファイル: references/stages/b-agree.md:14（文は動かしただけ） | discovery |
| B. 合意 の 3（壁打ちの道）（43 行） | `commands/spec.md` の | 段のファイル: references/stages/b-agree.md:15（文は動かしただけ） | discovery |
| B. 合意 の 3（lint の後の said.py）（44 行） | 大きさと既存の repo かによらず、l | 段のファイル: references/stages/b-agree.md:16（文は動かしただけ） | discovery |
| B. 合意 の 4（45 行） | spec を人に示して承認をもらう。「# | 段のファイル: references/stages/b-agree.md:17（文は動かしただけ） | discovery |
| B. 合意 の 5（46 行） | 承認の返事を受けたら `CLI appr | 段のファイル: references/stages/b-agree.md:18（文は動かしただけ） | discovery |
| B. 合意 の 5（まとめて承認する）（47 行） | **まとめて承認する**（寝る前に複数の | 段のファイル: references/stages/b-agree.md:19（文は動かしただけ） | discovery |
| B. 合意 の 5（夜通しの前提の見回り役）（48 行） | **夜通しの前提（見回り役）**: Cl | 段のファイル: references/stages/b-agree.md:20（文は動かしただけ） | discovery |
| B. 合意 の末尾（承認の前）（50 行） | 承認の前に、コードを書かない・依存を入れ | 段のファイル: references/stages/b-agree.md:22（文は動かしただけ） | discovery |

## hr-4 T2: 動かした項（行き先は段のファイル references/stages/c-build.md・c-after-done.md の path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-4 の T2 の前の版（b86b40e）の commands/autopilot.md の行。文は 1 文字も変えず、元の見出しと項の番号を保つ。「C. 自走」の見出しと「読む」の 1 行は振り分け役 commands/autopilot.md に残る。C の本体（35-57 行）は c-build.md、「### done の後に直しを頼まれたとき」と「### 行き詰まり」（58-74 行）は c-after-done.md に入る。hr-1-cut の表の同じ項の行（消した文）は、そのまま行き先が判定のコードや ADR である。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| C. 自走 の見出し（35 行） | ## C. 自走 | 段のファイル: references/stages/c-build.md:3（文は動かしただけ） | building |
| C. 自走 の冒頭（人に確認しない）（37 行） | ここからは人に確認しない。impleme | 段のファイル: references/stages/c-build.md:5（文は動かしただけ） | building |
| C. 自走 の冒頭（自走の範囲の中の操作）（39 行） | 承認した「## 自走の範囲」の中の操作（ | 段のファイル: references/stages/c-build.md:7（文は動かしただけ） | building |
| C. 自走 の 1（計画）（41 行） | 1. **計画**: tasks.md  | 段のファイル: references/stages/c-build.md:9（文は動かしただけ） | building |
| C. 自走 の 2（実装）（42 行） | 2. **実装**: 実装役を起動する直 | 段のファイル: references/stages/c-build.md:10（文は動かしただけ） | building |
| C. 自走 の 2（実装のテスト）（43 行） | - テスト（既存の repo では | 段のファイル: references/stages/c-build.md:11（文は動かしただけ） | building |
| C. 自走 の 3（評価）（44 行） | 3. **評価（QA とレビュー）**: | 段のファイル: references/stages/c-build.md:12（文は動かしただけ） | building |
| C. 自走 の 3（評価役の起動）（45 行） | - 評価役を起動する前に、実装役が | 段のファイル: references/stages/c-build.md:13（文は動かしただけ） | building |
| C. 自走 の 3（結果の記録）（46 行） | - 返った要件ごとの行を qa.m | 段のファイル: references/stages/c-build.md:14（文は動かしただけ） | building |
| C. 自走 の 3（結果の渡し方）（47 行） | - 結果を `CLI review | 段のファイル: references/stages/c-build.md:15（文は動かしただけ） | building |
| C. 自走 の 3（評価役に差し込む観点）（48 行） | - 評価役に差し込む観点は、spe | 段のファイル: references/stages/c-build.md:16（文は動かしただけ） | building |
| C. 自走 の 3（段を上げる）（49 行） | - **段を上げる**: 実装役の | 段のファイル: references/stages/c-build.md:17（文は動かしただけ） | building |
| C. 自走 の 3（直し方）（50 行） | - **直し方**: 指摘をそのま | 段のファイル: references/stages/c-build.md:18（文は動かしただけ） | building |
| C. 自走 の 3（差分の外の原因）（51 行） | - 評価役が `原因: 差分の外` | 段のファイル: references/stages/c-build.md:19（文は動かしただけ） | building |
| C. 自走 の 3（止める条件）（52 行） | - high none になるまで | 段のファイル: references/stages/c-build.md:20（文は動かしただけ） | building |
| C. 自走 の 4（完了の検査）（53 行） | 4. **完了の検査**: `rm -r | 段のファイル: references/stages/c-build.md:21（文は動かしただけ） | building |
| C. 自走 の 5（PR）（54 行） | 5. **PR**: 作業ブランチを p | 段のファイル: references/stages/c-build.md:22（文は動かしただけ） | building |
| C. 自走 の 5（PR の既存の repo の分岐）（55 行） | - 範囲が「PR まで」の既存の  | 段のファイル: references/stages/c-build.md:23（文は動かしただけ） | building |
| C. 自走 の 6（報告）（56 行） | 6. **報告**: 要件ごとの充足、Q | 段のファイル: references/stages/c-build.md:24（文は動かしただけ） | building |
| C. 自走 の見出し（58 行） | ### done の後に直しを頼まれたとき | 段のファイル: references/stages/c-after-done.md:3（文は動かしただけ） | done |
| C. 自走 の done の後に直しを頼まれたとき（導入）（60 行） | PR のレビューや人の指摘で直しを頼まれ | 段のファイル: references/stages/c-after-done.md:5（文は動かしただけ） | done |
| C. 自走 の done の後（要件の中に収まる直し）（62 行） | - 直しが今の要件の中に収まるなら、sp | 段のファイル: references/stages/c-after-done.md:7（文は動かしただけ） | done |
| C. 自走 の done の後（要件・QA の方向性・制約を変える直し）（63 行） | - 要件・QA の方向性・制約を変える直 | 段のファイル: references/stages/c-after-done.md:8（文は動かしただけ） | done |
| C. 自走 の done の後（戻ったあとの C のやり直し）（64 行） | - 戻ったら C の 1〜4 をやり直す | 段のファイル: references/stages/c-after-done.md:9（文は動かしただけ） | done |
| C. 自走 の done の後（確認するだけのとき）（65 行） | - done の後に人に確認するだけなら | 段のファイル: references/stages/c-after-done.md:10（文は動かしただけ） | done |
| C. 自走 の done の後（「## 制約」の無い旧い spec）（66 行） | - この版より前に作った spec に「 | 段のファイル: references/stages/c-after-done.md:11（文は動かしただけ） | done |
| C. 自走 の done の後（「## 前提」の無い旧い spec）（67 行） | - この版より前に作った spec に「 | 段のファイル: references/stages/c-after-done.md:12（文は動かしただけ） | done |
| C. 自走 の done の後（state.json）（68 行） | - state.json を手で書き換え | 段のファイル: references/stages/c-after-done.md:13（文は動かしただけ） | done |
| C. 自走 の done の後（合意し直しの照合）（69 行） | - 合意し直しの照合: `autopil | 段のファイル: references/stages/c-after-done.md:14（文は動かしただけ） | done |
| C. 自走 の見出し（71 行） | ### 行き詰まり | 段のファイル: references/stages/c-after-done.md:16（文は動かしただけ） | building |
| C. 自走 の 行き詰まり（73 行） | `references/dead-end | 段のファイル: references/stages/c-after-done.md:18（文は動かしただけ） | building |

## hr-5 T2: 動かした項（行き先は段のファイル references/stages/return.md・light.md の path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-5 の T2 の前の版（5197626）の commands/autopilot.md の行。文は 1 文字も変えず、元の見出しと項の番号を保つ。「中断・引き継ぎ・compaction の後の再開」「L. 軽量フロー（人との spec 合意を省く）」「人に戻るとき」の見出しと「読む」の 1 行は振り分け役 commands/autopilot.md に残る。中断・再開（39-46 行）と人に戻るとき（60-82 行）は return.md、L. 軽量フロー（48-58 行）は light.md に入る。hr-1-cut の表の同じ項の行（消した文）は、そのまま行き先が判定のコードや ADR である。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| 中断・再開 の見出し（39 行） | ## 中断・引き継ぎ・compactio | 段のファイル: references/stages/return.md:3（文は動かしただけ） | building |
| 中断・再開 の冒頭（正本）（41 行） | 状態は repo のファイル（spec. | 段のファイル: references/stages/return.md:5（文は動かしただけ） | building |
| 中断・再開（中断）（43 行） | - 中断: いつ止めてもよい（Esc・利 | 段のファイル: references/stages/return.md:7（文は動かしただけ） | building |
| 中断・再開（再開）（44 行） | - 再開: 同じセッションを開き直す・c | 段のファイル: references/stages/return.md:8（文は動かしただけ） | building |
| 中断・再開（Stop hook）（45 行） | - Stop hook が止めるのは、自 | 段のファイル: references/stages/return.md:9（文は動かしただけ） | building |
| 中断・再開（別アカウントへの引き継ぎ）（46 行） | - 別アカウントへの引き継ぎ・/clea | 段のファイル: references/stages/return.md:10（文は動かしただけ） | building |
| L. 軽量フロー の見出し（48 行） | ## L. 軽量フロー（人との spec | 段のファイル: references/stages/light.md:3（文は動かしただけ） | discovery |
| L. 軽量フロー の冒頭（入れる条件）（50 行） | 入れるのは、受入条件が Issue に書 | 段のファイル: references/stages/light.md:5（文は動かしただけ） | discovery |
| L. 軽量フロー の 1（52 行） | 1. 「## 0. 準備」の 5（Iss | 段のファイル: references/stages/light.md:7（文は動かしただけ） | discovery |
| L. 軽量フロー の 2（53 行） | 2. `CLI lint <dir>`  | 段のファイル: references/stages/light.md:8（文は動かしただけ） | discovery |
| L. 軽量フロー の 3（54 行） | 3. ここからは C の自走と同じ（TD | 段のファイル: references/stages/light.md:9（文は動かしただけ） | discovery |
| L. 軽量フロー の 3（止まる条件）（55 行） | - **止まる条件**: 保護された p | 段のファイル: references/stages/light.md:10（文は動かしただけ） | discovery |
| L. 軽量フロー の 3（コマンドを打たない）（56 行） | - **コマンドを打たない**: 止まっ | 段のファイル: references/stages/light.md:11（文は動かしただけ） | discovery |
| L. 軽量フロー の 4（57 行） | 4. block・done の後の `C | 段のファイル: references/stages/light.md:12（文は動かしただけ） | discovery |
| L. 軽量フロー の 5（限界）（58 行） | 5. 限界: 設定の中身は、Git LF | 段のファイル: references/stages/light.md:13（文は動かしただけ） | discovery |
| 人に戻るとき の見出し（60 行） | ## 人に戻るとき | 段のファイル: references/stages/return.md:12（文は動かしただけ） | blocked |
| 人に戻るとき（block を打つ）（62 行） | `CLI block <dir> --r | 段のファイル: references/stages/return.md:14（文は動かしただけ） | blocked |
| 人に戻るとき（--outside）（64 行） | 原因が spec の外（差分の外のテスト | 段のファイル: references/stages/return.md:16（文は動かしただけ） | blocked |
| 人に戻るとき（承認し直しの手順を先に回す）（66 行） | `--outside` でない bloc | 段のファイル: references/stages/return.md:18（文は動かしただけ） | blocked |
| 人に戻るとき（1 通に書く: 満たせない要件）（68 行） | - 満たせない要件（番号と、要件の中身を | 段のファイル: references/stages/return.md:20（文は動かしただけ） | blocked |
| 人に戻るとき（1 通に書く: 試したこと）（69 行） | - 試したこと（ADR）と、その証拠（コ | 段のファイル: references/stages/return.md:21（文は動かしただけ） | blocked |
| 人に戻るとき（1 通に書く: 選択肢）（70 行） | - 選択肢（要件を緩める・制約を外す・作 | 段のファイル: references/stages/return.md:22（文は動かしただけ） | blocked |
| 人に戻るとき（人に問うもの）（72 行） | この 1 通で人に問うのは、(a) 答え | 段のファイル: references/stages/return.md:24（文は動かしただけ） | blocked |
| 人に戻るとき（承認し直しの導入）（74 行） | block の後の承認し直し（承認を記録 | 段のファイル: references/stages/return.md:26（文は動かしただけ） | blocked |
| 人に戻るとき の承認し直しの 1（76 行） | 1. spec を直し、`CLI lin | 段のファイル: references/stages/return.md:28（文は動かしただけ） | blocked |
| 人に戻るとき の承認し直しの 2（77 行） | 2. `spec-autopilot:f | 段のファイル: references/stages/return.md:29（文は動かしただけ） | blocked |
| 人に戻るとき の承認し直しの 3（78 行） | 3. 返った推奨を、`reference | 段のファイル: references/stages/return.md:30（文は動かしただけ） | blocked |
| 人に戻るとき の承認し直しの 4（79 行） | 4. `CLI approve <dir | 段のファイル: references/stages/return.md:31（文は動かしただけ） | blocked |
| 人に戻るとき の承認し直しの 5（80 行） | 5. 通った巡は、approved_by | 段のファイル: references/stages/return.md:32（文は動かしただけ） | blocked |
| 人に戻るとき（返事を受けたら）（82 行） | 返事を受けたら spec を直し（この版 | 段のファイル: references/stages/return.md:34（文は動かしただけ） | blocked |

## hr-6b T2: 動かした文と直した名指し（行き先は原則のファイル・段のファイルの path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-6b の T2 の前の版（9997fe2）の commands/autopilot.md と references/playbooks/iac.md の行。「人に問う・示す文は…」は asking.md へ 1 文字も変えず動かし、振り分け役の元の位置には phase の表と原則の索引（references/principles/index.md）を指す 1 行を置いた。iac.md の名指しは、振り分け役の C の安全規則が段のファイルへ動いた後の行き先に直した。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| 振り分け役の頭（問いの書き方を読む規則）（commands/autopilot.md:21） | 人に問う・示す文は、done より前の | 原則のファイル: references/principles/asking.md:9（文は動かしただけ。commands/autopilot.md は原則の索引を指す 1 行） | discovery |
| playbook iac の apply の名指し（references/playbooks/iac.md:10） | agent は apply を打たない（`comm | 段のファイル: references/stages/c-build.md（C の頭の安全規則。iac.md:10 の名指しを直した） | discovery |

## hr-7 T2: 直した名指し（行き先は段のファイル references/stages/ の下。文は名指しの path だけを直した）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-7 の T2 の前の版（8152ec7）の行。項の番号はそのまま。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| commands/spec.md:10（C） | この本文の `CLI <sub> ...` は | 段のファイル: references/stages/c-build.md（C） | discovery |
| commands/spec.md:16・17（0. 準備） | - 両方明示されている: 壁打ちに入らず | 段のファイル: references/stages/prepare-a.md（0. 準備） | discovery |
| commands/spec.md:27（人に戻るとき・C の 6・done の後に直しを頼まれたとき） | 人に問う・示す文（壁打ちの問い | 段のファイル: references/stages/return.md（人に戻るとき）・c-build.md（C の 6）・c-after-done.md（done の後に直しを頼まれたとき） | discovery |
| commands/spec.md:41（0. 準備の 5） | 次の 2 つだけを返す（例外: | 段のファイル: references/stages/prepare-a.md（0. 準備の 5） | discovery |
| commands/spec.md:58・59（0. 準備・A の 0・B の 1・2） | 1. `commands/autopilot.md` の「## 0. 準備」を | 段のファイル: references/stages/prepare-a.md（0. 準備・A の 0）・b-agree.md（B の 1・2） | discovery |
| commands/spec.md:61・63・65（B の 3・4・5） | 4. 先に said.py を実行し | 段のファイル: references/stages/b-agree.md（B の 3・4・5） | discovery |
| references/existing-repo.md:3（A の 0・3・B の 1） | 既存の repo の spec では | 段のファイル: references/stages/prepare-a.md（A の 0・3）・b-agree.md（B の 1） | discovery |
| references/existing-repo.md:23・24（A の 3・C の 5） | 初回の合意で数えた大きさが L なら | 段のファイル: references/stages/prepare-a.md（A の 3）・c-build.md（C の 5） | discovery |
| references/playbooks/feature.md:21（C の 3） | 種類に固有の観点は無い | 段のファイル: references/stages/c-build.md（C の 3） | discovery |
| agents/autopilot-reviewer.md:11・autopilot-reviewer-fable.md:11・autopilot-reviewer-xhigh.md:11（C の 3） | 起動の prompt に観点が渡されたら | 段のファイル: references/stages/c-build.md（C の 3。xhigh は同じ文なので同じ PR で直した） | building |

## hr-8 T2: 旧版の項と対応表の行の突き合わせ・status と名指しの行き先

旧版は 771acd80（親の init の時点）の commands/autopilot.md（175 行）。path は plugins/spec-autopilot の下。

項の数（番号つきの項 32 と `- ` の項 47 の 79）と、hr-2〜hr-5 の「動かした項」の表の行の数（項の行と、項でない行に分けて）を、段ごとに突き合わせた。各項に行が 1 つあり、行き先の空の行は 0 件。表の残り 22 行は、見出し・段の冒頭・末尾の段落の行で、項に数えない。欠けた項の行は無く、足した行は下の 4 行（この子が触れた名指しと、phase の表の行き先）だけ。

| 段 | 旧版の項の数 | 行の表 | 表の行の数 | 項でない行（見出し・冒頭・末尾の段落） |
|---|---|---|---|---|
| 0. 準備・A. 壁打ち | 20 | hr-2 | 20 | 3 |
| B. 合意 | 16 | hr-3 | 16 | 1 |
| C. 自走（1〜6 の項と `- ` の項）と done の後（`- ` 8 項） | 24 | hr-4 | 24 | 7 |
| 中断・引き継ぎ・compaction の後の再開 | 4 | hr-5（30 行。下の 3 段で項 19・項でない 11） | 4 | 2 |
| L. 軽量フロー | 7 | hr-5 | 7 | 2 |
| 人に戻るとき | 8 | hr-5 | 8 | 7 |
| 合計 | 79 | hr-2〜hr-5 | 79 + 22 = 101 | 22 |

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| 振り分け役の phase の表（commands/autopilot.md:6-22 の段の表の後。今の振り分け役の「今の phase ごとに、次に読む段のファイル」） | 今の phase（`CLI status <di | script: scripts/handbook.py:15-26（next_file。表の行き先と同じ。tests/test_handbook.py が表と突き合わせる）・scripts/autopilot.py:1254-1255（status が `次に読む:` の行を出し、SessionStart も status の行をそのまま出す） | 全 phase |
| 夜の間の承認し直し の 2（170 行。advisor_approval.py:37 の名指し） | 起動の prompt に、どの spec に | script: scripts/advisor_approval.py:37（名指しを references/advisor-rule.md・references/stages/return.md に直した。判定は変えない） | blocked |
| 異常の型の注記（scripts/transcript.py:8 の名指し） | 自走の異常: 手順（commands/au | script: scripts/transcript.py:8（名指しを振り分け役と references/stages/ の段のファイルに直した。数え方は変えない） | building |
| tests/test_advisor_approval.py:28-30（asking の docstring） | 相談役・検証役の起動の prompt | script: tests/test_advisor_approval.py:29（advisor_approval.py:37 と同じ段のファイルに直した） | blocked |

## hr-6 T2: 動かした文と消した重複の句（行き先は原則のファイル references/principles/asking.md・no-waiting.md の path:行）

path は plugins/spec-autopilot の下。行の数え方: 旧版の行は hr-6 の T2 の前の版（347d602。段のファイルの文は 5934010 と同じ）の references/stages/ の行。A の 2 の範囲の文は asking.md へ 1 文字も変えず動かし、人に戻るときの同じ範囲の句は消して asking.md を指す 1 文に替え、C の頭の「ここからは人に確認しない。」は no-waiting.md へ動かした。段のファイルの元の位置には、原則を指す 1 文を置く。

| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |
|---|---|---|---|
| A の 2 の人に問う範囲の文（references/stages/prepare-a.md:30） | 人に問うのは、(a) 答えを人しか | 原則のファイル: references/principles/asking.md:5（文は動かしただけ。prepare-a.md:30 は asking.md を指す 1 文） | discovery |
| 人に戻るとき（人に問う範囲の句）（references/stages/return.md:24） | この 1 通で人に問うのは、(a) 答 | 原則のファイル: references/principles/asking.md:5（句は消して重複を無くし、return.md:24 は asking.md を指す 1 文。範囲の中身は A の 2 の文と同じ） | blocked |
| C. 自走 の頭（references/stages/c-build.md:5） | ここからは人に確認しない。 | 原則のファイル: references/principles/no-waiting.md:5（文は動かしただけ。c-build.md:5 は no-waiting.md を指す 1 文） | building |
