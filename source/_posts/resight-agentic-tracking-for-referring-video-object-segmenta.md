---
title: "ReSight：結合多模態大模型的 Agentic Tracking 視訊物件分割新範式"
date: "2026-12-16T20:09:33.394519+08:00"
description: "深入解析最新 arXiv 論文 ReSight，探討如何透過訓練免費的 Agentic 框架賦予多模態大模型視覺檢查、點擊遮罩編輯與動態記憶能力，解決 Referring Video Object Segmentation 的追蹤痛點。"
tags:
  - "Computer Vision"
  - "Multimodal LLM"
  - "Video Object Segmentation"
  - "AI Agents"
  - "arXiv"
categories:
  - "AI Research"
source_paper: "http://arxiv.org/abs/2612.25148v1"
---

## 研究背景與痛點

參考式視訊物件 segmentation（Referring Video Object Segmentation, RVOS）旨在根據一句自然語言描述，在整段影片中精確切割並追蹤目標物件。這項任務最大的挑戰在於：追蹤器必須在物件經歷運動、暫時消失、甚至與外觀相似的干擾物互動時，依然穩固地維持其身份（Identity）。一旦在某個影格發生錯誤關聯（Mistaken Association），這個錯誤往往會像滾雪球般擴散並持續多個影格，導致最終結果崩潰。

<!-- more -->

傳統方法通常依賴全域的視訊特徵或是盲目地向前傳遞初始遮罩，缺乏在影片播放過程中「自我反思」與「動態修正」的能力。此外，許多現有做法傾向在處理前先讀取整段影片的資訊，不符合線上（Online）即時推論的需求。

## 核心方法與技術亮點

為了解決上述痛點，研究團隊推出了 **ReSight**，這是一個完全**無需訓練（Training-free）**的代理式（Agentic）框架。ReSight 賦予多模態大模型（Multimodal LLM）一系列強大的工具，讓模型能夠像人類一樣「觀看、追蹤與重新思考」：

1. **多功能工具箱**：整合了視覺檢查（Visual Inspection）、基於點的遮罩編輯（Point-based Mask Editing）、軌跡傳播（Track Propagation）以及可編輯的書面記憶（Editable Written Memory）。
2. **動態決策機制**：代理透過當前預測與短期的視覺歷史來驅動決策。其「筆記」功能記錄了對目標的觀察、不確定性評估以及後續檢查的計劃。
3. **即時修正與重新審視**：與傳統先觀看完整影片再回答的方法不同，ReSight 允許模型隨著影片的開展，隨時檢視修正後的遮罩、重新評估目標選擇、將目標標記為暫時消失，並自主決定何時進行下一次的詳細檢查。

在推論過程中，代理僅依賴當前與過去的觀察，不接收額外人工標註，且無法回頭修改已經輸出給前一影格的預測，完全符合嚴格的線上追蹤設定。

## 實驗觀察與潛在應用

ReSight 在多個具挑戰性的基準測試上展現了頂尖（SOTA）的效能：
- **ReasonVOS**：達到 79.6% J&F
- **MeViS**：達到 88.1% J&F
- **Long-RVOS**：達到 77.1% J&F

在一項針對 ReasonVOS 影片搭配 Qwen3-VL-8B 的對照研究中，允許代理在後期做出決策，相較於單純從頭到尾傳遞初始選擇而不做任何干預，帶來了高達 **7.5 個百分點（Absolute J&F Gain）**的顯著提升。這個結果強烈證明了：在影片播放的過程中持續「重新審視目標身份」並「依據新的視覺證據採取行動」，對於長片與複雜互動場景至關重要。

## 總結與延伸思考

ReSight 展現了將多模態大模型轉化為具有主動觀察與反思能力的視覺代理（Visual Agent）之龐大潛力。它打破了傳統依賴被動模型進行特徵傳遞的框架，證明了「Agentic Workflow」在計算機視覺任務中同樣能發揮關鍵作用。未來，結合更輕量、反應更快的基礎模型，這種具備動態修正能力的追蹤架構有望廣泛應用於自動駕駛、智慧監控及高階影音編輯工具中。

## 參考資料

- 論文標題：ReSight: Agentic Tracking for Referring Video Object Segmentation
- 論文連結：[arXiv:2612.25148](http://arxiv.org/abs/2612.25148v1)
