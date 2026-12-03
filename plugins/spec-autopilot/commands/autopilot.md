---
description: 要件を人と壁打ちで詰め、要件・作り方・QA の方向性・制約・予算を 1 つの spec で 1 回合意したら、TDD 実装→レビュー→QA→PR 作成まで人に聞かずに進める。人に戻るのは合意した要件を満たす方法が無いときだけ。spec・ADR・QA の証拠を repo に残し、完了は script で機械的に検査する。
argument-hint: <やりたいこと>
---

# /autopilot

依頼: $ARGUMENTS

この本文の `CLI <sub> ...` は、`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/autopilot.py" <sub> ...` をそのまま実行することを指す（シェル変数に入れない。zsh では分割されない）。`NIGHT <sub> ...`（本文で `overnight.py <sub>` と書くものも）は、同じく `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/overnight.py" <sub> ...` を指す。`lineup.py <sub>` も同じく `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/lineup.py" <sub>` を指す。工程は 3 つで、人と話すのは A と B だけ（小さい修正〔大きさ S〕と、相談役 2 段が通した M で A・B を省く軽量フローは L）。

| 段 | 人 | 成果物 | 機械の検査 |
|---|---|---|---|
| A 壁打ち | 話す | （まだ無い） | なし |
| B 合意 | 1 回承認する | spec.md・ADR | `CLI lint`（誤りがあれば承認に進めない）→ `CLI approve` |
| C 自走 | 聞かない | tasks.md・コード・テスト・qa.md・PR | `CLI check`。通るまで Stop hook が turn を終えさせない |
| L 軽量フロー | 聞かない（A・B を省く。範囲は spec の `- 範囲:`） | spec.md・ADR と C と同じもの | `light.py approve`（M は先に相談役 2 段）→ `CLI check`（保護 path に触れたら止まる） |

ユーザーの CLAUDE.md の安全規則（インフラ操作の 1 操作ごとの確認など）は、この本文より優先する。

今の phase（`CLI status <dir>` が出す）ごとに、次に読む段のファイルは下の表のとおり。

| phase | 次に読む |
|---|---|
| discovery（spec.md の「## 要件」に `- R<n>:` の行がまだ無い） | `references/stages/prepare-a.md` |
| discovery（要件の行がある） | `references/stages/b-agree.md` |
| queued・building | `references/stages/c-build.md` |
| queued・building（軽量フロー。state.json の `light` が真） | `references/stages/light.md` |
| wait・blocked | `references/stages/return.md` |
| done | `references/stages/c-after-done.md` |

どの段でも、人に問う・示す・待つ・規則を足す・セッションを分ける前に `references/principles/index.md`（原則の索引）を読む。

## 0. 準備

`references/stages/prepare-a.md` を読む。

## A. 壁打ち

`references/stages/prepare-a.md` を読む。

## B. 合意

`references/stages/b-agree.md` を読む。

## C. 自走

`references/stages/c-build.md` を読む（done の後の直しと行き詰まりは `references/stages/c-after-done.md`）。

## 中断・引き継ぎ・compaction の後の再開

`references/stages/return.md` を読む。

## L. 軽量フロー（人との spec 合意を省く）

`references/stages/light.md` を読む。

## 人に戻るとき

`references/stages/return.md` を読む。
