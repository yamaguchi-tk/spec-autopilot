# ADR: 照合の ERROR の文に起点の sha と種類の語を入れ、写しと文書をそろえる

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-batch-origin-wording
- 親: docs/adr/2026-12-01-open-issues-batch.md

## Context
目的の spec（2026-12-01-open-issues-batch）の R6（#84）を受け持つ。影響範囲と前提の照合の ERROR の文は「init の時点の commit」と言うが、依る spec の着手では照合の起点が依る spec の先端に置き換わる（lineup.py が state.json の start を書き換える）。同じ文を、同値のテストの写し（tests/autopilot_before.py・premises_before.py）と文書 3 本が持つ。 親の作り方は子を 3 本（子 1 = R1〜R4、子 2 = R5〜R9、子 3 = R10〜R12）とした。子 2 と子 3 は、lint が影響範囲から大きさ L（変える 8 と 6 以上）と数え、目的の spec の子は M 以下でないと承認できない（commands/autopilot.md の目的の spec の項）ので、子 2 を R5・R7・R8・R9（2026-12-01-batch-approval-texts）と R6（2026-12-01-batch-origin-wording）に、子 3 を R10（2026-12-01-batch-anomaly-counts）と R11・R12（2026-12-01-batch-after-done-docs）に分けた。親の要件はどれも 1 本の子が受け持ち、順は親の子 1 → 子 2 → 子 3 のまま、分けた子は並べた順に続ける。

## 選択肢
1. 照合の関数がもう受けている start の先頭 12 字と、起点の種類の語（init の時点か、依る spec の先端か）の両方を ERROR の文に入れる。種類は、init が置き換わらない欄 1 つを常に書いて start と同じ commit（新しく作る repo など start が無ければ None）を控え、欄があって start が控えと違うか（依る spec の着手で lineup.py:145 が置き換えたか）で決める。欄が無いのは前の版で init した spec だけで、そのときは init の時点と読む。impact と premises.check が受ける本文は影響範囲・前提の節だけなので、`d` を持つ呼び出し側（counted_size・_premise_lint）が比べ、既定値（init の時点）つきのキーワード引数で渡す。lineup.py に置き換えの印を書かせる形は、変えるファイルが 1 本増えて子が大きさ L になるので取らない（変えるのは autopilot.py の中で済む）
4. 種類を spec の「## 制約」の `- 依る spec:` の行の有無で決める: 着手の前に block された依る spec（start は init の時点のまま、phase は blocked で lint が照合する。lineup.py:134-145）で「依る spec の先端」と誤って言う
2. sha だけを入れ、語は「init の時点。依る spec では着手の時点の先端」と両方を並べる（#84 の案の 1 つ）: 読んだ人はどちらに置き換わったかを文から分からず、親の R6 の「そう分かる語」に届かない
3. 起点の種類の語だけを入れ、sha を入れない（親の作り方の表の形）: 人はどの commit で探すかを自分で引く
- 価値観で退けた: 欄の無い古い state.json を `- 依る spec:` の行で補う分岐（後方互換のための分岐は複雑さを増やすなら足さない。利用者の CLAUDE.md の設計原則。欄が無ければ init の時点と読み、sha は正しいので探す commit は誤らない）

## Decision
1 を選ぶ。sha でどの commit で探すかが分かり、種類の語で親の R6 の「そう分かる語」を満たす。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（照合の ERROR は影響範囲と前提の誤りを止める判定で外せず、起点を言わない中立の文にすると、人は実際の起点の commit を自分で探すことになり、1 巡むだにする形が残る）
- 退けた: 入力の約束を変える（照合の起点の決め方は lineup と lint が使っていて、変えると依る spec の数え方が変わる。誤りは文の言い方にあり、起点を変えても消えない）
- 退けた: 設計を変える（起点の扱いを作り替えても、誤りは文の言い方にあり、作り替えただけでは消えない）

## Consequences
- 同値のテストの写しも、同じ既定値のキーワード引数を受けて同じ文を返すようにそろえる（同値のテストは既定値で呼ぶので、呼び方は変わらない）
- ERROR の文が sha の分だけ長くなる。テストは sha を固定の値で比べず、語と start の先頭 12 字で見る
