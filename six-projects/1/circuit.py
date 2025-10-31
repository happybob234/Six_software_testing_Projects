import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum
from typing import Dict, List, Tuple, Optional, Any


class GateType(Enum):
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    XOR = "XOR"
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"


class Gate:
    def __init__(self, gate_id: str, gate_type: GateType, x: int, y: int):
        self.id = gate_id
        self.type = gate_type
        self.x = x
        self.y = y
        self.inputs: List[str] = []
        self.output: Optional[bool] = None
        self.input_values: Dict[str, bool] = {}

    def compute_output(self, circuit) -> bool:
        """根据输入计算输出值（依赖其他门的 output）"""
        if self.type == GateType.INPUT:
            # 输入门的 output 由用户直接设置（True/False/None）
            return bool(self.output)

        # 收集输入门的输出（若未计算或为 None，则当作 False）
        input_vals = []
        for input_gate_id in self.inputs:
            input_gate = circuit.get_gate(input_gate_id)
            if input_gate:
                input_vals.append(bool(input_gate.output))
            else:
                input_vals.append(False)

        if self.type == GateType.AND:
            self.output = all(input_vals) if input_vals else False
        elif self.type == GateType.OR:
            self.output = any(input_vals) if input_vals else False
        elif self.type == GateType.NOT:
            self.output = not input_vals[0] if input_vals else True
        elif self.type == GateType.XOR:
            self.output = (sum(1 for v in input_vals if v) % 2 == 1) if input_vals else False
        elif self.type == GateType.OUTPUT:
            self.output = input_vals[0] if input_vals else False
        else:
            self.output = False

        return self.output


class Circuit:
    def __init__(self):
        self.gates: Dict[str, Gate] = {}
        self.connections: List[Tuple[str, str]] = []  # (source, target)

    def add_gate(self, gate_id: str, gate_type: GateType, x: int, y: int) -> bool:
        if gate_id in self.gates:
            return False
        self.gates[gate_id] = Gate(gate_id, gate_type, x, y)
        # 默认输入门默认为 False（便于显示），也可为 None
        if gate_type == GateType.INPUT:
            self.gates[gate_id].output = False
        return True

    def remove_gate(self, gate_id: str) -> bool:
        if gate_id not in self.gates:
            return False
        # 移除所有相关连接
        self.connections = [c for c in self.connections if c[0] != gate_id and c[1] != gate_id]
        # 从其他门的 inputs 中移除
        for gate in self.gates.values():
            if gate_id in gate.inputs:
                gate.inputs.remove(gate_id)
                gate.input_values.pop(gate_id, None)
        del self.gates[gate_id]
        return True

    def add_connection(self, source_id: str, target_id: str) -> bool:
        if source_id not in self.gates or target_id not in self.gates:
            return False
        if (source_id, target_id) in self.connections:
            return False
        target_gate = self.gates[target_id]

        # 规则：INPUT 不能作为目标；NOT/OUTPUT 只能有 1 个输入；AND/OR/XOR 最多 2 个输入
        if target_gate.type == GateType.INPUT:
            return False
        max_inputs = 1 if target_gate.type in (GateType.NOT, GateType.OUTPUT) else 2
        if len(target_gate.inputs) >= max_inputs:
            return False

        self.connections.append((source_id, target_id))
        target_gate.inputs.append(source_id)
        return True

    def remove_connection(self, source_id: str, target_id: str) -> bool:
        if (source_id, target_id) not in self.connections:
            return False
        self.connections.remove((source_id, target_id))
        target_gate = self.gates.get(target_id)
        if target_gate and source_id in target_gate.inputs:
            target_gate.inputs.remove(source_id)
            target_gate.input_values.pop(source_id, None)
        return True

    def get_gate(self, gate_id: str) -> Optional[Gate]:
        return self.gates.get(gate_id)

    def get_input_gates(self) -> List[Gate]:
        return [g for g in self.gates.values() if g.type == GateType.INPUT]

    def get_output_gates(self) -> List[Gate]:
        return [g for g in self.gates.values() if g.type == GateType.OUTPUT]

    def _topological_sort(self) -> List[str]:
        """
        拓扑排序
        步骤：
        1. 初始化所有门的入度为0
        2. 遍历所有连接，增加目标门的入度
        3. 将入度为0的门加入队列
        4. 循环处理队列：
           - 出队一个门，加入结果列表
           - 遍历该门的所有输出连接，减少目标门入度
           - 如果目标门入度变为0，加入队列
        5. 检查结果列表长度是否等于门总数：
           - 相等：返回排序结果
           - 不相等：返回空列表（存在环）
        """
        # 处理空电路的情况
        if not self.gates:
            return []

        in_degree = {gid: 0 for gid in self.gates}

        # 统计每个门的入度
        for source_id, target_id in self.connections:
            if target_id in in_degree:
                in_degree[target_id] += 1

        # 将入度为0的门加入队列
        queue = [gid for gid, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            current_gate = queue.pop(0)
            result.append(current_gate)

            # 遍历当前门的所有输出连接
            for source_id, target_id in self.connections:
                if source_id == current_gate:
                    in_degree[target_id] -= 1
                    if in_degree[target_id] == 0:
                        queue.append(target_id)

        # 检查是否存在环
        if len(result) != len(self.gates):
            return []  # 存在环
        return result

    def simulate(self) -> bool:
        """
        模拟电路运行
        步骤：
        1. 调用_topological_sort获取排序后的门ID列表
        2. 如果排序结果为空，返回False（存在环无法模拟）
        3. 清空所有非INPUT门的output值
        4. 按拓扑顺序调用每个门的compute_output方法
        5. 返回True
        """
        order = self._topological_sort()

        # 修改这里：空电路应该返回True，只有有环的电路才返回False
        if not order and self.gates:  # 有门但排序为空说明有环
            return False
        if not order and not self.gates:  # 没有门，空电路
            return True

        # 清空所有非INPUT门的output值
        for gate_id, gate in self.gates.items():
            if gate.type != GateType.INPUT:
                gate.output = None

        # 按拓扑顺序计算每个门的输出
        for gate_id in order:
            gate = self.gates[gate_id]
            gate.compute_output(self)

        return True


class CircuitSimulatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("逻辑电路模拟器（安全删除/撤销）")
        self.root.geometry("1100x720")

        self.circuit = Circuit()
        self.selected_gate_type: Optional[GateType] = None
        self.connection_mode = False
        self.connection_source: Optional[Gate] = None

        # 新增模式管理： "place" | "connect" | "delete" | "none"
        self.mode = "none"

        # 撤销栈：每项为 (action, payload)
        # action: "add_gate","remove_gate","add_conn","remove_conn","set_input"
        self.undo_stack: List[Tuple[str, Any]] = []

        self.setup_ui()
        self.gate_counters = {gt: 0 for gt in GateType}

    def setup_ui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 8))

        # 放置门按钮
        for gtype in (GateType.AND, GateType.OR, GateType.NOT, GateType.XOR, GateType.INPUT, GateType.OUTPUT):
            ttk.Button(toolbar, text=gtype.value, command=lambda gt=gtype: self.select_gate_type(gt)).pack(side=tk.LEFT, padx=4)

        ttk.Button(toolbar, text="连接模式", command=self.toggle_connection_mode).pack(side=tk.LEFT, padx=6)
        ttk.Button(toolbar, text="删除模式", command=self.toggle_delete_mode).pack(side=tk.LEFT, padx=6)
        ttk.Button(toolbar, text="运行模拟", command=self.run_simulation).pack(side=tk.LEFT, padx=6)
        ttk.Button(toolbar, text="撤销 (Ctrl+Z)", command=self.undo).pack(side=tk.LEFT, padx=6)
        ttk.Button(toolbar, text="清除电路", command=self.clear_circuit).pack(side=tk.LEFT, padx=6)

        # 画布
        self.canvas = tk.Canvas(main_frame, bg="white", relief=tk.SUNKEN, bd=2)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Button-3>", self.on_canvas_right_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)

        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪 - 选择门类型开始设计电路")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(6, 0))

        # 键绑定：撤销
        self.root.bind_all("<Control-z>", lambda e: self.undo())

        # 高亮缓存
        self.hover_highlight: Optional[Tuple[str, str]] = None  # ("gate", gate_id) or ("conn", (s,t))

    # ---------------- UI 操作 ----------------
    def select_gate_type(self, gate_type: GateType):
        self.selected_gate_type = gate_type
        self.mode = "place"
        self.connection_mode = False
        self.connection_source = None
        self.status_var.set(f"放置模式: {gate_type.value} - 在画布上点击放置")

    def toggle_connection_mode(self):
        if self.mode == "connect":
            self.mode = "none"
            self.connection_source = None
            self.status_var.set("连接模式已关闭")
        else:
            self.mode = "connect"
            self.selected_gate_type = None
            self.connection_source = None
            self.status_var.set("连接模式 - 点击源门然后点击目标门建立连接")

    def toggle_delete_mode(self):
        if self.mode == "delete":
            self.mode = "none"
            self.status_var.set("删除模式已关闭")
        else:
            self.mode = "delete"
            self.selected_gate_type = None
            self.connection_source = None
            self.status_var.set("删除模式 - 点击门或连线以删除（会询问确认）")

    # ---------------- 事件处理 ----------------
    def on_canvas_click(self, event):
        x, y = event.x, event.y
        # 优先处理删除模式
        if self.mode == "delete":
            self.handle_delete_click(x, y)
            return

        if self.mode == "connect":
            self.handle_connection_click(x, y)
            return

        if self.mode == "place" and self.selected_gate_type:
            self.handle_place_gate(x, y)
            return

        # 默认：点击选中门（切换选择状态）
        clicked = self.find_gate_at_position(x, y)
        if clicked:
            self.status_var.set(f"选中门 {clicked.id}（右键切换/删除）")
        else:
            self.status_var.set("空白区域")

    def on_canvas_right_click(self, event):
        x, y = event.x, event.y
        clicked_gate = self.find_gate_at_position(x, y)
        if clicked_gate:
            if clicked_gate.type == GateType.INPUT:
                # 切换输入值，记录到撤销栈
                prev = clicked_gate.output
                new = not bool(prev)
                clicked_gate.output = new
                self.undo_stack.append(("set_input", (clicked_gate.id, prev)))
                self.draw_circuit()
                self.status_var.set(f"{clicked_gate.id} 切换为 {new}")
            else:
                # 弹出删除确认
                if messagebox.askyesno("确认删除", f"确定要删除门 {clicked_gate.id} 吗？"):
                    # 记录撤销信息：保存门对象和相关连接
                    saved_gate = self._serialize_gate(clicked_gate.id)
                    saved_conns = [(s, t) for s, t in self.circuit.connections if s == clicked_gate.id or t == clicked_gate.id]
                    self.circuit.remove_gate(clicked_gate.id)
                    self.undo_stack.append(("remove_gate", (saved_gate, saved_conns)))
                    self.draw_circuit()
                    self.status_var.set(f"已删除门 {clicked_gate.id}")
        else:
            # 右键空白：取消连接源
            self.connection_source = None

    def on_mouse_move(self, event):
        x, y = event.x, event.y
        # 更新 hover_highlight（门或连接）
        g = self.find_gate_at_position(x, y)
        if g:
            self.hover_highlight = ("gate", g.id)
            self.canvas.config(cursor="hand2")
        else:
            conn = self.find_connection_at_position(x, y, tolerance=6)
            if conn:
                self.hover_highlight = ("conn", conn)
                self.canvas.config(cursor="hand2")
            else:
                self.hover_highlight = None
                self.canvas.config(cursor="")

        # 仅做高亮，不强制重绘全部（简单方案：重绘）
        self.draw_circuit()

    # ---------------- 放置与连接 ----------------
    def handle_place_gate(self, x: int, y: int):
        gt = self.selected_gate_type
        self.gate_counters[gt] += 1
        gate_id = f"{gt.value}_{self.gate_counters[gt]}"
        if self.circuit.add_gate(gate_id, gt, x, y):
            # 加入撤销栈（可移除此门）
            self.undo_stack.append(("add_gate", gate_id))
            self.draw_circuit()
            self.status_var.set(f"已放置 {gate_id}")
        else:
            messagebox.showerror("错误", "无法放置门（ID 冲突？）")

    def handle_connection_click(self, x: int, y: int):
        clicked = self.find_gate_at_position(x, y)
        if not clicked:
            self.status_var.set("连接模式：未点击到门")
            return
        if self.connection_source is None:
            self.connection_source = clicked
            self.status_var.set(f"已选择源门 {clicked.id} - 现在选择目标门")
        else:
            if self.connection_source.id == clicked.id:
                messagebox.showwarning("无效操作", "不能连接到自身")
                self.connection_source = None
                return
            # 尝试建立连接
            if self.circuit.add_connection(self.connection_source.id, clicked.id):
                # 记录撤销信息
                self.undo_stack.append(("add_conn", (self.connection_source.id, clicked.id)))
                self.draw_circuit()
                self.status_var.set(f"已连接 {self.connection_source.id} -> {clicked.id}")
            else:
                messagebox.showerror("错误", "无法建立连接（可能输入已满或已存在）")
            self.connection_source = None

    # ---------------- 删除逻辑 ----------------
    def handle_delete_click(self, x: int, y: int):
        # 先尝试删除门（目标区更大），再尝试删除连线
        clicked_gate = self.find_gate_at_position(x, y)
        if clicked_gate:
            if messagebox.askyesno("确认删除", f"确定要删除门 {clicked_gate.id} 吗？"):
                saved_gate = self._serialize_gate(clicked_gate.id)
                saved_conns = [(s, t) for s, t in self.circuit.connections if s == clicked_gate.id or t == clicked_gate.id]
                self.circuit.remove_gate(clicked_gate.id)
                self.undo_stack.append(("remove_gate", (saved_gate, saved_conns)))
                self.draw_circuit()
                self.status_var.set(f"已删除门 {clicked_gate.id}")
            return

        conn = self.find_connection_at_position(x, y, tolerance=6)
        if conn:
            s, t = conn
            if messagebox.askyesno("确认删除", f"确定要删除连接 {s} -> {t} 吗？"):
                self.circuit.remove_connection(s, t)
                self.undo_stack.append(("remove_conn", (s, t)))
                self.draw_circuit()
                self.status_var.set(f"已删除连接 {s} -> {t}")
            return

        self.status_var.set("未选中任何门或连线")

    # ---------------- 工具：检测门/连线 ----------------
    def find_gate_at_position(self, x: int, y: int, radius: int = 30) -> Optional[Gate]:
        for gate in list(self.circuit.gates.values()):
            if ((gate.x - x) ** 2 + (gate.y - y) ** 2) <= radius ** 2:
                return gate
        return None

    def find_connection_at_position(self, x: int, y: int, tolerance: float = 5.0) -> Optional[Tuple[str, str]]:
        for (s, t) in self.circuit.connections:
            sg = self.circuit.get_gate(s)
            tg = self.circuit.get_gate(t)
            if not sg or not tg:
                continue
            dist = self._point_line_distance(x, y, sg.x, sg.y, tg.x, tg.y)
            if dist <= tolerance:
                return (s, t)
        return None

    def _point_line_distance(self, px, py, x1, y1, x2, y2) -> float:
        # 计算点到线段距离
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return ((px - x1) ** 2 + (py - y1) ** 2) ** 0.5
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        projx = x1 + t * dx
        projy = y1 + t * dy
        return ((px - projx) ** 2 + (py - projy) ** 2) ** 0.5

    # ---------------- 绘制 ----------------
    def draw_circuit(self):
        self.canvas.delete("all")
        # 绘制连接线（先画线，后画门，保证门在上层）
        for s, t in self.circuit.connections:
            sg = self.circuit.get_gate(s)
            tg = self.circuit.get_gate(t)
            if not sg or not tg:
                continue
            color = "black"
            width = 2
            if self.hover_highlight and self.hover_highlight[0] == "conn" and tuple(self.hover_highlight[1]) == (s, t):
                color = "red"
                width = 3
            self.canvas.create_line(sg.x, sg.y, tg.x, tg.y, arrow=tk.LAST, fill=color, width=width)


        for gate in self.circuit.gates.values():
            outline = "black"
            width = 2
            fill = "lightblue"
            if gate.type == GateType.INPUT:
                fill = "lightgreen" if gate.output else "lightcoral"
            elif gate.type == GateType.OUTPUT:
                fill = "lightyellow"


            if self.mode == "delete" and self.hover_highlight and self.hover_highlight[0] == "gate" and self.hover_highlight[1] == gate.id:
                outline = "red"
                width = 3

            if gate.type in (GateType.AND, GateType.OR, GateType.XOR):
                self.canvas.create_rectangle(gate.x - 30, gate.y - 20, gate.x + 30, gate.y + 20,
                                             fill=fill, outline=outline, width=width)
                self.canvas.create_text(gate.x, gate.y, text=gate.type.value, font=("Arial", 10, "bold"))
            elif gate.type == GateType.NOT:
                self.canvas.create_polygon(gate.x - 30, gate.y - 20, gate.x + 30, gate.y, gate.x - 30, gate.y + 20,
                                           fill=fill, outline=outline, width=width)
                self.canvas.create_text(gate.x - 10, gate.y, text=gate.type.value, font=("Arial", 10, "bold"))
            else:
                self.canvas.create_oval(gate.x - 20, gate.y - 20, gate.x + 20, gate.y + 20,
                                        fill=fill, outline=outline, width=width)
                self.canvas.create_text(gate.x, gate.y, text=gate.type.value, font=("Arial", 8, "bold"))


            self.canvas.create_text(gate.x, gate.y + 30, text=gate.id, font=("Arial", 8))

            if gate.output is not None:
                txt = "1" if gate.output else "0"
                col = "green" if gate.output else "red"
                self.canvas.create_text(gate.x, gate.y - 30, text=txt, fill=col, font=("Arial", 10, "bold"))

        if self.mode == "connect" and self.connection_source:
            src = self.connection_source
            self.canvas.create_oval(src.x - 26, src.y - 26, src.x + 26, src.y + 26, outline="blue", width=2)


    def run_simulation(self):
        ok = self.circuit.simulate()
        if ok:
            self.draw_circuit()
            out_gates = self.circuit.get_output_gates()
            if out_gates:
                text = " | ".join([f"{g.id}:{'1' if g.output else '0'}" for g in out_gates])
                self.status_var.set(f"模拟完成 - 输出: {text}")
            else:
                self.status_var.set("模拟完成")
        else:
            messagebox.showerror("错误", "电路存在环或无法拓扑排序，无法模拟")

    def clear_circuit(self):
        if messagebox.askyesno("确认", "确定要清除整个电路吗？"):

            snapshot = self._serialize_all()
            self.undo_stack.append(("clear_all", snapshot))
            self.circuit = Circuit()
            self.gate_counters = {gt: 0 for gt in GateType}
            self.draw_circuit()
            self.status_var.set("电路已清除")

    def undo(self):
        if not self.undo_stack:
            self.status_var.set("没有可撤销的操作")
            return
        action, payload = self.undo_stack.pop()
        if action == "add_gate":
            gid = payload
            self.circuit.remove_gate(gid)
            self.status_var.set(f"撤销：移除门 {gid}")
        elif action == "remove_gate":
            saved_gate, saved_conns = payload
            self._restore_gate(saved_gate)
            for s, t in saved_conns:

                if s in self.circuit.gates and t in self.circuit.gates:
                    self.circuit.add_connection(s, t)
            self.status_var.set(f"撤销：恢复门 {saved_gate['id']}")
        elif action == "add_conn":
            s, t = payload
            self.circuit.remove_connection(s, t)
            self.status_var.set(f"撤销：移除连接 {s}->{t}")
        elif action == "remove_conn":
            s, t = payload
            self.circuit.add_connection(s, t)
            self.status_var.set(f"撤销：恢复连接 {s}->{t}")
        elif action == "set_input":
            gid, prev = payload
            gate = self.circuit.get_gate(gid)
            if gate and gate.type == GateType.INPUT:
                gate.output = prev
            self.status_var.set(f"撤销：还原输入 {gid}")
        elif action == "clear_all":
            self._restore_all(payload)
            self.status_var.set("撤销：恢复全部电路")
        else:
            self.status_var.set("未知撤销操作")
        self.draw_circuit()


    def _serialize_gate(self, gid: str) -> Dict:
        g = self.circuit.get_gate(gid)
        return {
            "id": g.id,
            "type": g.type.value,
            "x": g.x,
            "y": g.y,
            "output": g.output,
            "inputs": list(g.inputs)
        }

    def _restore_gate(self, data: Dict):
        gid = data["id"]
        gtype = GateType(data["type"])
        self.circuit.add_gate(gid, gtype, data["x"], data["y"])
        gate = self.circuit.get_gate(gid)
        gate.output = data.get("output", None)
        gate.inputs = list(data.get("inputs", []))

    def _serialize_all(self) -> Dict:
        return {
            "gates": [self._serialize_gate(gid) for gid in self.circuit.gates],
            "conns": list(self.circuit.connections)
        }

    def _restore_all(self, snapshot: Dict):
        self.circuit = Circuit()
        for gdata in snapshot.get("gates", []):
            self._restore_gate(gdata)

        for s, t in snapshot.get("conns", []):
            if s in self.circuit.gates and t in self.circuit.gates:
                self.circuit.add_connection(s, t)


def main():
    root = tk.Tk()
    app = CircuitSimulatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
