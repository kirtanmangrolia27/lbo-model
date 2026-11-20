"""Write the LBO to a formatted Excel workbook (one tab per schedule)."""
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HEADER = PatternFill("solid", fgColor="1F3864")


def _fmt(ws, pct_rows=(), mult_rows=()):
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF"); cell.fill = HEADER
        cell.alignment = Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 40
    for col in range(2, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = 13
    for row in ws.iter_rows(min_row=2):
        label = str(row[0].value or "")
        for c in row[1:]:
            if isinstance(c.value, (int, float)):
                if any(p in label for p in pct_rows):
                    c.number_format = "0.0%"
                elif any(m in label for m in mult_rows):
                    c.number_format = '0.0"x"'
                else:
                    c.number_format = '#,##0.0;(#,##0.0);"-"'


def write_workbook(result: dict, sens: dict, path):
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        su = pd.DataFrame({"Sources": pd.Series(result["sources"]), "Uses": pd.Series(result["uses"])})
        su.loc["Total"] = su.sum()
        su.to_excel(xw, sheet_name="Sources & Uses")
        result["operating"].to_excel(xw, sheet_name="Operating Model")
        result["debt"].to_excel(xw, sheet_name="Debt Schedule")
        ret = pd.Series(result["exit"], name="Value").to_frame()
        attr = pd.Series(result["attribution"], name="Value").to_frame()
        pd.concat([ret, pd.DataFrame(index=[""], columns=["Value"]), attr]).to_excel(xw, sheet_name="Returns")
        for name, df in sens.items():
            df.to_excel(xw, sheet_name=name[:31])
        wb = xw.book
        _fmt(wb["Sources & Uses"])
        _fmt(wb["Operating Model"], pct_rows=("growth", "margin"))
        _fmt(wb["Debt Schedule"], mult_rows=("/ EBITDA", "/ cash interest"))
        _fmt(wb["Returns"], pct_rows=("IRR",), mult_rows=("MOIC", "multiple"))
        for name in sens:
            ws = wb[name[:31]]
            _fmt(ws, pct_rows=("",) if "IRR" in name else (), mult_rows=("",) if "MOIC" in name else ())
