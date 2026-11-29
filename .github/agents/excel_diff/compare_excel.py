"""Compare Excel worksheets by Change ID and write a color-coded report."""

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException


KEY_COLUMN = "Change ID"
REPORT_HEADERS = (
    "Change Type",
    "Change ID",
    "Column",
    "Before Sheet",
    "Before Cell",
    "Before Value",
    "After Sheet",
    "After Cell",
    "After Value",
)
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
RED_FILL = PatternFill("solid", fgColor="F4CCCC")
GREEN_FILL = PatternFill("solid", fgColor="D9EAD3")
MODIFIED_FILL = PatternFill("solid", fgColor="FCE5CD")


@dataclass(frozen=True)
class Record:
    key: str
    sheet: str
    row: int
    values: dict[str, Any]
    cells: dict[str, str]


@dataclass(frozen=True)
class Difference:
    change_type: str
    change_id: str
    column: str
    before_sheet: str | None
    before_cell: str | None
    before_value: Any
    after_sheet: str | None
    after_cell: str | None
    after_value: Any


@dataclass
class Comparison:
    differences: list[Difference] = field(default_factory=list)
    added_ids: set[str] = field(default_factory=set)
    deleted_ids: set[str] = field(default_factory=set)
    modified_ids: set[str] = field(default_factory=set)
    modified_cell_count: int = 0
    worksheet_moves: int = 0


def _key_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _same_value(before: Any, after: Any) -> bool:
    if isinstance(before, bool) or isinstance(after, bool):
        return type(before) is type(after) and before == after
    return before == after


def read_records(path: Path) -> dict[str, Record]:
    """Read all worksheets with a Change ID header, independent of tab order."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"Input file does not exist: {path}")
    if path.suffix.casefold() != ".xlsx":
        raise ValueError(f"Input must be an .xlsx file: {path}")

    workbook = load_workbook(path, read_only=True, data_only=False)
    records: dict[str, Record] = {}
    data_sheets = 0
    try:
        for worksheet in workbook.worksheets:
            header_cells = next(
                worksheet.iter_rows(min_row=1, max_row=1), ()
            )
            headers = [
                str(cell.value).strip() if cell.value is not None else ""
                for cell in header_cells
            ]
            if KEY_COLUMN not in headers:
                continue
            data_sheets += 1
            if any(not name for name in headers):
                raise ValueError(f"{worksheet.title}: blank column header.")
            if len(headers) != len(set(headers)):
                raise ValueError(f"{worksheet.title}: duplicate column headers.")
            if headers.count(KEY_COLUMN) != 1:
                raise ValueError(f"{worksheet.title}: duplicate {KEY_COLUMN} headers.")
            key_index = headers.index(KEY_COLUMN)

            for row_number, row in enumerate(
                worksheet.iter_rows(min_row=2), start=2
            ):
                if all(cell.value is None for cell in row):
                    continue
                key_cell = row[key_index]
                key_address = f"{get_column_letter(key_index + 1)}{row_number}"
                if key_cell.data_type == "f":
                    raise ValueError(
                        f"{worksheet.title}!{key_address}: "
                        f"{KEY_COLUMN} cannot be a formula."
                    )
                key = _key_text(key_cell.value) if key_cell.value is not None else ""
                if not key:
                    raise ValueError(
                        f"{worksheet.title}!{key_address}: "
                        f"{KEY_COLUMN} is missing."
                    )
                if key in records:
                    previous = records[key]
                    raise ValueError(
                        f"Duplicate {KEY_COLUMN} {key!r} in "
                        f"{previous.sheet}!{previous.cells[KEY_COLUMN]} and "
                        f"{worksheet.title}!{key_address}."
                    )
                values = {
                    name: row[index].value
                    for index, name in enumerate(headers)
                }
                cells = {
                    name: f"{get_column_letter(index + 1)}{row_number}"
                    for index, name in enumerate(headers)
                }
                records[key] = Record(
                    key=key,
                    sheet=worksheet.title,
                    row=row_number,
                    values=values,
                    cells=cells,
                )
    finally:
        workbook.close()

    if data_sheets == 0:
        raise ValueError(f"No worksheet with a {KEY_COLUMN} header was found: {path}")
    return records


def _difference(
    change_type: str,
    key: str,
    column: str,
    before: Record | None,
    after: Record | None,
) -> Difference:
    if column == "Worksheet":
        before_value = before.sheet if before else None
        after_value = after.sheet if after else None
        before_cell = before.cells.get(KEY_COLUMN) if before else None
        after_cell = after.cells.get(KEY_COLUMN) if after else None
    else:
        before_value = before.values.get(column) if before else None
        after_value = after.values.get(column) if after else None
        before_cell = before.cells.get(column) if before else None
        after_cell = after.cells.get(column) if after else None
    return Difference(
        change_type=change_type,
        change_id=key,
        column=column,
        before_sheet=before.sheet if before else None,
        before_cell=before_cell,
        before_value=before_value,
        after_sheet=after.sheet if after else None,
        after_cell=after_cell,
        after_value=after_value,
    )


def compare_records(
    before_records: dict[str, Record],
    after_records: dict[str, Record],
) -> Comparison:
    """Compare records by key, including records that move between worksheets."""
    result = Comparison()
    before_keys = set(before_records)
    after_keys = set(after_records)
    result.added_ids = after_keys - before_keys
    result.deleted_ids = before_keys - after_keys

    for key in sorted(result.added_ids):
        record = after_records[key]
        result.differences.extend(
            _difference("Added", key, column, None, record)
            for column in record.values
        )

    for key in sorted(result.deleted_ids):
        record = before_records[key]
        result.differences.extend(
            _difference("Deleted", key, column, record, None)
            for column in record.values
        )

    for key in sorted(before_keys & after_keys):
        before = before_records[key]
        after = after_records[key]
        columns = list(dict.fromkeys((*before.values, *after.values)))
        for column in columns:
            before_has_column = column in before.values
            after_has_column = column in after.values
            if (before_has_column != after_has_column
                    or not _same_value(before.values.get(column), after.values.get(column))):
                result.differences.append(
                    _difference("Modified", key, column, before, after)
                )
                result.modified_ids.add(key)
                result.modified_cell_count += 1
        if before.sheet != after.sheet:
            result.differences.append(
                _difference("Modified", key, "Worksheet", before, after)
            )
            result.modified_ids.add(key)
            result.worksheet_moves += 1
    return result


def _format_sheet(worksheet) -> None:
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    worksheet.row_dimensions[1].height = 24
    worksheet.freeze_panes = "A2"
    for column in worksheet.columns:
        width = max(
            len(str(cell.value or "")) if cell.value is not None else 0
            for cell in column
        )
        worksheet.column_dimensions[column[0].column_letter].width = min(
            max(width + 2, 12), 48
        )


def _add_table(worksheet, name: str) -> None:
    if worksheet.max_row < 2:
        return
    table = Table(displayName=name, ref=worksheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    worksheet.add_table(table)


def write_report(
    output_path: Path,
    before_path: Path,
    after_path: Path,
    comparison: Comparison,
) -> Path:
    """Write a summary and cell-level report; red is old, green is new."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    summary.append(("Metric", "Value"))
    summary_rows = (
        ("Before workbook", str(before_path)),
        ("After workbook", str(after_path)),
        ("Added records", len(comparison.added_ids)),
        ("Deleted records", len(comparison.deleted_ids)),
        ("Modified records", len(comparison.modified_ids)),
        ("Modified cells", comparison.modified_cell_count),
        ("Worksheet moves", comparison.worksheet_moves),
        ("Difference entries", len(comparison.differences)),
        ("Matching rule", f"Match globally by {KEY_COLUMN}; worksheet order is ignored."),
    )
    for row in summary_rows:
        summary.append(row)
    _format_sheet(summary)
    _add_table(summary, "ComparisonSummary")

    details = workbook.create_sheet("Difference Report")
    details.append(REPORT_HEADERS)
    for difference in comparison.differences:
        details.append((
            difference.change_type,
            difference.change_id,
            difference.column,
            difference.before_sheet,
            difference.before_cell,
            difference.before_value,
            difference.after_sheet,
            difference.after_cell,
            difference.after_value,
        ))
        row_number = details.max_row
        if difference.change_type == "Added":
            details.cell(row_number, 1).fill = GREEN_FILL
            details.cell(row_number, 9).fill = GREEN_FILL
        elif difference.change_type == "Deleted":
            details.cell(row_number, 1).fill = RED_FILL
            details.cell(row_number, 6).fill = RED_FILL
        else:
            details.cell(row_number, 1).fill = MODIFIED_FILL
            details.cell(row_number, 6).fill = RED_FILL
            details.cell(row_number, 9).fill = GREEN_FILL
    if not comparison.differences:
        details.merge_cells(start_row=2, start_column=1, end_row=2, end_column=9)
        details.cell(2, 1, "No differences found.")
    else:
        _add_table(details, "DifferenceDetails")
    _format_sheet(details)
    for row in details.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    workbook.properties.title = "Excel Difference Report"
    workbook.properties.subject = f"Comparison by {KEY_COLUMN}"
    workbook.save(output_path)
    workbook.close()
    return output_path


def compare_workbooks(before_path: Path, after_path: Path) -> Comparison:
    return compare_records(read_records(before_path), read_records(after_path))


def default_report_path(before_path: Path, after_path: Path) -> Path:
    return Path(after_path).with_name(
        f"{Path(before_path).stem}_vs_{Path(after_path).stem}_difference_report.xlsx"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare .xlsx workbooks by Change ID and write a color-coded report."
    )
    parser.add_argument("before", type=Path, help="Older/baseline .xlsx workbook")
    parser.add_argument("after", type=Path, help="Newer/current .xlsx workbook")
    parser.add_argument(
        "--output",
        type=Path,
        help="Difference report path (defaults beside the after workbook)",
    )
    args = parser.parse_args(argv)
    before_path = args.before
    after_path = args.after
    output_path = args.output or default_report_path(before_path, after_path)

    try:
        if before_path.resolve() == after_path.resolve():
            raise ValueError("Before and after inputs must be different files.")
        if output_path.suffix.casefold() != ".xlsx":
            raise ValueError(f"Report path must end in .xlsx: {output_path}")
        if output_path.resolve() in (before_path.resolve(), after_path.resolve()):
            raise ValueError("Report output must not overwrite either input workbook.")
        if output_path.exists():
            raise ValueError(
                f"Report already exists; choose another --output path: {output_path}"
            )
        comparison = compare_workbooks(before_path, after_path)
        write_report(output_path, before_path, after_path, comparison)
    except (OSError, ValueError, BadZipFile, InvalidFileException) as error:
        print(f"Comparison failed: {error}", file=sys.stderr)
        return 1

    print(f"Difference report: {output_path}")
    print(
        f"Added: {len(comparison.added_ids)}; "
        f"deleted: {len(comparison.deleted_ids)}; "
        f"modified: {len(comparison.modified_ids)}; "
        f"changed cells: {comparison.modified_cell_count}; "
        f"worksheet moves: {comparison.worksheet_moves}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
