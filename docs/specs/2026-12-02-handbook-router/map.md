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
| A. 壁打ち の 3（まとめて承認を選んだとき）（63 行） | 初回の合意（discovery）では、`CLI lint`・`CLI approve` が… | script: scripts/autopilot.py:480・559・607（SPLIT_L は L の申告か数えた大きさを初回の合意で ERROR にする。`--goal` は :1447 で外す） | discovery |
| A. 壁打ち の 3（目的の spec）（64 行） | `--goal` を付けない approve は L で止まる | script: scripts/autopilot.py:559・607 | discovery |
| A. 壁打ち の 3（目的の spec の (1)）（64 行） | 違えば承認が ERROR | script: scripts/goal.py:166-167（`## 自走の範囲` の節が親の承認のときと違えば子の承認を断る） | discovery |
| A. 壁打ち の 3（目的の spec の (3)）（64 行） | 子の承認の起点（lint が通した中身を lint が… | script: scripts/goal.py:174（起点は承認の起点と先に承認した子の相談の後）・:168-170・176（親の目的の承認より後のこの子についての否を数え、あれば断る）・scripts/consent.py:3-5・97-107（起点は ADR 行の連番を外したハッシュ）・scripts/advisor_approval.py:242-257（否の後は聞き直しても断る） | discovery |
| A. 壁打ち の 3（目的の spec の (5)）（64 行） | （親の要件ごとの子と phase を出す。全部の要件が… | script: scripts/goal.py:245-252（子の無い要件と done でない子を ERROR にし、無ければ親を done にする） | discovery |
| A. 壁打ち の 3（目的の spec の末尾）（64 行） | このセッションが目的として承認した親に、受け持つ子の… | hook: hooks/stop.py:461-495（goal_demand。残る子か子の無い要件があれば求め、同じ文を 2 回押し返した後は放す）・scripts/goal.py:206-220（remaining。断られた子と、子のある要件を残りに数えない）・scripts/watch.py:156-176（reasons。見回り役は stop.judge と lineup_demand だけで起こし、goal_demand を読まない） | discovery |
| A. 壁打ち の 3（既存の repo）（65 行） | （差分が無い S は、lint は NOTE、`CLI approve` は ERROR… | script: scripts/autopilot.py:481-486（S で差分が無いと、承認では ERROR、lint では NOTE） | discovery |
| A. 壁打ち の 3（既存の repo）（65 行） | 大きさの行は 1 行だけ、`- 大きさ: <S\|M\|L>` の形だけを… | script: scripts/stages.py:149-160（stated_size。2 行・形の違いを ERROR にする） | discovery |
| B. 合意 の 1（要件と作り方の表）（74 行） | 要件のセルは `R<n>` だけにし、節には表と… | script: scripts/stages.py:255（表と緩めた案のほかの行を ERROR）・scripts/stages.py:271（要件のセルが `R<n>` でない行を ERROR） | discovery |
| B. 合意 の 1（自走の範囲の 6 行）（80 行） | （承認の lint が、その profile の SSO が見込みの… | script: scripts/preflight.py:131-159（sso。夜の終わりより前に切れるなら ERROR、2 倍より前なら NOTE、refresh token の形は :149-152） | discovery |
| B. 合意 の 3（lint と ADR の行）（82 行） | （無いと approve が通らない） | script: scripts/consent.py:34-41・50-57（先頭の `- ADR:` 行とそのファイルが無いと approve を断る） | discovery |
| B. 合意 の 3（lint と ADR の行）（82 行） | 本文（作り方の節を除く）では自分の ADR を名前や… | script: scripts/autopilot.py:563-566・608（本文が自分の ADR を名前・番号で指すと lint が ERROR にする） | discovery |
| B. 合意 の 4（夜通しの前提）（85 行） | GDD のワークフローが有効なら ERROR、refresh token の SSO で… | script: scripts/preflight.py:33-47（GDD の ERROR・NOTE と、夜の NOTE を出す条件）・:29（60 分）・:96-100（バッテリー）・:103（macOS の更新）・:118（keep-awake）・:131-159（SSO）・:46・51-58（keep-awake・バッテリー・更新・見回り役の NOTE は、見込みが 60 分を超えるか予算が読めないか `--goal` のときだけ）・:76-86（見回り役の NOTE）・scripts/autopilot.py:580・991-997（見込みに前に並ぶ spec の分を足す） | discovery |
| B. 合意 の 5（承認）（86 行） | approve は、承認の起点（人に示す前に `CLI lint` が通した… | script: scripts/autopilot.py:230-257・1096-1097（人の発言が起点より後に無ければ approve を断る。origin が無い transcript も断る）・scripts/consent.py:1-12・97-107（起点）・:78-81（content_sha。`- ADR:` 行の連番の桁だけを外すので、ほかの 1 文字で起点が動く）・hooks/user_prompt.py:29 | discovery |
| B. 合意 の 5（まとめて承認する）（87 行） | 依る spec のある spec は `--queue` でだけ承認でき… | script: scripts/consent.py:44-48（`--queue` なしの承認を断る）・scripts/autopilot.py:556-559（依る spec の承認は書式だけを見る）・scripts/lineup.py:168-171（承認の後に spec.md が変われば着手せず block）・:172-183（着手のときに依る spec の先端に載せ、lint を当て直し、通らなければ block） | discovery・queued |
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
