# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R3 の偽の gh は、stderr に `no checks reported on the '<branch>' branch` を出して exit 1 で終わる形と、その次に通る checks を返す形、ずっと未報告の形を作る
  - メモ: R4 は、範囲が「マージまで」の spec と、「マージ・デプロイ・QA まで」でデプロイ後の要件がある spec のマージの前と後の 3 つを、stop.judge と watch.py の判定の両方で見る
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: R3 の「checks がまだ報告されていない」は、例外の文の中から探さず、gh の終了コードと stderr を直接見て分ける（相談役の申し送り）
  - メモ: R4 の Stop hook の文は、UnreadableAwaits が持つファイル名と行番号から作り、例外の文そのものは混ぜない（絶対パスが入るため）。except の中の production_errors が別の例外を上げても止める文を返す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: R1 の同じ入力（qa.md）を読むのは autopilot.py:688（_qa_rows）・morning.py:59（_qa_rows）・deploy.py:500（stage_failures）の 3 つ。morning は strip_multiline_comments で外していて、直し済みの stage_failures と同じ結果になる。_qa_rows（check）は外さず、コメントの中の行を「行の形が読めない」「2 本ある」の ERROR にして止める側なので、誤った件数を返さない。当てない（外すと check の形の検査が弱まる）。stage_failures は COMMENT_BLOCK のまま（行の末尾に 1 行のコメントを持つ fail の行も数える側に倒れる）
  - メモ: R2 の stages.check の呼び出し元は deploy.stage_errors の 1 か所だけで、no_deploy を渡し済み。起動が「なし」でデプロイを待たせる文はほかに無い（deploy.py:219・234 の _deploy_errors は no_deploy の spec では呼ばれない）。当てる箇所なし
  - メモ: R3 の gh pr checks の呼び出しは overnight.poll の 1 か所だけ（bucket・checks を grep で探した）。run の kind は gh run list の空の配列で未報告を返すので、同じ直しは要らない。当てる箇所なし
  - メモ: R4 の UnreadableAwaits を受ける読み手は stop.judge（直し済み）・deploy.production_errors（本番の文。str(e) のまま）・morning（朝の報告と通知。人が読むので str(e) のまま）・overnight.cmd_qa（記録は済んでいて表示だけ）・deploy.deploy_floor（mtime で受ける）。agent を「直して続ける」に導くのは judge の 1 文だけで、当てる箇所なし
- [ ] T4: 評価役の high を直す（R1 の入口から通るテスト、R4 の production_errors の例外の種類を文に出す） [R1, R4]
  - メモ: R1 は `autopilot.py check` か Stop hook を回すテストを足す。表の fail と後ろのコメントの pass がある qa.md で作り直しの尽きた行が出ること、コメントの中だけの fail では出ないこと。手本は評価役の .autopilot-qa/test_qa_batch.py の test_r1_entry_*
  - メモ: R4 は stop.py の `except Exception:` を `except Exception as err:` にし、「本番を調べられない（<type(err).__name__>）」と文に出す。止める側に倒す動きは残す
