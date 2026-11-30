# ADR: autopilot.py と advisor_approval.py の LCOM4 は、呼び出しの道筋をコードに書き、1 本ずつの関数を呼び出し元へ移して下げる

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-r3-autopilot

## Context
親の R3 は、autopilot.py と advisor_approval.py の LCOM4 を 2 以下にすると決めた。autopilot.py の 9 つの塊のうち 8 つは、main が `globals()[f"cmd_{a.cmd}"]` で名前を組み立てて呼ぶ cmd_ の関数、main 自身、入れ子の関数で、責務で分かれているのではなく、呼び出しの道筋がコードに書かれていないので道具がつなげない。advisor_approval.py の 4 つのうち 3 つは since_of・scope_sha・human_errors の 1 本ずつで、承認の門の補助として autopilot.py と light.py から呼ばれる。

## 選択肢
1. main の中に subcommand から cmd_ の関数を引く表を書き、入れ子の関数をトップレベルに上げ、advisor_approval.py の 3 本を呼び出し元の autopilot.py に移す
2. autopilot.py を役ごとの複数のモジュールに分ける: 大きい塊は 76 本が呼び合う 1 つで、分けると輪か出し直しが増える。分かれているのは呼び出しの道筋が見えない関数だけなので、分けても LCOM4 の理由は直らない
3. advisor_approval.py の 3 本を consent.py に移す: consent.py の中のどの関数ともつながらないので、consent.py の LCOM4 が 1 から 3 に上がる
- 価値観で退けた: 道具がつながりと数える名前を、使わないのに関数に足す（親の R4 が禁じた、道具に見えなくする形の逆向きで、指標だけを動かす）

## Decision
1 を選ぶ。表は main が呼ばれたときに名前で引き、テストの差し替えが効く形にする。

- 直し方: 設計を変える
- 退けた: 要らなくする（cmd_ の関数と承認の門の補助は CLI と承認がこれからも使う。消せない）
- 退けた: 入力の約束を変える（subcommand の名前と state.json の形を変えると、既存の手順と spec が動かなくなる）

## Consequences
- autopilot.py と advisor_approval.py の LCOM4 は 2 以下になり、親の R3 の対象は全部 2 以下になる
- 新しい subcommand を足すときは、main の表にも 1 行足す
- autopilot.py は 3 本と表の分だけ行が増え、1,500 行の目安に近づく
