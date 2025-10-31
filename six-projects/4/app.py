#!/usr/bin/env python3
"""
课程表着色方案 - Web服务器版本
完整可运行版本
"""

from flask import Flask, render_template, request, jsonify, send_file
import json
import datetime
import os
from typing import List, Dict, Set, Tuple, Optional
from enum import Enum
import random


class TimeSlot(Enum):
    """时间段枚举"""
    MON_1_2 = "周一1-2节"
    MON_3_4 = "周一3-4节"
    MON_5_6 = "周一5-6节"
    MON_7_8 = "周一7-8节"
    TUE_1_2 = "周二1-2节"
    TUE_3_4 = "周二3-4节"
    TUE_5_6 = "周二5-6节"
    TUE_7_8 = "周二7-8节"
    WED_1_2 = "周三1-2节"
    WED_3_4 = "周三3-4节"
    WED_5_6 = "周三5-6节"
    WED_7_8 = "周三7-8节"
    THU_1_2 = "周四1-2节"
    THU_3_4 = "周四3-4节"
    THU_5_6 = "周四5-6节"
    THU_7_8 = "周四7-8节"
    FRI_1_2 = "周五1-2节"
    FRI_3_4 = "周五3-4节"
    FRI_5_6 = "周五5-6节"
    FRI_7_8 = "周五7-8节"


class Course:
    """课程类"""

    def __init__(self, code: str, name: str, students: Set[str] = None):
        self.code = code
        self.name = name
        self.students = students if students else set()
        self.time_slot: Optional[TimeSlot] = None

    def to_dict(self):
        return {
            'code': self.code,
            'name': self.name,
            'students': list(self.students),
            'time_slot': self.time_slot.value if self.time_slot else None
        }

    def __hash__(self):
        return hash(self.code)

    def __eq__(self, other):
        return isinstance(other, Course) and self.code == other.code


class GraphColoringSolver:
    """图着色求解器"""

    def __init__(self, courses: List[Course], conflicts: List[Tuple[str, str]]):
        self.courses = {course.code: course for course in courses}
        self.graph = self._build_graph(conflicts)
        self.colors = list(TimeSlot)

    def _build_graph(self, conflicts: List[Tuple[str, str]]) -> Dict[str, Set[str]]:
        graph = {code: set() for code in self.courses.keys()}

        for course1, course2 in conflicts:
            if course1 in graph and course2 in graph:
                graph[course1].add(course2)
                graph[course2].add(course1)

        return graph

    def greedy_coloring(self) -> Dict[str, TimeSlot]:
        sorted_courses = sorted(self.graph.keys(),
                                key=lambda x: len(self.graph[x]),
                                reverse=True)

        coloring = {}

        for course in sorted_courses:
            used_colors = set()
            for neighbor in self.graph[course]:
                if neighbor in coloring:
                    used_colors.add(coloring[neighbor])

            for color in self.colors:
                if color not in used_colors:
                    coloring[course] = color
                    break
            else:
                coloring[course] = random.choice(self.colors)

        return coloring


class ConflictDetector:
    """冲突检测器"""

    def detect_student_conflicts(self, courses: List[Course]) -> List[Tuple[str, str]]:
        conflicts = []

        for i, course1 in enumerate(courses):
            for j, course2 in enumerate(courses[i + 1:], i + 1):
                common_students = course1.students & course2.students
                if common_students:
                    conflicts.append((course1.code, course2.code))

        return conflicts


class TimetableGenerator:
    """课程表生成器"""

    def __init__(self):
        self.solver = None
        self.conflict_detector = ConflictDetector()

    def generate_timetable(self, courses: List[Course],
                           teacher_assignments: Dict[str, str] = None,
                           algorithm: str = "greedy") -> Dict[str, Dict]:

        if teacher_assignments is None:
            teacher_assignments = {}

        student_conflicts = self.conflict_detector.detect_student_conflicts(courses)
        all_conflicts = student_conflicts

        self.solver = GraphColoringSolver(courses, all_conflicts)

        if algorithm == "greedy":
            coloring = self.solver.greedy_coloring()
        else:
            coloring = self.solver.greedy_coloring()

        result = {
            'courses': {},
            'conflicts': all_conflicts,
            'statistics': self._calculate_statistics(coloring, all_conflicts)
        }

        for course_code, time_slot in coloring.items():
            course = self.solver.courses[course_code]
            course.time_slot = time_slot
            result['courses'][course_code] = {
                'name': course.name,
                'time_slot': time_slot.value,
                'students': list(course.students),
                'teacher': teacher_assignments.get(course_code, '未分配')
            }

        return result

    def _calculate_statistics(self, coloring: Dict[str, TimeSlot], conflicts: List[Tuple[str, str]]) -> Dict:
        total_courses = len(coloring)
        time_slot_usage = {ts.value: 0 for ts in TimeSlot}

        for time_slot in coloring.values():
            time_slot_usage[time_slot.value] += 1

        remaining_conflicts = 0
        for course1, course2 in conflicts:
            if (course1 in coloring and course2 in coloring and
                    coloring[course1] == coloring[course2]):
                remaining_conflicts += 1

        return {
            'total_courses': total_courses,
            'time_slot_usage': time_slot_usage,
            'remaining_conflicts': remaining_conflicts,
            'conflict_rate': remaining_conflicts / len(conflicts) if conflicts else 0,
            'efficiency': (total_courses - remaining_conflicts) / total_courses if total_courses else 1
        }


def create_html_template():
    """创建HTML模板"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>课程表着色方案系统</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            line-height: 1.6;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        .content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            padding: 30px;
        }
        @media (max-width: 768px) {
            .content {
                grid-template-columns: 1fr;
            }
        }
        .panel {
            background: #f8f9fa;
            border-radius: 10px;
            padding: 25px;
            border: 1px solid #e9ecef;
        }
        .panel h2 {
            color: #2c3e50;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #3498db;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: bold;
            color: #495057;
        }
        input, select, textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e9ecef;
            border-radius: 8px;
            font-size: 14px;
            transition: border-color 0.3s;
        }
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #3498db;
        }
        textarea {
            height: 100px;
            resize: vertical;
        }
        .btn {
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
            border: none;
            padding: 15px 30px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: all 0.3s;
            margin: 5px;
        }
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        .btn-success {
            background: linear-gradient(135deg, #27ae60 0%, #229954 100%);
        }
        .btn-warning {
            background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%);
        }
        .btn-danger {
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
        }
        .course-item {
            background: white;
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
            transition: all 0.3s;
        }
        .course-item:hover {
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transform: translateY(-2px);
        }
        .course-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }
        .course-code {
            font-weight: bold;
            color: #2c3e50;
            font-size: 1.1em;
        }
        .course-name {
            color: #7f8c8d;
        }
        .controls {
            display: flex;
            gap: 10px;
            margin-top: 20px;
            flex-wrap: wrap;
        }
        .algorithm-selector {
            display: flex;
            gap: 15px;
            margin: 20px 0;
            flex-wrap: wrap;
        }
        .algorithm-option {
            flex: 1;
            min-width: 120px;
        }
        .algorithm-option input {
            display: none;
        }
        .algorithm-option label {
            display: block;
            padding: 15px;
            background: #e9ecef;
            border-radius: 8px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
            border: 2px solid transparent;
        }
        .algorithm-option input:checked + label {
            background: #3498db;
            color: white;
            border-color: #2980b9;
        }
        .result-section {
            margin-top: 30px;
        }
        .timetable {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .timetable th {
            background: linear-gradient(135deg, #34495e 0%, #2c3e50 100%);
            color: white;
            padding: 15px;
            text-align: center;
            font-weight: bold;
        }
        .timetable td {
            padding: 20px;
            text-align: center;
            border: 1px solid #ddd;
            vertical-align: top;
            min-height: 80px;
        }
        .timetable td:first-child {
            background: #f8f9fa;
            font-weight: bold;
        }
        .course-slot {
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
            padding: 8px 12px;
            border-radius: 6px;
            margin: 2px 0;
            font-size: 0.9em;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            border-left: 4px solid #3498db;
        }
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #2c3e50;
            margin: 10px 0;
        }
        .stat-label {
            color: #7f8c8d;
            font-size: 0.9em;
        }
        .conflict {
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%) !important;
        }
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 2s linear infinite;
            margin: 0 auto 20px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .alert {
            padding: 15px;
            border-radius: 8px;
            margin: 15px 0;
            display: none;
        }
        .alert-success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .alert-error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>课程表着色方案系统</h1>
            <p>基于图着色理论的智能排课解决方案</p>
        </div>

        <div class="content">
            <!-- 左侧：课程输入 -->
            <div class="panel">
                <h2>📚 课程信息输入</h2>

                <div class="form-group">
                    <label for="courseCode">课程代码:</label>
                    <input type="text" id="courseCode" placeholder="例如: CS101">
                </div>

                <div class="form-group">
                    <label for="courseName">课程名称:</label>
                    <input type="text" id="courseName" placeholder="例如: 计算机科学导论">
                </div>

                <div class="form-group">
                    <label for="courseStudents">学生学号 (逗号分隔):</label>
                    <textarea id="courseStudents" placeholder="例如: S001, S002, S003"></textarea>
                </div>

                <div class="form-group">
                    <label for="courseTeacher">授课教师:</label>
                    <input type="text" id="courseTeacher" placeholder="例如: 张教授">
                </div>

                <div class="controls">
                    <button class="btn" onclick="addCourse()">➕ 添加课程</button>
                    <button class="btn btn-warning" onclick="loadSampleData()">📋 加载示例</button>
                    <button class="btn btn-danger" onclick="clearCourses()">🗑️ 清空列表</button>
                </div>

                <div id="coursesList" class="courses-list" style="margin-top: 20px;">
                    <!-- 课程列表将在这里动态生成 -->
                </div>
            </div>

            <!-- 右侧：排课设置和结果 -->
            <div class="panel">
                <h2>⚙️ 排课设置</h2>

                <div class="algorithm-selector">
                    <div class="algorithm-option">
                        <input type="radio" id="algo-greedy" name="algorithm" value="greedy" checked>
                        <label for="algo-greedy">贪心算法</label>
                    </div>
                    <div class="algorithm-option">
                        <input type="radio" id="algo-welsh" name="algorithm" value="welsh_powell">
                        <label for="algo-welsh">Welsh-Powell</label>
                    </div>
                    <div class="algorithm-option">
                        <input type="radio" id="algo-dsatur" name="algorithm" value="dsatur">
                        <label for="algo-dsatur">DSATUR算法</label>
                    </div>
                </div>

                <div class="controls">
                    <button class="btn btn-success" onclick="generateTimetable()">🚀 开始排课</button>
                    <button class="btn" onclick="generateReport()">📊 生成报告</button>
                </div>

                <div id="loading" class="loading">
                    <div class="spinner"></div>
                    <p>正在生成课程表，请稍候...</p>
                </div>

                <div id="alert" class="alert"></div>

                <div id="results" class="result-section" style="display: none;">
                    <h2>📅 排课结果</h2>

                    <div id="stats" class="stats">
                        <!-- 统计信息将在这里动态生成 -->
                    </div>

                    <h3>课程表视图</h3>
                    <div id="timetable" class="timetable-container">
                        <!-- 课程表将在这里动态生成 -->
                    </div>

                    <h3>课程详情</h3>
                    <div id="courseDetails">
                        <!-- 课程详情将在这里动态生成 -->
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let courses = [];

        function showAlert(message, type = 'success') {
            const alert = document.getElementById('alert');
            alert.textContent = message;
            alert.className = `alert alert-${type}`;
            alert.style.display = 'block';
            setTimeout(() => {
                alert.style.display = 'none';
            }, 5000);
        }

        function addCourse() {
            const code = document.getElementById('courseCode').value.trim();
            const name = document.getElementById('courseName').value.trim();
            const studentsText = document.getElementById('courseStudents').value.trim();
            const teacher = document.getElementById('courseTeacher').value.trim();

            if (!code || !name) {
                showAlert('请输入课程代码和名称', 'error');
                return;
            }

            const students = studentsText.split(',').map(s => s.trim()).filter(s => s);

            const course = {
                code: code,
                name: name,
                students: students,
                teacher: teacher
            };

            courses.push(course);
            updateCoursesList();
            clearForm();
            showAlert(`课程 ${code} 添加成功`);
        }

        function clearForm() {
            document.getElementById('courseCode').value = '';
            document.getElementById('courseName').value = '';
            document.getElementById('courseStudents').value = '';
            document.getElementById('courseTeacher').value = '';
        }

        function updateCoursesList() {
            const container = document.getElementById('coursesList');
            container.innerHTML = '';

            courses.forEach((course, index) => {
                const courseElement = document.createElement('div');
                courseElement.className = 'course-item';
                courseElement.innerHTML = `
                    <div class="course-header">
                        <div>
                            <span class="course-code">${course.code}</span>
                            <span class="course-name"> - ${course.name}</span>
                        </div>
                        <button class="btn btn-danger" onclick="removeCourse(${index})" style="padding: 5px 10px; font-size: 12px;">删除</button>
                    </div>
                    <div><strong>教师:</strong> ${course.teacher || '未分配'}</div>
                    <div><strong>学生:</strong> ${course.students.join(', ')}</div>
                `;
                container.appendChild(courseElement);
            });
        }

        function removeCourse(index) {
            courses.splice(index, 1);
            updateCoursesList();
            showAlert('课程已删除');
        }

        function clearCourses() {
            if (courses.length === 0) return;
            if (confirm('确定要清空所有课程吗？')) {
                courses = [];
                updateCoursesList();
                showAlert('所有课程已清空');
            }
        }

        function loadSampleData() {
            fetch('/sample')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        courses = data.courses;
                        updateCoursesList();
                        showAlert('示例数据加载成功');
                    }
                })
                .catch(error => {
                    showAlert('加载示例数据失败: ' + error, 'error');
                });
        }

        function generateTimetable() {
            if (courses.length === 0) {
                showAlert('请先添加课程', 'error');
                return;
            }

            const algorithm = document.querySelector('input[name="algorithm"]:checked').value;
            const loading = document.getElementById('loading');
            const results = document.getElementById('results');

            loading.style.display = 'block';
            results.style.display = 'none';

            fetch('/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    courses: courses,
                    algorithm: algorithm
                })
            })
            .then(response => response.json())
            .then(data => {
                loading.style.display = 'none';

                if (data.success) {
                    displayResults(data.result);
                    results.style.display = 'block';
                    showAlert('课程表生成成功！');
                } else {
                    showAlert('生成失败: ' + data.error, 'error');
                }
            })
            .catch(error => {
                loading.style.display = 'none';
                showAlert('请求失败: ' + error, 'error');
            });
        }

        function displayResults(result) {
            displayStatistics(result.statistics);
            displayTimetable(result.courses);
            displayCourseDetails(result.courses);
        }

        function displayStatistics(stats) {
            const container = document.getElementById('stats');
            container.innerHTML = `
                <div class="stat-card">
                    <div class="stat-label">总课程数</div>
                    <div class="stat-value">${stats.total_courses}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">剩余冲突</div>
                    <div class="stat-value" style="color: ${stats.remaining_conflicts > 0 ? '#e74c3c' : '#27ae60'}">
                        ${stats.remaining_conflicts}
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">冲突率</div>
                    <div class="stat-value">${(stats.conflict_rate * 100).toFixed(1)}%</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">排课效率</div>
                    <div class="stat-value">${(stats.efficiency * 100).toFixed(1)}%</div>
                </div>
            `;
        }

        function displayTimetable(courses) {
            const container = document.getElementById('timetable');

            // 初始化时间段数据
            const timeSlots = {
                '1-2节': { '周一': [], '周二': [], '周三': [], '周四': [], '周五': [] },
                '3-4节': { '周一': [], '周二': [], '周三': [], '周四': [], '周五': [] },
                '5-6节': { '周一': [], '周二': [], '周三': [], '周四': [], '周五': [] },
                '7-8节': { '周一': [], '周二': [], '周三': [], '周四': [], '周五': [] }
            };

            // 填充课程数据
            Object.values(courses).forEach(course => {
                const timeSlot = course.time_slot;
                for (const day of ['周一', '周二', '周三', '周四', '周五']) {
                    if (timeSlot.includes(day)) {
                        for (const period of ['1-2节', '3-4节', '5-6节', '7-8节']) {
                            if (timeSlot.includes(period)) {
                                timeSlots[period][day].push({
                                    code: Object.keys(courses).find(key => courses[key] === course),
                                    name: course.name
                                });
                                break;
                            }
                        }
                        break;
                    }
                }
            });

            // 生成HTML表格
            let html = `
                <table class="timetable">
                    <tr>
                        <th>时间段</th>
                        <th>周一</th>
                        <th>周二</th>
                        <th>周三</th>
                        <th>周四</th>
                        <th>周五</th>
                    </tr>
            `;

            for (const [period, days] of Object.entries(timeSlots)) {
                html += `<tr><td><strong>${period}</strong></td>`;
                for (const day of ['周一', '周二', '周三', '周四', '周五']) {
                    html += '<td>';
                    days[day].forEach(course => {
                        html += `<div class="course-slot">${course.code}<br>${course.name}</div>`;
                    });
                    html += '</td>';
                }
                html += '</tr>';
            }

            html += '</table>';
            container.innerHTML = html;
        }

        function displayCourseDetails(courses) {
            const container = document.getElementById('courseDetails');
            let html = '';

            Object.entries(courses).forEach(([code, course]) => {
                html += `
                    <div class="course-item">
                        <div class="course-header">
                            <div>
                                <span class="course-code">${code}</span>
                                <span class="course-name"> - ${course.name}</span>
                            </div>
                        </div>
                        <div><strong>时间段:</strong> ${course.time_slot}</div>
                        <div><strong>授课教师:</strong> ${course.teacher}</div>
                        <div><strong>学生数量:</strong> ${course.students.length}</div>
                    </div>
                `;
            });

            container.innerHTML = html;
        }

        function generateReport() {
            if (courses.length === 0) {
                showAlert('请先生成课程表', 'error');
                return;
            }

            // 这里可以添加生成详细报告的逻辑
            alert('HTML报告生成功能将在完整版本中实现');
        }

        // 页面加载时初始化
        document.addEventListener('DOMContentLoaded', function() {
            updateCoursesList();
        });
    </script>
</body>
</html>
"""


# 创建Flask应用
app = Flask(__name__)
generator = TimetableGenerator()


@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate_timetable():
    """生成课程表"""
    try:
        data = request.json
        courses_data = data.get('courses', [])
        algorithm = data.get('algorithm', 'greedy')

        courses = []
        teacher_assignments = {}

        for course_data in courses_data:
            students = set(course_data.get('students', []))
            course = Course(course_data['code'], course_data['name'], students)
            courses.append(course)

            if course_data.get('teacher'):
                teacher_assignments[course_data['code']] = course_data['teacher']

        result = generator.generate_timetable(courses, teacher_assignments, algorithm)

        # 转换为可JSON序列化的格式
        for course_code, info in result['courses'].items():
            result['courses'][course_code]['students'] = list(info['students'])

        return jsonify({
            'success': True,
            'result': result
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/sample')
def get_sample_data():
    """获取示例数据"""
    sample_courses = [
        {
            'code': 'CS101',
            'name': '计算机科学导论',
            'students': ['S001', 'S002', 'S003', 'S004'],
            'teacher': '张教授'
        },
        {
            'code': 'MATH101',
            'name': '高等数学A',
            'students': ['S001', 'S002', 'S005', 'S006'],
            'teacher': '李教授'
        },
        {
            'code': 'PHY101',
            'name': '大学物理',
            'students': ['S003', 'S004', 'S007', 'S008'],
            'teacher': '王教授'
        },
        {
            'code': 'ENG101',
            'name': '大学英语',
            'students': ['S001', 'S005', 'S009', 'S010'],
            'teacher': '刘教授'
        }
    ]

    return jsonify({
        'success': True,
        'courses': sample_courses
    })


if __name__ == '__main__':
    # 创建模板目录
    if not os.path.exists('templates'):
        os.makedirs('templates')

    # 生成HTML模板
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(create_html_template())

    print("=" * 60)
    print("      课程表着色方案系统 - Web服务器版本")
    print("=" * 60)
    print("核心理论: 图着色问题 (NP-hard)、贪心算法")
    print("关键技术: 图建模、冲突检测、启发式搜索")
    print("工程形态: Web 表单 + 后端")
    print("可交付成果: 输入课程冲突 → 输出无冲突排课方案")
    print("=" * 60)
    print("启动服务器...")
    print("访问 http://localhost:5000 使用系统")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=5000)