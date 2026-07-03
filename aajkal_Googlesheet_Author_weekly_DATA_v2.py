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
        MONTHNAME(publishDate) as publishMonth,
        MONTH(publishDate) as mnth,
        YEAR(publishDate) as year,
        DATE_FORMAT(publishDate, '%Y-%m-01') as first_date,
        author_name AS Author,
        COUNT(DISTINCT id) AS StoryCount,
        SUM(COALESCE(Pageviews, 0)) AS Pageviews       
      FROM vw_Daily_Story_Traffic A
      where A.publishDate >= '2025-04-01'
        AND A.publishDate <  CURDATE()
        GROUP BY MONTHNAME(publishDate),MONTH(publishDate),YEAR(publishDate),DATE_FORMAT(publishDate, '%Y-%m-01'),author_name   
    )
     SELECT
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
      and AU.Month = G.mnth and AU.Year=G.year;;
       """)


cmsData_Individual=("""
    WITH processdata AS (
      SELECT
        Monthname(publishDate) as publishMonth,
        year(publishDate) as publishYear,
        author_name AS Author,
        category_name,
        article_type,
        COUNT(DISTINCT id) AS StoryCount,
        SUM(COALESCE(Pageviews, 0)) AS Pageviews
      FROM vw_Daily_Story_Traffic
         WHERE publishDate >= '2025-11-01'
        AND publishDate <  CURDATE()      
      GROUP BY
        publishMonth, publishYear,author_name, category_name, article_type
    )
    SELECT
      G.publishMonth,
      G.publishYear,
      G.Author,
      G.category_name AS Category,
      G.article_type,
      G.StoryCount AS Story_Count,
      G.Pageviews,
      G.Pageviews / NULLIF(G.StoryCount, 0) AS PV_Per_Story      
    FROM processdata G;
    
 """)

cms_TOP10_Stry=(""" 
            WITH monthly_views AS (
                -- Sum pageviews for each story per author, category, month, year
                SELECT
                    YEAR(publishDate) AS yr,
                    MONTH(publishDate) AS mn,
                    author_name,
                    category_name,
                    title,        
                    SUM(Pageviews) AS total_pageviews
                FROM vw_Daily_Story_Traffic where publishDate >'2025-10-31'
                GROUP BY YEAR(publishDate), MONTH(publishDate), author_name, category_name, title
            ),
            ranked_stories AS (
                -- Rank stories within each author/category/month
                SELECT
                    yr,
                    mn,
                    author_name,
                    category_name,
                    title,
                    total_pageviews,
                    ROW_NUMBER() OVER (
                        PARTITION BY yr, mn, author_name, category_name
                        ORDER BY total_pageviews DESC
                    ) AS rn
                FROM monthly_views
            )
            SELECT
                yr,
                mn,
                author_name,
                category_name,
                title,
                total_pageviews AS Pageviews
            FROM ranked_stories
            WHERE rn <= 10
            ORDER BY yr, mn, author_name, category_name, total_pageviews DESC;            
    """)

cms_BOTTOM10_Stry=(""" 
            WITH monthly_views AS (
              -- Sum pageviews for each story per author, category, month, year
              SELECT
                  YEAR(publishDate) AS yr,
                  MONTH(publishDate) AS mn,
                  author_name,
                  category_name,
                  title,
                  SUM(Pageviews) AS total_pageviews
              FROM vw_Daily_Story_Traffic where publishDate >'2025-10-31'
              GROUP BY YEAR(publishDate), MONTH(publishDate), author_name, category_name, title
          ),
          ranked_stories AS (
              -- Rank stories within each author/category/month in ascending order
              SELECT
                  yr,
                  mn,
                  author_name,
                  category_name,
                  title,
                  total_pageviews,
                  ROW_NUMBER() OVER (
                      PARTITION BY yr, mn, author_name, category_name
                      ORDER BY total_pageviews ASC
                  ) AS rn
              FROM monthly_views
          )
          SELECT
              yr,
              mn,
              author_name,
              category_name,
              title,
              total_pageviews AS Pageviews
          FROM ranked_stories
          WHERE rn <= 10
          ORDER BY yr, mn, author_name, category_name, total_pageviews ASC;           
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

query_list=[("cmsData",cmsData),("cmsData_Individual",cmsData_Individual),("cms_TOP10_Stry",cms_TOP10_Stry),("cms_BOTTOM10_Stry",cms_BOTTOM10_Stry)]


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