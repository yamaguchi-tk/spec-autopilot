# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 物差しの受入テスト（tests/test_min_lint.py・test_min_approve.py・test_min_lock.py・test_min_check.py・test_min_stop.py・test_min_review.py・test_min_merge.py・test_min_layout.py・test_min_runlog.py）を要件の文どおりに書き、実装の前に落ちることを確かめて、テストだけを commit する [R1, R2, R3, R4, R5, R6, R7, R8, R10, R12]
- [x] T2: 新しい機械を書く（autopilot.py の lint・approve・lock・check・review・merge と runs.jsonl の version・分、hooks/stop.py を green の記録だけ読む形に）。lock・check は main の scripts/ruler.py を元にし、stages・state・carry・regression への依存は要る分だけ小さい module に移す。commit の塊は PR 1 本目 [R1, R2, R3, R4, R5, R6, R7, R10, R12]
- [x] T3: agents の autopilot-implementer.md・autopilot-reviewer.md・fable-advisor.md、commands の autopilot.md・spec.md・setup.md、templates/spec.md、session_start.py の文を新しい流れで書き直し、context-budget.json を 1 本 4,000 字・合計 16,000 字・SessionStart 800 字に下げる。commit の塊は PR 2 本目 [R9]
- [x] T4: R8 に当たる script・agent・hook（agent_gate.py ほか）・references・playbooks とそのテストを消し、hooks.json を Stop・UserPromptSubmit・SessionStart だけにし、README の変更点を書き、plugin.json を 0.2.0 に上げて marketplace.json の description をそろえる。commit の塊は PR 3 本目。tag v0.1.55 は main が打つ [R8, R11]
- [x] T5: デプロイ後の QA（autopilot.py qa）と、CI・デプロイの待ちを check と Stop hook が分けて扱うことを、受入テスト（test_min_qa.py・test_min_ci_wait.py）を先に書いてから足す。commit の塊は PR 1 本目に入れる [R13, R14]
