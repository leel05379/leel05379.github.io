---
title: "AI 代理能自己進化嗎？深度解析 RSIBench 遞迴自我改進與 Harness 優化基準"
date: "2026-12-27T14:55:16.853716+08:00"
description: "本文深度解析 arXiv 最新論文 RSIBench，探討 AI 代理在固定模型權重下，如何透過遞迴自我改進（RSI）機制優化自身的 harness，並在未見過的任務上檢驗其泛化能力。"
tags:
  - "AI Agents"
  - "Recursive Self-Improvement"
  - "LLM"
  - "Machine Learning"
  - "ArXiv"
categories:
  - "AI Research"
source_paper: "http://arxiv.org/abs/2612.41450v1"
---

## 研究背景與痛點

遞迴自我改進（Recursive Self-Improvement, RSI）一直是人工智慧領域中既迷人又具挑戰性的概念。其核心邏輯非常直觀：一個 AI 系統改善自身，然後每一個更新過的版本再重複這個過程。隨著 AI 代理（AI Agents）的架構日益複雜，Harness（即控制大型語言模型如何使用上下文、工具與回饋的框架與介面）在決定代理效能方面扮演了關鍵角色。因此，演化這些 Harness 成為實現 RSI 近期目標的具體途徑。

<!-- more -->

然而，過去的研究多數停留在理論推導或特定任務的微調，留下了幾個關鍵疑問：當今的 AI 代理真的能改善自己的 Harness 嗎？這些改進能夠泛化到未見過的任務（held-out tasks）上嗎？究竟是哪些 Harness 的變更真正發揮了作用？為了解答這些問題，研究團隊推出了 RSIBench，這是一個專門用來測試代理能否自我改進 Harness 的基準測試（Benchmark）。

## 核心方法與技術亮點

RSIBench 的核心設計圍繞著一個結構化的迭代循環。在每一個回合（round）中，代理會利用過去的任務執行軌跡（task trajectories），來修改其開源的 Pi harness，而在此過程中，底層模型的權重保持不變（Model Weights Remain Fixed）。

其運作流程如下：
1. **自我診斷與修改**：代理分析執行結果，提出對 Harness 的修改方案。
2. **訓練任務驗證**：如果修改後的 Harness 在訓練任務上表現出更好的效能，它就會取代當前的 Harness。
3. **遞迴迭代**：代理接著使用這個升級後的 Harness 去解決更多任務，並提出下一輪的修訂。

與多數先前研究最大的不同在於，RSIBench 非常強調「嚴格的泛化評估」——研究團隊會在獨立的、未見過的測試任務（held-out tasks）上評估最終的 Harness，以防範過擬合（Overfitting）於訓練集的問題。

## 實驗觀察與潛在應用

研究團隊在 Terminal、Environment Learning、Software Engineering 與 Science 等四個領域的 100 個任務上，評估了七種先進模型。實驗結果揭示了幾個令人省思的發現：

- **顯著的效能落差**：以 Claude Opus 5 為例，它在所有未見過的測試任務上實現了 +8.33 個百分點（pp）的 RSI Lift（最終 Harness 測試分數減去初始 Harness 測試分數）。
- **不均衡的成長**：相比之下，GPT-5.5 的整體增長相對微小（+0.55 pp），且表現不均。它在 Science 的訓練任務上有所提升，但在未見過的測試任務上卻掉了 8.33 pp。這凸顯了跨領域遷移（Cross-domain transfer）的困難，也證明了在 held-out 任務上進行 RSI 評估的絕對必要性。

這些觀察對於未來打造具備自主成長能力的 AI 系統具有高度的實務應用價值，特別是在自動化軟體工程與科學研究助理的開發上。

## 總結與延伸思考

RSIBench 為「AI 是否能自我改進」提供了一個具體且實證的測試平台。它不單單依賴模型本身的權重更新，而是透過代理對自身操作環境（Harness）的遞迴優化，開闢了另一條通往強大代理的創新路徑。然而，實驗結果也警告我們，訓練集上的效能提升並不等於真正的通用智慧；如何避免過擬合並確保跨領域的強健泛化，將是下一階段研究的重要課題。

## 參考資料

- 原始論文標題：RSIBench: Can AI Agents Improve Their Own Harnesses?
- 原始論文連結：[arXiv:2612.41450](http://arxiv.org/abs/2612.41450v1)
- 專案與程式碼頁面：[rsigym.org](https://rsigym.org/)
