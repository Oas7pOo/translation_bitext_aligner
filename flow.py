import json
import re
import time
import numpy as np
from docx import Document
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

def clean_text(text):
    return str(text).strip()

def split_sentences(text):
    """深度打散，破除软回车，按标点切分"""
    text = text.replace('\x0b', '\n').replace('\r', '\n')
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    result = []
    for line in lines:
        parts = re.split(r'([。！？])', line)
        temp = ""
        for part in parts:
            temp += part
            if part in '。！？':
                if temp.strip():
                    result.append(temp.strip())
                temp = ""
        if temp.strip():
            result.append(temp.strip())
    return result

def get_keyword_boost(eng_text, zh_text):
    """提取数字和英文字母。这是对抗属性面板（如 STR 12, 1D6）的杀手锏！"""
    e_tokens = set(re.findall(r'[a-zA-Z0-9]+', str(eng_text).lower()))
    z_tokens = set(re.findall(r'[a-zA-Z0-9]+', str(zh_text).lower()))
    common = e_tokens.intersection(z_tokens)
    # 如果共享了数字或英文特征，给予巨大的加分
    return 0.5 * len(common)

def process_alignment(json_path, doc_path, output_path, callback=None):
    """处理跨语言文本对齐
    
    Args:
        json_path: JSON文件路径
        doc_path: DOCX文件路径
        output_path: 输出文件路径
        callback: 回调函数，用于更新UI状态
    
    Returns:
        dict: 处理结果，包含成功状态、消息和处理时间
    """
    try:
        if callback:
            callback("正在读取数据...")
        
        # 读取JSON数据
        with open(json_path, "r", encoding="utf-8") as f:
            json_data = json.load(f)

        for item in json_data:
            item["translation"] = ""

        eng_list = [clean_text(item.get("original", "")) for item in json_data]

        # 读取DOCX数据
        zh_paragraphs = []
        doc = Document(doc_path)
        for para in doc.paragraphs:
            if para.text.strip():
                zh_paragraphs.extend(split_sentences(para.text))

        N = len(eng_list)
        M = len(zh_paragraphs)
        
        if callback:
            callback(f"数据加载完成：英文 {N} 条，中文(深度打散后) {M} 段")
        
        # 加载模型
        if callback:
            callback("正在加载多语言 NLP 模型...")
        
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        # 计算嵌入
        if callback:
            callback("正在计算英文文本的语义向量...")
        eng_embeddings = model.encode(eng_list, show_progress_bar=False)
        
        if callback:
            callback("正在计算中文文本的语义向量...")
        zh_embeddings = model.encode(zh_paragraphs, show_progress_bar=False)
        
        if callback:
            callback("正在计算中英全局余弦相似度矩阵...")
        cosine_sim = cosine_similarity(eng_embeddings, zh_embeddings)
        
        # DTW 算法
        if callback:
            callback("正在执行 Semi-Global DTW 序列对齐...")
        start_time = time.time()

        # DP 矩阵
        dp = np.full((N, M), -9999.0)
        tb = np.zeros((N, M), dtype=int)

        # 惩罚参数
        SKIP_ENG_PENALTY = 0.05
        MERGE_ZH_PENALTY = 0.1
        BASELINE = 0.35

        # 初始化第一列
        for i in range(N):
            score = (cosine_sim[i][0] - BASELINE) + get_keyword_boost(eng_list[i], zh_paragraphs[0])
            
            if i == 0:
                dp[i][0] = score
                tb[i][0] = -1
            else:
                start_fresh = score
                skip_eng = dp[i-1][0] - SKIP_ENG_PENALTY
                
                if start_fresh >= skip_eng:
                    dp[i][0] = start_fresh
                    tb[i][0] = -1
                else:
                    dp[i][0] = skip_eng
                    tb[i][0] = 1

        # 填充矩阵
        for j in range(1, M):
            for i in range(N):
                score = (cosine_sim[i][j] - BASELINE) + get_keyword_boost(eng_list[i], zh_paragraphs[j])
                
                if i == 0:
                    dp[i][j] = dp[i][j-1] + score - MERGE_ZH_PENALTY
                    tb[i][j] = 2
                    continue
                    
                opt_diag = dp[i-1][j-1] + score
                opt_up   = dp[i-1][j] - SKIP_ENG_PENALTY
                opt_left = dp[i][j-1] + score - MERGE_ZH_PENALTY
                
                best = max(opt_diag, opt_up, opt_left)
                dp[i][j] = best
                
                if best == opt_diag:
                    tb[i][j] = 0
                elif best == opt_up:
                    tb[i][j] = 1
                elif best == opt_left:
                    tb[i][j] = 2

        # 回溯路径
        best_end_i = np.argmax(dp[:, M-1])
        if callback:
            callback(f"算法锁定翻译结束在英文索引：[{best_end_i}]。开始回溯构建拉链路径...")

        curr_i, curr_j = best_end_i, M - 1
        assignments = []

        while curr_i >= 0 and curr_j >= 0:
            action = tb[curr_i][curr_j]
            if action == -1:
                assignments.append((curr_i, curr_j))
                if callback:
                    callback(f"回溯完成！翻译真正起始于英文索引：[{curr_i}]")
                break
            elif action == 0:
                assignments.append((curr_i, curr_j))
                curr_i -= 1
                curr_j -= 1
            elif action == 1:
                curr_i -= 1
            elif action == 2:
                assignments.append((curr_i, curr_j))
                curr_j -= 1

        # 恢复正序
        assignments.reverse()

        # 组装结果
        for eng_idx, zh_idx in assignments:
            if json_data[eng_idx]["translation"]:
                json_data[eng_idx]["translation"] += "\n" + zh_paragraphs[zh_idx]
            else:
                json_data[eng_idx]["translation"] = zh_paragraphs[zh_idx]

        processing_time = time.time() - start_time
        
        if callback:
            callback(f"DTW 耗时：{processing_time:.2f} 秒。")
            callback(f"正在写入结果到 {output_path}...")
        
        # 写入输出
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        
        if callback:
            callback("工业级跨语言对齐完成！现在属性面板、章节标题和正文都已被严丝合缝地归位。")
        
        return {
            "success": True,
            "message": "对齐完成",
            "processing_time": processing_time,
            "output_path": output_path
        }
        
    except Exception as e:
        error_message = f"处理失败：{str(e)}"
        if callback:
            callback(error_message)
        return {
            "success": False,
            "message": error_message,
            "processing_time": 0
        }

if __name__ == "__main__":
    # 测试代码
    import sys
    if len(sys.argv) >= 3:
        json_path = sys.argv[1]
        doc_path = sys.argv[2]
        output_path = sys.argv[3] if len(sys.argv) >= 4 else "output.json"
        result = process_alignment(json_path, doc_path, output_path)
        print(result["message"])
    else:
        # 默认路径
        JSON_PATH = "data/Dreamlands - The Dreaming Stone (z-lib.org).json"
        DOC_PATH = "data/26-34.docx"
        OUTPUT_PATH = "output.json"
        result = process_alignment(JSON_PATH, DOC_PATH, OUTPUT_PATH)
        print(result["message"])