#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地简易 AI 率预检脚本
用法：python detect-ai-rate.py input.txt
输出：AI 特征词统计 + 风险等级
"""

import sys
import re
from collections import Counter

# AI 高频词库
AI_WORDS = {
    "强信号": [
        "值得注意的是", "综上所述", "与此同时", "在此基础上",
        "不可否认", "毋庸置疑", "鉴于此", "有鉴于此",
        "随着……的发展", "在当今社会", "在新时代背景下",
        "具有深远意义", "具有广阔的应用前景", "扮演着重要角色",
        "起到了重要的推动作用", "为……提供了新思路",
    ],
    "中信号": [
        "被认为是", "在……看来", "对于……而言", "基于此",
        "由此可见", "换言之", "一言以蔽之", "倾向于",
        "在很大程度上", "首先", "其次", "最后",
        "一方面", "另一方面", "赋能", "抓手", "闭环",
    ],
    "弱信号": [
        "深入", "探讨", "分析", "推动", "提升", "促进",
        "核心", "关键", "重要", "必要",
    ],
}

def analyze(text: str) -> dict:
    """分析文本的 AI 特征"""
    result = {
        "total_chars": len(text),
        "hits": {"强信号": [], "中信号": [], "弱信号": []},
        "dash_count": text.count("——"),
        "ellipsis_count": text.count("……"),
        "sentences": re.split(r"[。！？]", text),
    }

    for level, words in AI_WORDS.items():
        for w in words:
            # 处理带……的模板
            if "……" in w:
                pattern = w.replace("……", ".{1,10}")
                matches = re.findall(pattern, text)
                if matches:
                    result["hits"][level].extend([(w, len(matches))])
            else:
                count = text.count(w)
                if count > 0:
                    result["hits"][level].append((w, count))

    # 句长方差
    lens = [len(s) for s in result["sentences"] if len(s) > 5]
    if lens:
        avg = sum(lens) / len(lens)
        var = sum((l - avg) ** 2 for l in lens) / len(lens)
        result["avg_sentence_len"] = round(avg, 1)
        result["sentence_len_var"] = round(var, 1)

    return result


def risk_level(analysis: dict) -> tuple:
    """根据分析结果评估风险等级"""
    total = analysis["total_chars"]
    if total == 0:
        return "UNKNOWN", "文本为空"

    strong_hits = sum(c for _, c in analysis["hits"]["强信号"])
    medium_hits = sum(c for _, c in analysis["hits"]["中信号"])
    dash_per_k = analysis["dash_count"] * 1000 / total

    # 评分
    score = 0
    score += strong_hits * 10
    score += medium_hits * 3
    score += dash_per_k * 5
    score += 20 if analysis.get("sentence_len_var", 999) < 50 else 0

    per_k_score = score * 1000 / total if total > 0 else 0

    if per_k_score > 80:
        return "高危🔴", f"AI 特征严重（得分 {per_k_score:.0f}/千字），必须全面改写"
    elif per_k_score > 40:
        return "中危🟡", f"AI 特征明显（得分 {per_k_score:.0f}/千字），建议 Level 2 改写"
    elif per_k_score > 15:
        return "低危🟢", f"AI 特征较少（得分 {per_k_score:.0f}/千字），可做词汇级优化"
    else:
        return "安全✅", f"AI 特征很少（得分 {per_k_score:.0f}/千字），通过检测概率高"


def main():
    if len(sys.argv) < 2:
        print("用法：python detect-ai-rate.py <文件路径>")
        sys.exit(1)

    with open(sys.argv[1], encoding="utf-8") as f:
        text = f.read()

    analysis = analyze(text)
    level, msg = risk_level(analysis)

    print("=" * 60)
    print(f"📝 文本长度：{analysis['total_chars']} 字")
    print(f"📏 平均句长：{analysis.get('avg_sentence_len', 0)} 字")
    print(f"📊 句长方差：{analysis.get('sentence_len_var', 0)}（越大越像人写）")
    print(f"➖ 破折号：{analysis['dash_count']} 个（千字 {analysis['dash_count']*1000/max(analysis['total_chars'],1):.1f}）")
    print(f"⋯ 省略号：{analysis['ellipsis_count']} 个")
    print("-" * 60)

    for lv in ["强信号", "中信号", "弱信号"]:
        hits = analysis["hits"][lv]
        if hits:
            print(f"\n【{lv}】命中：")
            for w, c in sorted(hits, key=lambda x: -x[1])[:10]:
                print(f"  • {w:20s} × {c}")

    print("\n" + "=" * 60)
    print(f"🎯 风险等级：{level}")
    print(f"   {msg}")
    print("=" * 60)


if __name__ == "__main__":
    main()
