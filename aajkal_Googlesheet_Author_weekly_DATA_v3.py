import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np
import requests
from json import JSONDecodeError

username = 'sandip'
password = 'SanD!#2025'
host = '127.0.0.1'
port = '3306'
database = 'sandip'
dialect = "mysql+mysqlconnector"
charset = "utf8mb4"
#argument=dialect+'+'+driver+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
argument=dialect+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
#argument1=dialect+'://'+username1+':'+password1+'@'+host1+':'+port1+'/'+database+'?'+'charset='+charset
engine = create_engine(argument)
#engine = create_engine(argument1)
print(engine)

conn=engine.connect()
trans=conn.begin()


# Example dataset (Pandas DataFrame)
cmsData=text("""
    WITH processdata AS (
    SELECT
        CASE
            WHEN MONTH(A.publishDate) >= 4
                THEN CONCAT(YEAR(A.publishDate), '-', YEAR(A.publishDate) + 1)
            ELSE CONCAT(YEAR(A.publishDate) - 1, '-', YEAR(A.publishDate))
        END AS financial_year,
        MONTHNAME(A.publishDate) AS publishMonth,
        MONTH(A.publishDate) AS mnth,
        YEAR(A.publishDate) AS yr,
        DATE_FORMAT(A.publishDate, '%Y-%m-01') AS first_date,
        A.author_name AS Author,
        COUNT(DISTINCT A.id) AS StoryCount,
        SUM(COALESCE(A.Pageviews, 0)) AS Pageviews
    FROM vw_Daily_Story_Traffic A
    WHERE A.publishDate >= '2025-04-01'
      AND A.publishDate < CURDATE()
    GROUP BY
        CASE
            WHEN MONTH(A.publishDate) >= 4
                THEN CONCAT(YEAR(A.publishDate), '-', YEAR(A.publishDate) + 1)
            ELSE CONCAT(YEAR(A.publishDate) - 1, '-', YEAR(A.publishDate))
        END,
        MONTHNAME(A.publishDate),
        MONTH(A.publishDate),
        YEAR(A.publishDate),
        DATE_FORMAT(A.publishDate, '%Y-%m-01'),
        A.author_name
)
SELECT
    G.financial_year,
    G.publishMonth,
    G.first_date,
    AU.Name AS Author,
    G.StoryCount AS Story_Count,
    G.Pageviews,
    G.Pageviews / NULLIF(G.StoryCount, 0) AS PV_Per_Story,
    AU.Target
FROM processdata G
LEFT JOIN author_target AU
    ON AU.Name = G.Author
   AND AU.Month = G.mnth
   AND (
        (G.mnth >= 4 AND AU.Year = SUBSTRING_INDEX(G.financial_year, '-', 1))
        OR
        (G.mnth < 4 AND AU.Year = SUBSTRING_INDEX(G.financial_year, '-', -1))
   )
ORDER BY G.financial_year, G.first_date, AU.Name;;
       """)


cmsData_Individual=("""
    WITH processdata AS (
            SELECT
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END AS financial_year,
                MONTHNAME(publishDate) AS publishMonth,
                MONTH(publishDate) AS publishMonthNo,
                YEAR(publishDate) AS publishYear,
                author_name AS Author,
                category_name,
                article_type,
                COUNT(DISTINCT id) AS StoryCount,
                SUM(COALESCE(Pageviews, 0)) AS Pageviews
            FROM vw_Daily_Story_Traffic
            WHERE publishDate >= '2025-11-01'
              AND publishDate < CURDATE()
            GROUP BY
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END,
                MONTHNAME(publishDate),
                MONTH(publishDate),
                YEAR(publishDate),
                author_name,
                category_name,
                article_type
        )
        SELECT
            G.financial_year,
            G.publishMonth,
            G.publishYear,
            G.Author,
            G.category_name AS Category,
            G.article_type,
            G.StoryCount AS Story_Count,
            G.Pageviews,
            G.Pageviews / NULLIF(G.StoryCount, 0) AS PV_Per_Story
        FROM processdata G
        ORDER BY
            G.financial_year,
            G.publishYear,
            G.publishMonthNo,
            G.Author,
            G.category_name,
            G.article_type;
    
 """)

cms_TOP10_Stry=(""" 
            WITH monthly_views AS (
            SELECT
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END AS financial_year,
                YEAR(publishDate) AS yr,
                MONTH(publishDate) AS mn,
                MONTHNAME(publishDate) AS month_name,
                author_name,
                category_name,
                title,
                SUM(Pageviews) AS total_pageviews
            FROM vw_Daily_Story_Traffic
            WHERE publishDate > '2025-10-31'
            GROUP BY
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END,
                YEAR(publishDate),
                MONTH(publishDate),
                MONTHNAME(publishDate),
                author_name,
                category_name,
                title
        ),
        ranked_stories AS (
            SELECT
                financial_year,
                yr,
                mn,
                month_name,
                author_name,
                category_name,
                title,
                total_pageviews,
                ROW_NUMBER() OVER (
                    PARTITION BY financial_year, yr, mn, author_name, category_name
                    ORDER BY total_pageviews DESC
                ) AS rn
            FROM monthly_views
        )
        SELECT
            financial_year,
            yr,
            mn,
            month_name,
            author_name,
            category_name,
            title,
            total_pageviews AS Pageviews
        FROM ranked_stories
        WHERE rn <= 10
        ORDER BY financial_year, yr, mn, author_name, category_name, total_pageviews DESC;           
            """)

cms_BOTTOM10_Stry=(""" 
            WITH monthly_views AS (
                SELECT
                    CASE
                        WHEN MONTH(publishDate) >= 4
                            THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                        ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                    END AS financial_year,
                    YEAR(publishDate) AS yr,
                    MONTH(publishDate) AS mn,
                    MONTHNAME(publishDate) AS month_name,
                    author_name,
                    category_name,
                    title,
                    SUM(Pageviews) AS total_pageviews
                FROM vw_Daily_Story_Traffic
                WHERE publishDate > '2025-10-31'
                GROUP BY
                    CASE
                        WHEN MONTH(publishDate) >= 4
                            THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                        ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                    END,
                    YEAR(publishDate),
                    MONTH(publishDate),
                    MONTHNAME(publishDate),
                    author_name,
                    category_name,
                    title
            ),
            ranked_stories AS (
                SELECT
                    financial_year,
                    yr,
                    mn,
                    month_name,
                    author_name,
                    category_name,
                    title,
                    total_pageviews,
                    ROW_NUMBER() OVER (
                        PARTITION BY financial_year, yr, mn, author_name, category_name
                        ORDER BY total_pageviews ASC
                    ) AS rn
                FROM monthly_views
            )
            SELECT
                financial_year,
                yr,
                mn,
                month_name,
                author_name,
                category_name,
                title,
                total_pageviews AS Pageviews
            FROM ranked_stories
            WHERE rn <= 10
            ORDER BY financial_year, yr, mn, author_name, category_name, total_pageviews ASC;           
    """)

cms_electionCategories=(""" 
            WITH processdata AS (
            SELECT
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END AS financial_year,
                MONTHNAME(publishDate) AS publishMonth,
                MONTH(publishDate) AS publishMonthNo,
                YEAR(publishDate) AS publishYear,
                author_name AS Author,
                category_name,
                article_type,
                COUNT(DISTINCT id) AS StoryCount,
                SUM(COALESCE(Pageviews, 0)) AS Pageviews
            FROM vw_Daily_Story_Traffic
            WHERE publishDate >= '2025-11-01' and primary_category_id in (31,32,33,34,35,36)
              AND publishDate < CURDATE()
            GROUP BY
                CASE
                    WHEN MONTH(publishDate) >= 4
                        THEN CONCAT(YEAR(publishDate), '-', YEAR(publishDate) + 1)
                    ELSE CONCAT(YEAR(publishDate) - 1, '-', YEAR(publishDate))
                END,
                MONTHNAME(publishDate),
                MONTH(publishDate),
                YEAR(publishDate),
                author_name,
                category_name,
                article_type
        )
        SELECT
            G.financial_year,
            G.publishMonth,
            G.publishYear,
            G.Author,
            G.category_name AS Category,
            G.article_type,
            G.StoryCount AS Story_Count,
            G.Pageviews,
            G.Pageviews / NULLIF(G.StoryCount, 0) AS PV_Per_Story
        FROM processdata G
        ORDER BY
            G.financial_year,
            G.publishYear,
            G.publishMonthNo,
            G.Author,
            G.category_name,
            G.article_type;          
    """)



# Function to write a dataset to Google Sheets
def write_to_google_sheet(df, spreadsheet_name, worksheet_name):
    """
    Write a DataFrame to a specified Google Sheets worksheet.
    """
    # Define the scope
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    
    # Add credentials to the account
    creds = ServiceAccountCredentials.from_json_keyfile_name('/home/sandip/aajkaal/google cloud key/gsheet_aajkal.json', scope)
    #creds = ServiceAccountCredentials.from_json_keyfile_name('D:\\SANDIP_FOLDER\\AJKA\\google cloud key\\gsheet_aajkal.json', scope)
    # Authorize the client
    client = gspread.authorize(creds)
    
    # Open the Google Spreadsheet by name
    try:
        spreadsheet = client.open(spreadsheet_name)
    except gspread.SpreadsheetNotFound:
        print(f"Spreadsheet '{spreadsheet_name}' not found!")
        return

    # Select or create the worksheet
    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        # If worksheet does not exist, create a new one
        worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows="100", cols="20")
    
    # Clear existing data in the worksheet
    worksheet.clear()

    # Convert the DataFrame to a JSON-compliant list of lists
    df_cleaned = df.replace([np.inf, -np.inf], np.nan).fillna(0).astype(str)
    data_to_upload = [df_cleaned.columns.values.tolist()] + df_cleaned.values.tolist()

    # Write data to the worksheet
    try:
        worksheet.update(data_to_upload)
        print(f"Data successfully written to '{worksheet_name}' in the spreadsheet '{spreadsheet_name}'.")
    except JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

query_list=[("cmsData",cmsData),("cmsData_Individual",cmsData_Individual),
            ("cms_TOP10_Stry",cms_TOP10_Stry),
            ("cms_BOTTOM10_Stry",cms_BOTTOM10_Stry),
            ("cms_electionCategories",cms_electionCategories)]


def query_dataFrame(query):
    return pd.read_sql(query,conn)

for sheetName,qry in query_list:
    #print(qry)
    query_df=query_dataFrame(qry)
    # Clean DataFrame by replacing NaN, Infinity, and -Infinity with None (or any other value)
    df_cleaned = query_df.replace([np.inf, -np.inf], np.nan).fillna(0)
    
    # Call the function to write data
    write_to_google_sheet(df_cleaned, 'aajkal_monthly_author_data', sheetName)


conn.close()