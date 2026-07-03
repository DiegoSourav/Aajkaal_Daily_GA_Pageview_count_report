import csv
import os
import re
import sys
import math
import datetime
#from analytics_service_object import initialize_service
from Timestamp_convertor import timestamp_convert
import urllib.request
from datetime import date, datetime, time
from dateutil.relativedelta import *
import fileinput
import time
from sqlalchemy import create_engine
from sqlalchemy import text
import json
import pandas as pd
import numpy as np
#service = initialize_service()
#profile_id = "7155745"
#profile_id="159241511"

username = 'sandip'
password = 'SanD!#2025'
host = '127.0.0.1'
port = '3306'
database = 'sandip'
dialect = "mysql+mysqlconnector"
charset = "utf8mb4"
#argument=dialect+'+'+driver+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
argument = (
    f"{dialect}://{username}:{password}@{host}:{port}/{database}"
    f"?charset={charset}"
)
engine = create_engine(argument)
#engine = create_engine(argument1)
print(engine)

conn=engine.connect()
trans=conn.begin()

def merge_multiple_dataframe(list_of_datafrm):
        print(type(list_of_datafrm))
        mstr_df=pd.DataFrame()
        mstr_df=pd.concat(list_of_datafrm,ignore_index=True,sort=True)
        #print(mstr_df)
        return mstr_df

def mysqlinsert():
    
    sql = """
        delete from  vw_Daily_Story_Traffic where data_source like 'NON DH' and event_date > '2025-10-31';
        """
    with engine.begin() as conn:
        # Check if table exists in the current database
            exists = conn.execute(text("""
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
                  AND table_name = :tbl
                LIMIT 1
            """), {"tbl": "vw_Daily_Story_Traffic"}).scalar()

            if exists:
                with engine.begin() as conn:
                    conn.execute(text(sql))
            else:
                print("Table vw_Daily_Story_Traffic does not exist. Skipping DELETE.")
    
    sql = """
            insert into vw_Daily_Story_Traffic 
            select 
                A.content_id,
                A.publication_time, 
                A.publishDate,
                A.slug,
                A.title,
                A.author_id,
                A.primary_category_id,
                A.uploadedfor_author_id,
                A.reporter_id,
                A.article_type,
                A.category_name,
                A.author_name,
                A.reporter_name,
                A.uploader_name,
                B.event_date,
                B.Pageviews,
                "NON DH" as data_source
            from AAJKAL_ARTICLE_DB as A 
            left join 
            (
            Select 
                S.event_date,
                CAST(S.Stry_id AS UNSIGNED) AS Stry_id,
                S.pagePath,
                Sum(S.Pageviews) as Pageviews 
                from AAJKAL_URL_MSTR as S 
                where event_date between '2025-11-01'
                and date_sub(curdate(),interval 1 day) AND S.Stry_id REGEXP '^[0-9]+$'
                group by S.event_Date,S.Stry_id,S.pagePath) as B 
            on A.content_id=B.Stry_id
            where A.publishDate >= '2025-11-01';
        """
    with engine.begin() as conn:
        conn.execute(text(sql))
    
    print("vw_Daily_Story_Traffic updated....")


def main():
    starttime = datetime.now(); print ('\n'+str(starttime))
    df_collection=[]
    mysqlinsert()
    trans.commit()
    conn.close()
    #print(merge_df.end_dtypes)

if __name__=='__main__':
    main()

