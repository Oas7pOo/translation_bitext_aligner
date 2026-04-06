import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
import json
from flow import process_alignment

class AlignmentUI:
    def __init__(self, root):
        self.root = root
        self.root.title("跨语言文本对齐工具")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        # 设置字体
        self.font = ("Microsoft YaHei", 10)
        
        # 创建主框架
        self.main_frame = tk.Frame(root, padx=20, pady=20)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 创建对齐功能标签页
        self.alignment_frame = tk.Frame(self.notebook)
        self.notebook.add(self.alignment_frame, text="文本对齐")
        
        # 创建合并功能标签页
        self.merge_frame = tk.Frame(self.notebook)
        self.notebook.add(self.merge_frame, text="JSON合并")
        
        # 文件路径变量
        self.json_path = tk.StringVar()
        self.doc_path = tk.StringVar()
        self.output_path = tk.StringVar(value="output.json")
        
        # 合并功能变量
        self.merge_files = []
        self.merge_output_path = tk.StringVar(value="merged_output.json")
        
        # 创建界面元素
        self.create_alignment_widgets()
        self.create_merge_widgets()
        
        # 处理线程
        self.process_thread = None
    
    def create_alignment_widgets(self):
        # 标题
        title_label = tk.Label(
            self.alignment_frame, 
            text="跨语言文本对齐", 
            font=("Microsoft YaHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 文件选择区域
        file_frame = tk.Frame(self.alignment_frame)
        file_frame.pack(fill=tk.X, pady=10)
        
        # JSON文件选择
        json_frame = tk.Frame(file_frame)
        json_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(json_frame, text="JSON文件:", font=self.font).pack(side=tk.LEFT, padx=5)
        json_entry = tk.Entry(json_frame, textvariable=self.json_path, width=40, font=self.font)
        json_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(
            json_frame, 
            text="浏览", 
            command=self.browse_json, 
            font=self.font, 
            width=10
        ).pack(side=tk.RIGHT, padx=5)
        
        # DOCX文件选择
        doc_frame = tk.Frame(file_frame)
        doc_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(doc_frame, text="DOCX文件:", font=self.font).pack(side=tk.LEFT, padx=5)
        doc_entry = tk.Entry(doc_frame, textvariable=self.doc_path, width=40, font=self.font)
        doc_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(
            doc_frame, 
            text="浏览", 
            command=self.browse_doc, 
            font=self.font, 
            width=10
        ).pack(side=tk.RIGHT, padx=5)
        
        # 输出文件选择
        output_frame = tk.Frame(file_frame)
        output_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(output_frame, text="输出文件:", font=self.font).pack(side=tk.LEFT, padx=5)
        output_entry = tk.Entry(output_frame, textvariable=self.output_path, width=40, font=self.font)
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(
            output_frame, 
            text="浏览", 
            command=self.browse_output, 
            font=self.font, 
            width=10
        ).pack(side=tk.RIGHT, padx=5)
        
        # 运行按钮
        self.run_button = tk.Button(
            self.alignment_frame, 
            text="开始对齐", 
            command=self.start_process, 
            font=("Microsoft YaHei", 12, "bold"),
            bg="#4CAF50",
            fg="white",
            height=2
        )
        self.run_button.pack(pady=20)
        
        # 状态区域
        status_frame = tk.Frame(self.alignment_frame)
        status_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        tk.Label(status_frame, text="处理状态:", font=self.font).pack(anchor=tk.W, pady=5)
        
        # 滚动条
        scrollbar = tk.Scrollbar(status_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 状态文本框
        self.status_text = tk.Text(
            status_frame, 
            height=10, 
            font=self.font, 
            wrap=tk.WORD,
            yscrollcommand=scrollbar.set
        )
        self.status_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.status_text.yview)
        
        # 禁止编辑
        self.status_text.config(state=tk.DISABLED)
    
    def create_merge_widgets(self):
        # 标题
        title_label = tk.Label(
            self.merge_frame, 
            text="JSON文件合并", 
            font=("Microsoft YaHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 文件列表区域
        files_frame = tk.Frame(self.merge_frame)
        files_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        tk.Label(files_frame, text="待合并的JSON文件:", font=self.font).pack(anchor=tk.W, pady=5)
        
        # 滚动条
        scrollbar = tk.Scrollbar(files_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 文件列表
        self.files_listbox = tk.Listbox(
            files_frame, 
            font=self.font,
            yscrollcommand=scrollbar.set
        )
        self.files_listbox.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.files_listbox.yview)
        
        # 按钮区域
        buttons_frame = tk.Frame(self.merge_frame)
        buttons_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(
            buttons_frame, 
            text="添加文件", 
            command=self.add_merge_file, 
            font=self.font, 
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            buttons_frame, 
            text="移除文件", 
            command=self.remove_merge_file, 
            font=self.font, 
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            buttons_frame, 
            text="清空列表", 
            command=self.clear_merge_files, 
            font=self.font, 
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        # 输出文件选择
        output_frame = tk.Frame(self.merge_frame)
        output_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(output_frame, text="输出文件:", font=self.font).pack(side=tk.LEFT, padx=5)
        output_entry = tk.Entry(output_frame, textvariable=self.merge_output_path, width=40, font=self.font)
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(
            output_frame, 
            text="浏览", 
            command=self.browse_merge_output, 
            font=self.font, 
            width=10
        ).pack(side=tk.RIGHT, padx=5)
        
        # 合并按钮
        self.merge_button = tk.Button(
            self.merge_frame, 
            text="开始合并", 
            command=self.start_merge, 
            font=("Microsoft YaHei", 12, "bold"),
            bg="#2196F3",
            fg="white",
            height=2
        )
        self.merge_button.pack(pady=20)
    
    def browse_json(self):
        file_path = filedialog.askopenfilename(
            title="选择JSON文件",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            self.json_path.set(file_path)
    
    def browse_doc(self):
        file_path = filedialog.askopenfilename(
            title="选择DOCX文件",
            filetypes=[("DOCX files", "*.docx"), ("All files", "*.*")]
        )
        if file_path:
            self.doc_path.set(file_path)
    
    def browse_output(self):
        file_path = filedialog.asksaveasfilename(
            title="保存输出文件",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            self.output_path.set(file_path)
    
    def update_status(self, message):
        """更新状态文本"""
        self.status_text.config(state=tk.NORMAL)
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.config(state=tk.DISABLED)
    
    def start_process(self):
        """开始处理"""
        # 检查文件路径
        json_path = self.json_path.get().strip()
        doc_path = self.doc_path.get().strip()
        output_path = self.output_path.get().strip()
        
        if not json_path:
            messagebox.showerror("错误", "请选择JSON文件")
            return
        
        if not doc_path:
            messagebox.showerror("错误", "请选择DOCX文件")
            return
        
        if not output_path:
            messagebox.showerror("错误", "请指定输出文件路径")
            return
        
        # 检查文件是否存在
        if not os.path.exists(json_path):
            messagebox.showerror("错误", f"JSON文件不存在: {json_path}")
            return
        
        if not os.path.exists(doc_path):
            messagebox.showerror("错误", f"DOCX文件不存在: {doc_path}")
            return
        
        # 清空状态
        self.status_text.config(state=tk.NORMAL)
        self.status_text.delete(1.0, tk.END)
        self.status_text.config(state=tk.DISABLED)
        
        # 禁用按钮
        self.run_button.config(state=tk.DISABLED, text="处理中...")
        
        # 启动处理线程
        self.process_thread = threading.Thread(
            target=self.process_alignment_thread,
            args=(json_path, doc_path, output_path)
        )
        self.process_thread.daemon = True
        self.process_thread.start()
    
    def process_alignment_thread(self, json_path, doc_path, output_path):
        """在后台线程中处理对齐"""
        # 回调函数
        def callback(message):
            self.root.after(0, self.update_status, message)
        
        # 执行处理
        result = process_alignment(json_path, doc_path, output_path, callback)
        
        # 处理完成
        def on_completion():
            self.run_button.config(state=tk.NORMAL, text="开始对齐")
            if result["success"]:
                messagebox.showinfo(
                    "成功", 
                    f"处理完成！\n耗时：{result['processing_time']:.2f}秒\n输出文件：{result['output_path']}"
                )
            else:
                messagebox.showerror("错误", result["message"])
        
        self.root.after(0, on_completion)
    
    def add_merge_file(self):
        """添加要合并的JSON文件"""
        file_paths = filedialog.askopenfilenames(
            title="选择要合并的JSON文件",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        for file_path in file_paths:
            if file_path not in self.merge_files:
                self.merge_files.append(file_path)
                self.files_listbox.insert(tk.END, os.path.basename(file_path))
    
    def remove_merge_file(self):
        """移除选中的文件"""
        selected_indices = self.files_listbox.curselection()
        if selected_indices:
            # 从后往前删除，避免索引变化
            for index in sorted(selected_indices, reverse=True):
                self.files_listbox.delete(index)
                del self.merge_files[index]
    
    def clear_merge_files(self):
        """清空文件列表"""
        self.files_listbox.delete(0, tk.END)
        self.merge_files = []
    
    def browse_merge_output(self):
        """选择合并输出文件"""
        file_path = filedialog.asksaveasfilename(
            title="保存合并结果",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            self.merge_output_path.set(file_path)
    
    def start_merge(self):
        """开始合并过程"""
        # 检查文件列表
        if not self.merge_files:
            messagebox.showerror("错误", "请添加要合并的JSON文件")
            return
        
        # 检查输出路径
        output_path = self.merge_output_path.get().strip()
        if not output_path:
            messagebox.showerror("错误", "请指定输出文件路径")
            return
        
        # 禁用按钮
        self.merge_button.config(state=tk.DISABLED, text="合并中...")
        
        # 启动合并线程
        merge_thread = threading.Thread(
            target=self.merge_thread,
            args=(self.merge_files, output_path)
        )
        merge_thread.daemon = True
        merge_thread.start()
    
    def merge_thread(self, files, output_path):
        """合并线程"""
        try:
            # 执行合并
            result = self.merge_json_files(files, output_path)
            
            # 处理完成
            def on_completion():
                self.merge_button.config(state=tk.NORMAL, text="开始合并")
                if result["success"]:
                    messagebox.showinfo(
                        "成功", 
                        f"合并完成！\n输出文件：{result['output_path']}"
                    )
                else:
                    messagebox.showerror("错误", result["message"])
            
            self.root.after(0, on_completion)
            
        except Exception as e:
            def on_error():
                self.merge_button.config(state=tk.NORMAL, text="开始合并")
                messagebox.showerror("错误", f"合并失败：{str(e)}")
            
            self.root.after(0, on_error)
    
    def merge_json_files(self, files, output_path):
        """合并JSON文件的核心逻辑
        
        Args:
            files: JSON文件路径列表
            output_path: 输出文件路径
        
        Returns:
            dict: 合并结果
        """
        try:
            # 读取所有JSON文件
            all_items = []
            for file_path in files:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    all_items.extend(data)
            
            # 按key和original分组
            grouped_items = {}
            for item in all_items:
                key = item.get("key", "")
                original = item.get("original", "")
                translation = item.get("translation", "")
                context = item.get("context", "")
                
                # 生成唯一键
                group_key = f"{key}_{original}"
                
                if group_key not in grouped_items:
                    # 新分组
                    grouped_items[group_key] = {
                        "key": key,
                        "original": original,
                        "translations": set(),  # 使用集合去重
                        "context": context
                    }
                
                # 添加翻译（去重）
                if translation:
                    grouped_items[group_key]["translations"].add(translation)
            
            # 构建合并结果
            merged_items = []
            for group in grouped_items.values():
                # 将翻译集合转换为换行分隔的字符串
                translations = list(group["translations"])
                merged_translation = "\n".join(translations)
                
                merged_item = {
                    "key": group["key"],
                    "original": group["original"],
                    "translation": merged_translation,
                    "context": group["context"]
                }
                merged_items.append(merged_item)
            
            # 写入输出文件
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(merged_items, f, ensure_ascii=False, indent=2)
            
            return {
                "success": True,
                "message": f"成功合并 {len(files)} 个文件，共 {len(merged_items)} 条记录",
                "output_path": output_path
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"合并失败：{str(e)}",
                "output_path": ""
            }

if __name__ == "__main__":
    root = tk.Tk()
    app = AlignmentUI(root)
    root.mainloop()