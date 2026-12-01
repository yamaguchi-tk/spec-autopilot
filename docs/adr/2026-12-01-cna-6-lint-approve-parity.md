# ADR: approve --goal が人の発言の門より前に出す ERROR を、lint --goal にも全部出させる

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-cna-6-lint-approve-parity

## Context

目的の spec の承認で、`lint --goal` が OK を出した後に `approve --goal` だけが ERROR を出し、1 行の直しで人の返事を求め直した。利用者は「1文字変えて承認は無駄だよね」と言った（親の spec の R9）。

`approve --goal` は、人の発言の門（plugins/spec-autopilot/scripts/autopilot.py:1090 の `require_user_after`）より前で、`lint --goal` がしない検査を 4 つしている。

- 依る spec の行があり --queue を付けない discovery の spec を ERROR にする（autopilot.py:1075-1076）
- phase が discovery・blocked・done でなければ終える（autopilot.py:1085-1086）
- 先頭の `- ADR:` 行が無い・指すファイルが無いと終える（autopilot.py:1087-1088 の `adr_error`）。lint 側の ADR の検査（rootcause.consent）は初回の合意だけで呼ばれ、--goal では呼ばれない（autopilot.py:596）
- 大きさ S で試作の差分が無い spec を ERROR にする（autopilot.py:496-498。lint は at_approve を渡さないので NOTE にする〔autopilot.py:499〕）

## 選択肢

1. approve の門の前の検査を 1 つの関数にまとめ、lint --goal と approve の両方から呼ぶ。S の差分無しは --goal の lint でだけ at_approve と同じ扱いにする
   - 得るもの: lint --goal が OK なら、approve --goal は人の発言の門のほかで断らない。検査の正本が 1 か所になる
   - 失うもの: cmd_lint と cmd_approve の 2 か所に手が入る
2. 手順書に「lint --goal の後に、示す前に approve --goal を試す」と書く
   - 得るもの: コードを変えない
   - 失うもの: approve は人の発言の門で止まるので、門より後の検査は試せず、試すたびに承認の起点が動く
3. --goal の有無によらず lint に approve の検査を全部足す
   - 得るもの: lint の振る舞いが 1 通りになる
   - 失うもの: 試作の前の lint が S の spec を ERROR にし、「S の差分無しは lint が NOTE」（commands/autopilot.md:65）の決定を崩す

## Decision

1 を選ぶ。ずれは lint と approve が別の検査をしていることから来るので、検査を 1 か所にまとめる（目的の「1 文字変えての承認し直しを無くす」）。

- 直し方: 設計を変える
- 退けた: 要らなくする（既存の `lint --goal`〔PR 196 で approve --goal と同じ判定で L を数えるようにした〕は lint(goal=True) を呼ぶだけで、approve が cmd_approve の中に足している依る spec・phase・ADR 行の検査と、at_approve の S の ERROR を通らない〔autopilot.py:969-971 と 1074-1088〕。既存の機能では approve の ERROR が lint に出ず、目的に届かない）
- 退けた: 入力の約束を変える（承認の前に approve を先に試す手順を決めても、approve は人の発言の門〔autopilot.py:1090〕で止まり、人の返事より前には検査の全部を回せない。lint と approve が別の検査をしている限り、手順を揃えても同じ承認し直しが起きる）
- 価値観で退けた: --goal の無い lint でも S の差分無しを ERROR にする（commands/autopilot.md:65 の「差分が無い S は、lint は NOTE、approve は ERROR」の決定を崩し、試作の前の草案の lint を止める。この spec の目的は --goal の経路だけで足りる）

## Consequences

- `lint --goal` が OK の spec は、人の発言の門のほかの理由で `approve --goal` に断られない
- --goal の無い lint の振る舞い（S の差分無しは NOTE）は変わらない
- approve の門の前に検査を足すときは、まとめた関数に足せば lint --goal にも出る
