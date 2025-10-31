import sys
import os
import pytest
import allure
import time

# 设置路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

from circuit import Circuit, GateType


@allure.epic("电路模拟器")
@allure.feature("完整测试套件")
class TestCompleteCircuit:

    # ==================== 基础功能测试 ====================

    @allure.story("门管理")
    @allure.title("测试添加门-成功案例")
    def test_add_gate_success(self):
        """测试成功添加各种类型的门"""
        circuit = Circuit()

        with allure.step("添加AND门"):
            result = circuit.add_gate("gate1", GateType.AND, 100, 100)
            assert result is True
            assert "gate1" in circuit.gates

        with allure.step("添加INPUT门并验证默认输出"):
            result = circuit.add_gate("input1", GateType.INPUT, 200, 100)
            assert result is True
            assert circuit.gates["input1"].output is False

    @allure.story("门管理")
    @allure.title("测试添加门-重复ID失败")
    def test_add_gate_duplicate_id(self):
        """测试添加重复ID的门应该失败"""
        circuit = Circuit()
        circuit.add_gate("gate1", GateType.AND, 100, 100)

        with allure.step("尝试添加相同ID的门"):
            result = circuit.add_gate("gate1", GateType.OR, 200, 200)
            assert result is False

    @allure.story("门管理")
    @allure.title("测试删除门功能")
    def test_remove_gate(self):
        """测试删除门及其相关连接"""
        circuit = Circuit()
        circuit.add_gate("gate1", GateType.AND, 100, 100)
        circuit.add_gate("gate2", GateType.OR, 200, 200)
        circuit.add_connection("gate1", "gate2")

        with allure.step("删除门"):
            result = circuit.remove_gate("gate1")
            assert result is True
            assert "gate1" not in circuit.gates
            assert "gate1" not in circuit.gates["gate2"].inputs

    # ==================== 连接管理测试 ====================

    @allure.story("连接管理")
    @allure.title("测试添加连接-成功案例")
    def test_add_connection_success(self):
        """测试成功添加连接"""
        circuit = Circuit()
        circuit.add_gate("input1", GateType.INPUT, 100, 100)
        circuit.add_gate("and_gate", GateType.AND, 300, 150)
        circuit.add_gate("output1", GateType.OUTPUT, 500, 150)

        circuit.add_connection("input1", "and_gate")
        circuit.add_connection("and_gate", "output1")

        with allure.step("验证连接状态"):
            assert len(circuit.connections) == 2
            assert "input1" in circuit.gates["and_gate"].inputs

    @allure.story("连接管理")
    @allure.title("测试连接限制规则")
    def test_connection_restrictions(self):
        """测试连接的各种限制规则"""
        circuit = Circuit()
        circuit.add_gate("input1", GateType.INPUT, 100, 100)
        circuit.add_gate("not1", GateType.NOT, 300, 100)
        circuit.add_gate("and1", GateType.AND, 500, 100)

        with allure.step("测试INPUT门不能作为目标"):
            result = circuit.add_connection("not1", "input1")
            assert result is False

        with allure.step("测试NOT门输入数量限制"):
            circuit.add_gate("input2", GateType.INPUT, 100, 200)
            result1 = circuit.add_connection("input1", "not1")
            result2 = circuit.add_connection("input2", "not1")  # 应该失败
            assert result1 is True
            assert result2 is False

    @allure.story("连接管理")
    @allure.title("测试删除连接")
    def test_remove_connection(self):
        """测试删除连接功能"""
        circuit = Circuit()
        circuit.add_gate("input1", GateType.INPUT, 100, 100)
        circuit.add_gate("and1", GateType.AND, 300, 100)
        circuit.add_connection("input1", "and1")

        with allure.step("删除连接"):
            result = circuit.remove_connection("input1", "and1")
            assert result is True
            assert ("input1", "and1") not in circuit.connections
            assert "input1" not in circuit.gates["and1"].inputs

    # ==================== 逻辑功能测试 ====================

    @allure.story("模拟功能")
    @allure.title("测试AND门真值表")
    def test_and_gate_truth_table(self):
        """测试AND门的完整真值表"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("B", GateType.INPUT, 100, 200)
        circuit.add_gate("AND1", GateType.AND, 300, 150)
        circuit.add_gate("OUT1", GateType.OUTPUT, 500, 150)

        circuit.add_connection("A", "AND1")
        circuit.add_connection("B", "AND1")
        circuit.add_connection("AND1", "OUT1")

        test_cases = [
            ((False, False), False),
            ((False, True), False),
            ((True, False), False),
            ((True, True), True)
        ]

        for (input1, input2), expected in test_cases:
            with allure.step(f"测试输入({input1}, {input2}) -> 期望输出{expected}"):
                # 设置输入
                circuit.gates["A"].output = input1
                circuit.gates["B"].output = input2

                # 运行模拟
                result = circuit.simulate()
                assert result is True

                # 验证输出
                actual = circuit.gates["AND1"].output
                assert actual == expected, f"输入({input1},{input2})期望{expected}但得到{actual}"

    @allure.story("模拟功能")
    @allure.title("测试OR门真值表")
    def test_or_gate_truth_table(self):
        """测试OR门的完整真值表"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("B", GateType.INPUT, 100, 200)
        circuit.add_gate("OR1", GateType.OR, 300, 150)
        circuit.add_gate("OUT1", GateType.OUTPUT, 500, 150)

        circuit.add_connection("A", "OR1")
        circuit.add_connection("B", "OR1")
        circuit.add_connection("OR1", "OUT1")

        test_cases = [
            ((False, False), False),
            ((False, True), True),
            ((True, False), True),
            ((True, True), True)
        ]

        for (input1, input2), expected in test_cases:
            circuit.gates["A"].output = input1
            circuit.gates["B"].output = input2

            result = circuit.simulate()
            assert result is True

            actual = circuit.gates["OR1"].output
            assert actual == expected, f"输入({input1},{input2})期望{expected}但得到{actual}"

    @allure.story("模拟功能")
    @allure.title("测试NOT门功能")
    def test_not_gate_function(self):
        """测试NOT门功能"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("NOT1", GateType.NOT, 300, 100)
        circuit.add_gate("OUT1", GateType.OUTPUT, 500, 100)

        circuit.add_connection("A", "NOT1")
        circuit.add_connection("NOT1", "OUT1")

        test_cases = [
            (False, True),
            (True, False)
        ]

        for input_val, expected in test_cases:
            circuit.gates["A"].output = input_val
            result = circuit.simulate()
            assert result is True
            assert circuit.gates["NOT1"].output == expected

    @allure.story("模拟功能")
    @allure.title("测试XOR门功能")
    def test_xor_gate_function(self):
        """测试XOR门功能"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("B", GateType.INPUT, 100, 200)
        circuit.add_gate("XOR1", GateType.XOR, 300, 150)
        circuit.add_gate("OUT1", GateType.OUTPUT, 500, 150)

        circuit.add_connection("A", "XOR1")
        circuit.add_connection("B", "XOR1")
        circuit.add_connection("XOR1", "OUT1")

        test_cases = [
            ((False, False), False),
            ((False, True), True),
            ((True, False), True),
            ((True, True), False)
        ]

        for (input1, input2), expected in test_cases:
            circuit.gates["A"].output = input1
            circuit.gates["B"].output = input2

            result = circuit.simulate()
            assert result is True

            actual = circuit.gates["XOR1"].output
            assert actual == expected, f"输入({input1},{input2})期望{expected}但得到{actual}"

    # ==================== 拓扑排序测试 ====================

    @allure.story("拓扑排序")
    @allure.title("测试有环电路检测")
    def test_circular_dependency_detection(self):
        """测试检测环形依赖"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.AND, 100, 100)
        circuit.add_gate("B", GateType.AND, 300, 100)
        circuit.add_gate("C", GateType.AND, 500, 100)

        # 创建环: A -> B -> C -> A
        circuit.add_connection("A", "B")
        circuit.add_connection("B", "C")
        circuit.add_connection("C", "A")

        with allure.step("验证模拟检测到环"):
            result = circuit.simulate()
            assert result is False

    @allure.story("拓扑排序")
    @allure.title("测试无环电路正常排序")
    def test_acyclic_circuit_sorting(self):
        """测试无环电路的拓扑排序"""
        circuit = Circuit()
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("B", GateType.INPUT, 100, 200)
        circuit.add_gate("AND1", GateType.AND, 300, 150)
        circuit.add_gate("OUT1", GateType.OUTPUT, 500, 150)

        circuit.add_connection("A", "AND1")
        circuit.add_connection("B", "AND1")
        circuit.add_connection("AND1", "OUT1")

        with allure.step("验证无环电路可以正常模拟"):
            circuit.gates["A"].output = True
            circuit.gates["B"].output = True
            result = circuit.simulate()
            assert result is True
            assert circuit.gates["OUT1"].output is True

    # ==================== 边界情况测试 ====================

    @allure.story("边界情况")
    @allure.title("测试空电路模拟")
    def test_empty_circuit_simulation(self):
        """测试空电路的模拟"""
        circuit = Circuit()
        result = circuit.simulate()
        assert result is True

    @allure.story("边界情况")
    @allure.title("测试只有输入门的电路")
    def test_only_input_circuit(self):
        """测试只有输入门的电路"""
        circuit = Circuit()
        circuit.add_gate("input1", GateType.INPUT, 100, 100)
        circuit.add_gate("input2", GateType.INPUT, 100, 200)

        result = circuit.simulate()
        assert result is True
        assert circuit.gates["input1"].output is False
        assert circuit.gates["input2"].output is False

    @allure.story("边界情况")
    @allure.title("测试INPUT门输出切换")
    def test_input_gate_toggle(self):
        """测试INPUT门输出值切换"""
        circuit = Circuit()
        circuit.add_gate("input1", GateType.INPUT, 100, 100)

        # 测试切换功能
        circuit.gates["input1"].output = True
        assert circuit.gates["input1"].output is True

        circuit.gates["input1"].output = False
        assert circuit.gates["input1"].output is False

    # ==================== 性能测试 ====================

    @allure.story("性能测试")
    @allure.title("测试大规模电路模拟")
    def test_large_circuit_performance(self):
        """测试包含多个门的大型电路"""
        circuit = Circuit()

        with allure.step("创建包含多个门的大型电路"):
            # 添加输入门
            for i in range(5):
                circuit.add_gate(f"input{i}", GateType.INPUT, 100, 100 + i * 50)

            # 添加逻辑门
            for i in range(10):
                circuit.add_gate(f"and{i}", GateType.AND, 300, 100 + i * 30)

            # 添加输出门
            for i in range(5):
                circuit.add_gate(f"output{i}", GateType.OUTPUT, 500, 100 + i * 50)

            # 创建连接
            for i in range(5):
                circuit.add_connection(f"input{i}", f"and{i}")
                circuit.add_connection(f"and{i}", f"output{i}")

        with allure.step("运行模拟并验证性能"):
            start_time = time.time()
            result = circuit.simulate()
            end_time = time.time()

            assert result is True
            assert end_time - start_time < 2.0  # 应该在2秒内完成

    # ==================== 集成测试 ====================

    @allure.story("集成测试")
    @allure.title("测试完整电路设计到模拟流程")
    def test_complete_workflow(self):
        """测试从创建电路到模拟的完整流程"""
        circuit = Circuit()

        with allure.step("步骤1: 创建基本逻辑电路"):
            circuit.add_gate("A", GateType.INPUT, 100, 100)
            circuit.add_gate("B", GateType.INPUT, 100, 200)
            circuit.add_gate("AND1", GateType.AND, 300, 150)
            circuit.add_gate("NOT1", GateType.NOT, 500, 150)
            circuit.add_gate("OUT1", GateType.OUTPUT, 700, 150)

            assert len(circuit.gates) == 5

        with allure.step("步骤2: 建立连接"):
            circuit.add_connection("A", "AND1")
            circuit.add_connection("B", "AND1")
            circuit.add_connection("AND1", "NOT1")
            circuit.add_connection("NOT1", "OUT1")

            assert len(circuit.connections) == 4

        with allure.step("步骤3: 设置输入并模拟"):
            circuit.gates["A"].output = True
            circuit.gates["B"].output = False

            result = circuit.simulate()
            assert result is True

        with allure.step("步骤4: 验证输出结果"):
            and_output = circuit.gates["AND1"].output
            not_output = circuit.gates["NOT1"].output
            out_output = circuit.gates["OUT1"].output

            assert and_output is False  # True AND False = False
            assert not_output is True  # NOT False = True
            assert out_output is True  # 输出应该为True

    @allure.story("集成测试")
    @allure.title("测试复杂组合电路")
    def test_complex_combination_circuit(self):
        """测试复杂的组合逻辑电路"""
        circuit = Circuit()

        # 创建电路: (A AND B) OR (NOT C)
        circuit.add_gate("A", GateType.INPUT, 100, 100)
        circuit.add_gate("B", GateType.INPUT, 100, 200)
        circuit.add_gate("C", GateType.INPUT, 100, 300)
        circuit.add_gate("AND1", GateType.AND, 300, 150)
        circuit.add_gate("NOT1", GateType.NOT, 300, 250)
        circuit.add_gate("OR1", GateType.OR, 500, 200)
        circuit.add_gate("OUT1", GateType.OUTPUT, 700, 200)

        # 建立连接
        circuit.add_connection("A", "AND1")
        circuit.add_connection("B", "AND1")
        circuit.add_connection("C", "NOT1")
        circuit.add_connection("AND1", "OR1")
        circuit.add_connection("NOT1", "OR1")
        circuit.add_connection("OR1", "OUT1")

        # 测试用例
        test_cases = [
            ((True, True, False), True),  # (T AND T) OR (NOT F) = T OR T = T
            ((True, False, True), False),  # (T AND F) OR (NOT T) = F OR F = F
            ((False, True, False), True),  # (F AND T) OR (NOT F) = F OR T = T
        ]

        for (a, b, c), expected in test_cases:
            circuit.gates["A"].output = a
            circuit.gates["B"].output = b
            circuit.gates["C"].output = c

            result = circuit.simulate()
            assert result is True
            assert circuit.gates["OUT1"].output == expected


if __name__ == "__main__":
    # 可以直接运行这个文件进行测试
    pytest.main([__file__, "-v"])

    print("测试完成！要查看Allure报告，请运行：")
    print("allure generate ./allure_results -o ./allure-report --clean")
    print("allure open ./allure-report")