import pandas as pd
from sqlalchemy import create_engine, text
from datetime import date
import gspread
from gspread_dataframe import set_with_dataframe

# =========================
# CONFIG
# =========================
username = 'sandip'
password = 'SanD!#2025'
host = '127.0.0.1'
port = '3306'
database = 'sandip'
dialect = "mysql+mysqlconnector"
charset = "utf8mb4"
#argument=dialect+'+'+driver+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
DB_URL=dialect+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
#DB_URL = "mysql+mysqlconnector://readonly:ReadOnly@123@127.0.0.1:3307/aajkaal2?charset=utf8mb4"
START_DT = "2025-04-01"

# Target logic
MONTHLY_TARGET = 2_200_000
YEARLY_TARGET = MONTHLY_TARGET * 12

# What goes into APR..MAR columns
METRIC_COL = "pageviews"   # change to "story_count" if needed

# Google Sheet settings
SERVICE_ACCOUNT_JSON = "/home/sandip/aajkaal/google cloud key/gsheet_aajkal.json"  # <-- put your json path here
SPREADSHEET_NAME = "aajkal_monthly_author_data"                  # <-- google sheet file name
WORKSHEET_NAME = "cms_YTD"                             # <-- tab name inside the sheet

# =========================
# 1) Read from MySQL
# =========================
engine = create_engine(DB_URL)

BASE_SQL = """
SELECT
  CASE
    WHEN MONTH(A.publishDate) >= 4
      THEN CONCAT(YEAR(A.publishDate), '-', YEAR(A.publishDate) + 1)
    ELSE CONCAT(YEAR(A.publishDate) - 1, '-', YEAR(A.publishDate))
  END AS financial_year,
  DATE_FORMAT(A.publishDate, '%Y-%m-01') AS month_start,
  YEAR(A.publishDate) AS yr,
  MONTH(A.publishDate) AS mn,
  MONTHNAME(A.publishDate) AS month_name,
  A.author_name AS Author,
  COUNT(DISTINCT A.id) AS story_count,
  SUM(COALESCE(A.Pageviews, 0)) AS pageviews
FROM vw_Daily_Story_Traffic A
WHERE A.publishDate >= :start_dt
  AND A.publishDate < CURDATE()
GROUP BY
  CASE
    WHEN MONTH(A.publishDate) >= 4
      THEN CONCAT(YEAR(A.publishDate), '-', YEAR(A.publishDate) + 1)
    ELSE CONCAT(YEAR(A.publishDate) - 1, '-', YEAR(A.publishDate))
  END,
  DATE_FORMAT(A.publishDate, '%Y-%m-01'),
  YEAR(A.publishDate),
  MONTH(A.publishDate),
  MONTHNAME(A.publishDate),
  A.author_name
ORDER BY
  financial_year,
  yr,
  mn,
  A.author_name;
"""

with engine.connect() as conn:
    base = pd.read_sql(text(BASE_SQL), conn, params={"start_dt": START_DT})

base["month_start"] = pd.to_datetime(base["month_start"])

# =========================
# 2) Build FY table (APR..MAR)
# =========================
FY_MONTHS = ["APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC","JAN","FEB","MAR"]
fy_map = {4:"APR", 5:"MAY", 6:"JUN", 7:"JUL", 8:"AUG", 9:"SEP", 10:"OCT", 11:"NOV", 12:"DEC", 1:"JAN", 2:"FEB", 3:"MAR"}
base["FY_MONTH"] = base["mn"].map(fy_map)

pivot = (
    base.pivot_table(index="Author", columns="FY_MONTH", values=METRIC_COL, aggfunc="sum", fill_value=0)
    .reindex(columns=FY_MONTHS, fill_value=0)
    .reset_index()
    .rename(columns={"Author": "Name"})
)

# =========================
# 3) YTD + achievements
# =========================
today = date.today()
fy_month_index = (today.month - 3) if today.month >= 4 else (today.month + 9)  # Apr=1 ... Mar=12
ytd_cols = FY_MONTHS[:fy_month_index]

pivot["YTD"] = pivot[ytd_cols].sum(axis=1)

ytd_target = MONTHLY_TARGET * len(ytd_cols)
pivot["YTD_ACHV"] = (pivot["YTD"] / ytd_target).round(2)
pivot["TOTAL_ACHV"] = (pivot["YTD"] / YEARLY_TARGET).round(2)

df_final = pivot[["Name"] + FY_MONTHS + ["YTD", "YTD_ACHV", "TOTAL_ACHV"]]

# =========================
# 4) Write to Google Sheet
# =========================
gc = gspread.service_account(filename=SERVICE_ACCOUNT_JSON)

# Open or create the spreadsheet
try:
    sh = gc.open(SPREADSHEET_NAME)
except gspread.SpreadsheetNotFound:
    sh = gc.create(SPREADSHEET_NAME)

# Create / open worksheet (tab)
try:
    ws = sh.worksheet(WORKSHEET_NAME)
except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title=WORKSHEET_NAME, rows=200, cols=50)

# Clear old data and write fresh
ws.clear()
set_with_dataframe(ws, df_final, include_index=False, include_column_header=True, resize=True)

print(f"✅ Written {len(df_final)} rows to Google Sheet: {SPREADSHEET_NAME} -> {WORKSHEET_NAME}")
print("Share this sheet with the service account email from your JSON (client_email) if you created it manually.")
