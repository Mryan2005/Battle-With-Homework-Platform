import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

import keyboard


class JupyterTreeInput:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("基于树结构的 Jupyter 自动输入工具")
        self.root.geometry("600x300")
        self.status_var = tk.StringVar(value="按 Ctrl+Alt+Enter 或点击 '开始输入' 后，2 秒后自动输入")

        ttk.Label(root, textvariable=self.status_var, wraplength=550).pack(pady=20)
        self.btn = ttk.Button(root, text="开始输入 [Ctrl+Alt+Enter]", command=self.start)
        self.btn.pack(pady=10)

        self.stop_event = threading.Event()

        try:
            keyboard.add_hotkey("ctrl+alt+enter", lambda: self.root.after(0, self.start), suppress=True)
            print("✅ 快捷键 Ctrl+Alt+Enter 注册成功")
        except Exception as e:
            print(f"❌ 快捷键注册失败: {e}")
            messagebox.showwarning("警告", "快捷键注册失败，请以管理员权限运行")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def start(self):
        content = self._get_clipboard()
        if not content:
            self.status_var.set("剪贴板为空！请复制代码后重试")
            return

        # 预处理内容，转换为树结构
        try:
            content = content.replace('\r\n', '\n').replace('\r', '\n')  # 标准化换行符
            content = content.expandtabs(4)  # 将所有 Tab 转为 4 个空格
            lines = content.split('\n')
            self.tree = self._build_tree(lines)
        except Exception as e:
            print(f"内容处理失败: {e}")
            messagebox.showerror("错误", f"内容处理失败：{e}")
            return

        self.status_var.set("⏳ 2 秒后开始输入，请焦点切换到 Jupyter Notebook 的单元格")
        self.btn.config(state="disabled")
        self.stop_event.clear()

        self.root.iconify()  # 最小化窗口，方便切换焦点到目标位置

        threading.Thread(target=self._execute_input, daemon=True).start()

    def _get_clipboard(self) -> str:
        try:
            return self.root.clipboard_get()
        except:
            return ""

    class TreeNode:
        """
        树节点类，保存行内容和层级关系
        """

        def __init__(self, text: str, depth: int):
            self.text = text
            self.depth = depth
            self.children = []

    def _build_tree(self, lines: list[str]) -> "TreeNode":
        """
        构建树结构
        """
        root = self.TreeNode("", -1)  # 创建虚拟根节点
        stack = [root]  # 栈，用于追踪当前层级

        for line in lines:
            stripped_line = line.lstrip()  # 去掉前导空格
            if not stripped_line:  # 空行直接跳过
                continue

            # 计算缩进深度（以 4 空格为单位）
            indent = (len(line) - len(stripped_line))
            depth = indent // 4

            # 新建节点
            node = self.TreeNode(stripped_line, depth)

            # 根据当前深度找到正确的父节点
            while stack and stack[-1].depth >= depth:
                stack.pop()

            # 添加到父节点的子节点中
            stack[-1].children.append(node)
            stack.append(node)

        return root

    def _execute_input(self):
        """
        执行输入命令
        """
        # 倒计时 2 秒
        for i in range(2, 0, -1):
            self.status_var.set(f"⏳ {i} 秒后开始输入...")
            time.sleep(1)

        self.status_var.set("⌨ 正在输入中...")

        try:
            self._traverse_and_input(self.tree, current_depth=0)
            self.status_var.set("✅ 输入完成！")
        except Exception as e:
            print(f"输入失败: {e}")
            self.status_var.set(f"❌ 输入失败：{e}")
        finally:
            self.btn.config(state="normal")
            self.root.deiconify()  # 恢复窗口

    def _traverse_and_input(self, node: "TreeNode", current_depth: int):
        """
        使用先序遍历输入树的内容，控制缩进级别
        """
        for child in node.children:
            # 检查是否终止
            if self.stop_event.is_set():
                return

            # 调整缩进到目标深度
            while current_depth < child.depth:
                keyboard.write("    ")  # 输入 4 个空格
                current_depth += 1

            while current_depth > child.depth:
                keyboard.write("\b\b\b\b")  # 删除 4 个空格（退格键实现）
                current_depth -= 1

            # 输入当前节点内容
            keyboard.write(child.text, delay=0.01)  # 字符之间的短延迟，避免丢字符
            keyboard.press_and_release('enter')  # 模拟回车键
            time.sleep(0.05)  # 换行操作增加稍长延迟

            # 遍历子节点
            current_depth = self._traverse_and_input(child, current_depth)

        return current_depth  # 返回最终的深度

    def on_close(self):
        """
        处理窗口关闭事件，清理资源
        """
        self.stop_event.set()
        keyboard.unhook_all()
        self.root.destroy()


if __name__ == "__main__":
    print("=" * 50)
    print("树结构 + Jupyter Notebook 自动输入工具")
    print("=" * 50)
    print("提示：如果快捷键无效，请以管理员权限运行")
    print("=" * 50)

    root = tk.Tk()
    app = JupyterTreeInput(root)
    root.mainloop()
