# ADR: lock は承認したときの spec.md だけを受ける

- 日付: 2026-12-12
- 状態: Accepted
- spec: docs/specs/2026-12-11-deterministic-ruler
- 前の ADR: docs/adr/2026-12-11-deterministic-ruler.md（R5 の lock の作り方だけを置き換える）

## Context
R5 の評価役の high が 3 巡続いた。3 巡とも同じ形で、承認していない物差しの節を lock が記録するか、案内のとおりに直しても抜けられない。この直しが頼っていた前提は「lock は今の spec.md の節を読めばよく、承認との照合は check に任せられる」だった。この前提が崩れていた。lock が今の節を記録すると、承認した節と lock した節がずれる。そのずれを check が後から見つけても、lock も承認し直しも案内と合わない。

## 選択肢
1. lock は、spec.md が承認の時点（state の spec_sha256）と同じときだけ受ける。最初の lock も打ち直しも同じにする。lock する節は、そのまま承認した節になる。check の案内は「承認の時点に戻す」か「lock を打ち直す」の 2 つで、どちらも打てば抜けられる
2. approve の時点で物差しの節のハッシュを state に書き、lock と check はその記録と比べる: 承認の記録の形が変わり、approve と lint の側にも手が入る。1 と同じ結果になるのに、変える場所が増える
3. lock の記録をやめ、check が毎回承認の時点の spec.md から節を読む: 守るファイルの sha256 を固定する場所が無くなり、R3 を満たせない

## Decision
1 を選ぶ。lock は、spec.md が承認の時点と違えば、最初の lock でも断る。既存のテストのうち、承認し直さずに節を変えて lock を打つもの（test_lock_refuses_passing_command）は、節を変えた後に承認し直す手順を足す。期待する ERROR は変えない。

- 直し方: 入力の約束を変える
- 退けた: 要らなくする（lock を外すと、守るファイルの中身を固定する場所が無くなり、R3 と R5 を満たせない）

## Consequences
- lock が受ける節は、承認した節と常に同じになる
- 物差しの節を変えるには、必ず承認し直してから lock する。c-build.md の「block → 承認し直し → テストを commit → lock → handoff」の順と合う
