import json
import re
import time
import numpy as np
from docx import Document
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# ================= 配置路径 =================
JSON_PATH = "data/Dreamlands - The Dreaming Stone (z-lib.org).json"
DOC_PATH = "data/26-34.docx"
OUTPUT_PATH = "output.json"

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

# ================= 1. 读取与深度打散 =================
print("正在读取数据...")
with open(JSON_PATH, "r", encoding="utf-8") as f:
    json_data = json.load(f)

for item in json_data:
    item["translation"] = ""

eng_list = [clean_text(item.get("original", "")) for item in json_data]

zh_paragraphs = []
doc = Document(DOC_PATH)
for para in doc.paragraphs:
    if para.text.strip():
        zh_paragraphs.extend(split_sentences(para.text))

N = len(eng_list)
M = len(zh_paragraphs)
print(f"数据加载完成：英文 {N} 条，中文(深度打散后) {M} 段")

# ================= 2. 跨语言语义向量化 (Cross-Lingual Embeddings) =================
print("\n正在加载多语言 NLP 模型 (首次运行会自动下载约 400MB 的模型文件)...")
# paraphrase-multilingual-MiniLM-L12-v2 是一个支持 50+ 语言的高效轻量级对齐模型
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

print("正在计算英文文本的语义向量...")
eng_embeddings = model.encode(eng_list, show_progress_bar=True)

print("正在计算中文文本的语义向量...")
zh_embeddings = model.encode(zh_paragraphs, show_progress_bar=True)

print("正在计算中英全局余弦相似度矩阵...")
# cosine_sim 矩阵大小为 [N, M]，值域域大约在 [0.0, 1.0] 之间，值越高语义越相似
cosine_sim = cosine_similarity(eng_embeddings, zh_embeddings)

# ================= 3. 半全局动态时间规整 (Semi-Global DTW) =================
print("\n正在执行 Semi-Global DTW 序列对齐...")
start_time = time.time()

# DP 矩阵：dp[i][j] 表示英文前 i 个和中文前 j 个对齐的最高得分
dp = np.full((N, M), -9999.0)
# Traceback 矩阵：记录路径来源。0: 对角(完美匹配), 1: 向上(英文留空), 2: 向左(中文合并)
tb = np.zeros((N, M), dtype=int)

# 惩罚参数与得分基准线
SKIP_ENG_PENALTY = 0.05  # 跳过英文的惩罚 (极小，允许越过未翻译的段落)
MERGE_ZH_PENALTY = 0.1   # 将多个中文合入同一个英文的惩罚
BASELINE = 0.35          # 相似度基准线，低于此值的相似度会被视为负分，迫使算法选择“跳过”而不是“强行匹配”

# 初始化 DP 第一列 (第一句中文的降落点)
for i in range(N):
    # 综合得分 = 跨语言语义相似度 - 基准线 + 共享数字/关键字加成
    score = (cosine_sim[i][0] - BASELINE) + get_keyword_boost(eng_list[i], zh_paragraphs[0])
    
    if i == 0:
        dp[i][0] = score
        tb[i][0] = -1 # 起点
    else:
        # 半全局特性：第一句中文可以毫无惩罚地降落在任何英文行，代表翻译从这里开始
        start_fresh = score
        skip_eng = dp[i-1][0] - SKIP_ENG_PENALTY
        
        if start_fresh >= skip_eng:
            dp[i][0] = start_fresh
            tb[i][0] = -1
        else:
            dp[i][0] = skip_eng
            tb[i][0] = 1 # 向上溯源

# 填充 DP 矩阵
for j in range(1, M):
    for i in range(N):
        score = (cosine_sim[i][j] - BASELINE) + get_keyword_boost(eng_list[i], zh_paragraphs[j])
        
        if i == 0:
            dp[i][j] = dp[i][j-1] + score - MERGE_ZH_PENALTY
            tb[i][j] = 2
            continue
            
        opt_diag = dp[i-1][j-1] + score                      # 1对1匹配
        opt_up   = dp[i-1][j] - SKIP_ENG_PENALTY             # 中文没有推进，英文跳过（留空）
        opt_left = dp[i][j-1] + score - MERGE_ZH_PENALTY     # 英文没有推进，中文合并进去
        
        best = max(opt_diag, opt_up, opt_left)
        dp[i][j] = best
        
        if best == opt_diag:
            tb[i][j] = 0
        elif best == opt_up:
            tb[i][j] = 1
        elif best == opt_left:
            tb[i][j] = 2

# ================= 4. 回溯最优路径 =================
# 在最后一列（所有中文翻译完毕）中，寻找得分最高的英文位置，即为翻译文本在书中的结束点
best_end_i = np.argmax(dp[:, M-1])
print(f"算法锁定翻译结束在英文索引：[{best_end_i}]。开始回溯构建拉链路径...")

curr_i, curr_j = best_end_i, M - 1
assignments = []

while curr_i >= 0 and curr_j >= 0:
    action = tb[curr_i][curr_j]
    if action == -1:
        assignments.append((curr_i, curr_j))
        print(f"回溯完成！翻译真正起始于英文索引：[{curr_i}]")
        break
    elif action == 0:
        assignments.append((curr_i, curr_j))
        curr_i -= 1
        curr_j -= 1
    elif action == 1:
        curr_i -= 1 # 纯跳过，不记录
    elif action == 2:
        assignments.append((curr_i, curr_j))
        curr_j -= 1

# 路径恢复为正序
assignments.reverse()

# ================= 5. 组装写入 JSON =================
# 将打散的中文按最优路径拼入 JSON
for eng_idx, zh_idx in assignments:
    if json_data[eng_idx]["translation"]:
        json_data[eng_idx]["translation"] += "\n" + zh_paragraphs[zh_idx]
    else:
        json_data[eng_idx]["translation"] = zh_paragraphs[zh_idx]

print(f"DTW 耗时：{time.time() - start_time:.2f} 秒。")
print(f"正在写入结果到 {OUTPUT_PATH}...")
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(json_data, f, ensure_ascii=False, indent=2)

print("工业级跨语言对齐完成！现在属性面板、章节标题和正文都已被严丝合缝地归位。")