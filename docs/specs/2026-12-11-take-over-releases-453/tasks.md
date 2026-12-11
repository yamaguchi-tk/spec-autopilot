# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する。テストは plugins/spec-autopilot/tests/test_session_record_453.py に置き、A で approve・B で adopt を CLI で回して、A・B の Stop hook の判定と記録の中身を見る。R2 は A の記録のほかの spec と A.host.json・A.prompt.json、R3 は JSON でない記録と、記録の置き場のディレクトリを読み取りだけにした形を置く（root で回すと chmod が効かないので、そのときは skip する）。approve・resume・light.py approve の入口も、A の記録に spec を置いてから B で打って確かめる
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す。session.py に外す関数を足し（release と同じく tmp に書いて置き換える）、waits.py の take_over から record_spec の後に呼ぶ。tmp の名前は release の `<id>.json.tmp` と重ならないものにする（ほかのセッションの release と同時に書くと重なるため）。take_over と release の docstring を直す。読めない・書けない記録の NOTE は、件数によらず全体で 1 行（id を並べる）にする。比べるのは `str(d.resolve())`、読むのは recorded_specs、型名は type_name。tmp は pid 入りの名前（手本: after.py の `f"{f.name}.{os.getpid()}.tmp"`）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: record_spec を呼ぶ箇所と、記録を書くほかの箇所（open_record・release）を見る。record_spec の書き方（tmp を使わず直接書く）は変えない（変えると、置き場を読み取りだけにしたとき引き受ける側の記録も書けず take_over が止まり、R3 の確かめ方が変わる。窓を無くす直しは後続の Issue にする）
- [ ] T4: 外せなかった記録の NOTE の文を、その記録が spec を含むか分からないことが読める形にする [R3]
  - メモ: 評価役の low（session.py:131）。spec を含むか分からない無関係な壊れた記録でも「そのセッションの Stop hook は、この spec で止め続ける」と言い切っている。例:「この spec を含んでいれば、そのセッションの Stop hook は止め続ける」。テストが NOTE の文を見ていれば合わせる
