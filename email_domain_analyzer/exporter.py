"""Export enrichment results to Excel."""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


HEADERS = ["Email", "Domain", "Company Name", "Sector", "Confidence", "Source"]

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
CELL_FONT = Font(name="Calibri", size=11)
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def export_to_excel(results: list[dict], output_path: str) -> None:
    """Write results to a styled .xlsx file.

    Each result dict should have keys: email, domain, company_name, sector, confidence, source.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Email Enrichment Results"

    # Write headers
    for col_idx, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
        cell.border = THIN_BORDER

    # Write data rows
    for row_idx, row_data in enumerate(results, 2):
        values = [
            row_data.get("email", ""),
            row_data.get("domain", ""),
            row_data.get("company_name", ""),
            row_data.get("sector", ""),
            row_data.get("confidence", 0.0),
            row_data.get("source", ""),
        ]
        for col_idx, value in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = CELL_FONT
            cell.border = THIN_BORDER

            # Format confidence as percentage
            if col_idx == 5 and isinstance(value, (int, float)):
                cell.number_format = "0%"

    # Auto-fit column widths
    for col_idx in range(1, len(HEADERS) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(HEADERS[col_idx - 1])
        for row in ws.iter_rows(min_row=2, min_col=col_idx, max_col=col_idx):
            for cell in row:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)

    # Freeze header row
    ws.freeze_panes = "A2"

    # Add auto-filter
    ws.auto_filter.ref = ws.dimensions

    wb.save(output_path)
