# ADR: state.json を直に読む 2 か所も load_state で読む

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-load-state-direct-413

## Context
#413 の 1 本目（PR 415）で、load_state は object でない state.json を ValueError にし、読み手の写しを外した。state.json を json.loads で直に読む 2 か所（hooks/agent_gate.py の problem、scripts/consent.py の record）は、大きさを M に収めるため 2 本目に回した。この 2 か所は今も object でない state.json で AttributeError を出し、problem では例外が関数の外へ出て、門の理由が「判定の途中で例外が出た（AttributeError: …）」になる。

## 選択肢
1. 2 か所とも load_state で読み、受け口の型名は state.why で出す: 入力の約束が load_state の 1 か所にそろう。深い入れ子は state.why が元の型名（RecursionError）を出すので、今の文と同じになる
2. 直読みのまま、読んだ直後に isinstance(…, dict) の 2 行を足す: #413 で外した写しを戻すことになる

## Decision
1 を選ぶ。R1〜R3 は object でない state.json を、壊れた JSON と同じ「読めない」の扱いにすることを求め、R4 は今の読めない形の文を変えないことを求める。load_state と state.why を使えば、どちらも 1 本目と同じ形で満たせる。

- 直し方: 入力の約束を変える
- 入力の約束: state.json は load_state で読む（読めた値が object でなければ ValueError）
- 退けた: 要らなくする（直読みのまま残すと、object でない state.json で problem が例外を外へ出し、門の理由が「判定の途中で例外が出た」になり、壊れた JSON のときの「state.json が読めない」と食い違ったまま残る）
- 価値観で退けた: 2（DRY。#413 で外した写しを戻す）

## Consequences
- state.json を json.loads で直に読む箇所が scripts・hooks から無くなる
- agent_gate は、object でない state.json の spec を、壊れた JSON の spec と同じく「state.json が読めない（ValueError）」の理由にし、ほかに名指しした spec を続けて確かめる
- consent.record は、深い入れ子の state.json で traceback でなく NOTE の 1 行を返す
