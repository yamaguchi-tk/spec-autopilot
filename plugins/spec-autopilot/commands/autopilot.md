---
description: 要件を人と詰めて spec 1 枚を承認したら、受入テストを lock し、実装役 1 体が実装し、決定論の check と評価役 1 回を通して、PR（範囲が「マージまで」ならマージ）まで人に聞かずに進める。人に戻るのは、合意した要件を満たす方法が無いときだけ。
argument-hint: <やりたいこと>
---

# /autopilot

依頼: $ARGUMENTS

`CLI <sub> ...` は `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/autopilot.py" <sub> ...` をそのまま実行することを指す（シェル変数に入れない）。ユーザーの CLAUDE.md の安全規則（インフラ操作の 1 操作ごとの確認など）は、この本文より優先する。

流れ: spec の承認 → 受入テストの lock → 実装 → 評価役 1 回 → check → マージ。出口は check（決定論）が決める。承認済みで未完了の spec がある間は、今の HEAD で check が通るまで Stop hook が turn を終えさせない（進展の無い 2 回目は放す）。

## 1. spec を作る

依頼に要件と完了条件が明示されていなければ、先に `/spec` の壁打ちをする。`docs/specs/<YYYY-MM-DD>-<slug>/spec.md` を `templates/spec.md` から作り（要点・目的・要件・物差し・自走の範囲が必須）、`CLI lint <dir>` が通るまで直す。state.json は git に入れない（`/spec-autopilot:setup`）。

## 2. 承認

人に spec を示し（lint の表示（要点と自走の範囲）を先頭に示す。要件・物差しの守る glob が続く）、返事を受けたら `CLI approve <dir> --by human`。承認の後に spec.md を変えたら check が止まる。変えるなら承認し直す。人が返事を出せない自走では、fable-advisor を起動し（`advisor.md` を書かせる）、`CLI approve <dir> --by-advisor`。

## 3. 受入テスト（T1）

autopilot-implementer に、「## 物差し」のコマンドが回すテストだけを書かせて commit させる（実装は書かせない）。実装の前に落ちることを確かめ、`CLI lock <dir>`。lock の後、守るファイルと skip・`# noqa` などの逃げ道は変えられない。

## 4. 実装

autopilot-implementer に、実装を任せる（spec のディレクトリと受け持つ範囲を渡す。model は渡さない）。直しの指摘は、再現手順と期待を添えて渡す。

## 5. 評価・PR・check

1. 実装が commit されたら push して、PR を出す
2. autopilot-reviewer を 1 回起動し、最後の行の `high: <件数>` を `CLI review <dir> --high <件数>` に渡す。high があれば実装役に直させて評価をもう 1 回。high が 2 回目になると state.json が blocked になる（人に戻す）
3. `CLI check <dir>`。ERROR は要件の番号かパスと出力が出るので、直して commit し、評価（直しが入ったとき）と check を回し直す。CI が pending なら「CI を待つ」と rc 3 で終わり（Stop hook は今の HEAD の待ちの間は止めない）、`gh pr checks --watch` で待って check を打ち直す
4. check が通ったら、`- 範囲:` が「マージまで」か「マージ・デプロイ・QA まで」なら `CLI merge <dir>`。「PR まで」なら PR を示して終わる
5. 「マージ・デプロイ・QA まで」は、マージの後に `CLI qa <dir>`。デプロイの確かめの workflow がマージの commit でまだ終わっていなければ rc 3（待って打ち直す）、失敗なら rc 1（workflow の名前と URL が出る）。全部成功したら物差しの `- QA:` のコマンドを回し、全部 0 なら done を記録する。落ちた QA のコマンドは直して新しい PR にする

## 6. 人に戻るとき

合意した要件を満たす方法が無い・範囲の外の操作が要るときは、`CLI block <dir> --reason "<理由>"`（Stop hook が放す）。人に出す 1 通は、何が問題か・分かった事実・選択肢ごとに何が変わるか・推奨を、内部の呼び名を使わずに書く。

## 7. 再開

状態は spec のディレクトリの state.json が正本（SessionStart が今の状態を出す）。lock・評価・check のどこまで済んだかはそこから続ける。
