# ADR: premises・rootcause が受けるモジュールの引数を、名前の持ち主からの import に替える

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-hidden-deps

## Context
import の輪は 0 になったが、autopilot.py は premises.check と rootcause.consent に `sys.modules[__name__]` を渡し、subcommand の振り分けで `__import__(a.cmd)` を使う。親の spec の R4 は、これらを道具に見えない依存として無くすと決めた。premises.check が使う前提の節の文法と at_start は autopilot.py にあり、文法は premises.check だけが使う。rootcause.consent が使う adr_error は autopilot.py にあり、consent.py の ADR_LINE と stages.py の repo_root だけを使う。

## 選択肢
1. 前提の節の文法・at_start・_RANGE（RANGE に改名）を premises.py に、adr_error を consent.py に移し、premises・rootcause は名前の持ち主から import する。autopilot.py は premises・consent から import する。振り分けは goal を名指しする。写しで測ると、悪化は除く autopilot.py の LCOM4 8 → 9 だけ
2. premises.check・rootcause.consent に、使う関数を引数で渡す（親の spec が許す形）: 文法の定数も渡すことになり、引数が増え、依存は道具から見えないまま残る
3. premises.py・rootcause.py の中身を autopilot.py に戻す: autopilot.py は 1,339 行で、1,500 行の目安に近づき、LCOM4 と複雑度の子で分け直すことになる
4. 移す名前を stages.py に置く: stages.py の役（spec の文と git の読み取り）と違う関数が入る
- 価値観で退けた: `sys.modules[__name__]` を `importlib.import_module("autopilot")` に替える（親の R4 が名指しで禁じる、道具に見えなくする形）

## Decision
1 を選ぶ。文法と at_start の中身は変えずに移す。_RANGE は影響範囲の文法と前提の節の文法の両方が使うので premises.py に置き、autopilot.py が import する（stages.py を開かず、変えるコードのファイルを 4 に抑える）。

- 直し方: 設計を変える
- 退けた: 要らなくする（前提の節の lint と ADR の段の行の lint は、承認の門がこれからも使う。消せない）
- 退けた: 入力の約束を変える（spec の前提の節や ADR の形を変えても、lint が文法と git の読み取りに依ることは変わらない）

## Consequences
- autopilot.py から premises・rootcause へのモジュールごとの受け渡しと、変数の `__import__` が無くなる
- autopilot.py の LCOM4 は 8 から 9 に上がる（親の R5 のただし書きで数えない。親の R3 の子で 2 以下にする）
- light.py:41 の ap.adr_error は autopilot.py 経由の出し直しになるので（reexports-entries の後は tests/test_import_layers.py:399 が落とす）、この子で consent から直接使うよう向け直す
