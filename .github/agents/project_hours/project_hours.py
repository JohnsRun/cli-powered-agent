"""Check project and leave hours in a monthly workbook."""

import argparse
import calendar
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


ROOT = Path(__file__).resolve().parent
DEFAULT_DIRECTORY = ROOT / "data" / "templates" / "exp1"
FILENAME = re.compile(r"项目工时统计-([0-9]{4})年([0-9]{1,2})月\.xlsx")
REQUIRED = ("工号", "名字", "项目", "计时", "类型")
ALLOWED_PROJECTS = {"蜜雪冰城", "肯德基", "麦当劳"}


@dataclass
class Finding:
    employee_id: str
    name: str
    rule: str
    detail: str


@dataclass
class Person:
    names: set[str] = field(default_factory=set)
    projects: dict[str, list[str]] = field(default_factory=dict)
    work: Decimal = Decimal(0)
    leave: Decimal = Decimal(0)
    incomplete_hours: bool = False


@dataclass
class Report:
    year: int
    month: int
    workdays: int
    violations: list[Finding] = field(default_factory=list)
    issues: list[Finding] = field(default_factory=list)


def filename_month(path):
    match = FILENAME.fullmatch(path.name)
    if not match:
        raise ValueError("文件名必须为 项目工时统计-YYYY年M月.xlsx。")
    year, month = map(int, match.groups())
    if not 1 <= year <= 9999 or not 1 <= month <= 12:
        raise ValueError("文件名中的年份或月份无效。")
    return year, month


def select_source(source=None, directory=DEFAULT_DIRECTORY):
    if source is not None:
        path = Path(source)
        filename_month(path)
        if not path.is_file():
            raise ValueError(f"文件不存在或不是文件：{path}")
        return path
    candidates = sorted(path for path in directory.iterdir()
                        if path.is_file() and FILENAME.fullmatch(path.name))
    if not candidates:
        raise ValueError(f"未找到符合命名规则的文件：{directory}")
    if len(candidates) > 1:
        raise ValueError("找到多个候选文件，请指定一个：\n" +
                         "\n".join(str(path) for path in candidates))
    filename_month(candidates[0])
    return candidates[0]


def workday_count(year, month):
    weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
    return sum(day != 0 for week in weeks for day in week[:5])


def text(cell):
    if cell.data_type == "f" or cell.value is None:
        return None
    if isinstance(cell.value, str):
        return cell.value.strip() or None
    return None


def employee_id(cell):
    if cell.data_type == "f" or isinstance(cell.value, bool):
        return None
    value = cell.value
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, int):
        return str(value) if value >= 0 else None
    if isinstance(value, float) and value.is_integer() and value >= 0:
        return str(int(value))
    return None


def hours(cell):
    value = cell.value
    if cell.data_type == "f" or value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (str, int, float, Decimal)):
        return None
    try:
        result = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    return result if result.is_finite() and result >= 0 else None


def inspect_workbook(source):
    source = Path(source)
    year, month = filename_month(source)
    report = Report(year, month, workday_count(year, month))
    people = {}
    workbook = load_workbook(source, read_only=True, data_only=False)
    try:
        for sheet in workbook:
            rows = sheet.iter_rows()
            header = next(rows, ())
            names = [text(cell) for cell in header]
            bad_headers = [name for name in REQUIRED if names.count(name) != 1]
            if bad_headers:
                report.issues.append(Finding("未知", "未知", "数据质量",
                    f"{sheet.title}：必需列缺失或重复：{', '.join(bad_headers)}；该工作表无法检查。"))
                continue
            columns = {name: names.index(name) for name in REQUIRED}
            for row_number, row in enumerate(rows, start=2):
                if all(cell.value is None for cell in row):
                    continue
                cells = {name: row[index] for name, index in columns.items()}
                location = f"{sheet.title}!{row_number}"
                ident = employee_id(cells["工号"])
                name = text(cells["名字"])
                project = text(cells["项目"])
                kind = text(cells["类型"])
                amount = hours(cells["计时"])
                display_id, display_name = ident or "未知", name or "未知"

                def issue(detail):
                    report.issues.append(Finding(display_id, display_name, "数据质量",
                                                 f"{location}：{detail}"))

                if ident is None:
                    issue("工号缺失、无效或为公式；该行无法归入人员，相关人员的汇总无法完全判断。")
                if name is None:
                    issue("名字缺失、无效或为公式。")
                if project is None:
                    issue("项目缺失、无效或为公式；该行的团队及项目分配无法判断。")
                elif project not in ALLOWED_PROJECTS:
                    report.violations.append(Finding(display_id, display_name, "团队名称",
                        f"{location}：项目“{project}”不在允许的团队名称中。"))
                if kind not in ("上班", "休假"):
                    issue("类型缺失、无效或为公式；无法判断工时类别。")
                if amount is None:
                    issue("计时缺失、无效、为负数或为公式；无法计算该行工时。")

                if ident is None:
                    continue
                person = people.setdefault(ident, Person())
                if name:
                    person.names.add(name)
                if project:
                    person.projects.setdefault(project, []).append(location)
                if kind not in ("上班", "休假") or amount is None:
                    person.incomplete_hours = True
                elif kind == "上班":
                    person.work += amount
                else:
                    person.leave += amount
    finally:
        workbook.close()

    limit = report.workdays * 22
    for ident, person in people.items():
        name = " / ".join(sorted(person.names)) or "未知"
        if len(person.names) > 1:
            report.issues.append(Finding(ident, name, "数据质量",
                                         "同一工号对应多个名字，请确认人员身份。"))
        if len(person.projects) > 1:
            details = "；".join(f"{project}（{', '.join(locations)}）"
                               for project, locations in sorted(person.projects.items()))
            report.violations.append(Finding(ident, name, "项目分配", f"参与多个项目：{details}。"))
        total = person.work + person.leave
        if total > limit:
            suffix = "；部分工时无法计算，以上为已知工时" if person.incomplete_hours else ""
            report.violations.append(Finding(ident, name, "工时上限",
                f"上班 {person.work} + 休假 {person.leave} = {total}，超过 "
                f"{report.workdays} 个工作日 × 22 = {limit}{suffix}。"))
        if person.incomplete_hours:
            report.issues.append(Finding(ident, name, "工时上限",
                                         "部分工时无法计算，工时总数无法完整判断。"))
    return report


def print_report(report):
    print(f"月份：{report.year}年{report.month}月；工作日：{report.workdays}；"
          f"工时上限：{report.workdays * 22}（仅计算周一至周五）")
    print(f"违规记录：{len(report.violations)}")
    for finding in report.violations:
        print(f"- 姓名：{finding.name}；工号：{finding.employee_id}；"
              f"规则：{finding.rule}；原因：{finding.detail}")
    print(f"数据质量问题：{len(report.issues)}")
    for finding in report.issues:
        print(f"- 姓名：{finding.name}；工号：{finding.employee_id}；"
              f"规则：{finding.rule}；原因：{finding.detail}")
    if report.issues:
        print("存在数据质量问题，无法确认所有记录均已完整检查。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查月度项目和请假工时。")
    parser.add_argument("source", nargs="?", help="项目工时统计-YYYY年M月.xlsx 的路径")
    args = parser.parse_args(argv)
    try:
        source = select_source(args.source)
        report = inspect_workbook(source)
    except (OSError, ValueError, KeyError, BadZipFile, InvalidFileException, ParseError, EOFError) as exc:
        print(f"检查失败：{exc}", file=sys.stderr)
        return 1
    print(f"文件：{source}")
    print_report(report)
    return 2 if report.issues else 0


if __name__ == "__main__":
    sys.exit(main())
