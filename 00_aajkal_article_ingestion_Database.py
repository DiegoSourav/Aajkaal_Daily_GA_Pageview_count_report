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
from urllib.parse import quote_plus
#service = initialize_service()
#profile_id = "7155745"
#profile_id="159241511"

username1='sandip'
password1='SanD!#2025'
host1='127.0.0.1'
port1='3306'
database1='sandip'
dialect1 = "mysql+mysqlconnector"
charset1 = "utf8mb4"

argument1 = (
    f"{dialect1}://{username1}:{password1}@{host1}:{port1}/{database1}"
    f"?charset={charset1}"
)

username='readonly'
password=quote_plus('ReadOnly@123')
host='database-1.cysm4lslqg73.ap-south-1.rds.amazonaws.com'
port='3306'
database='aajkaal2'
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

def articleInsert(start_date):
    sql = """
        select
            X.id as content_id,
            X.publication_time, 
            date(X.publication_time) as publishDate,
            X.published,
            X.status,
            X.slug,
            X.title,
            X.bengali_title,
            X.author_id,
            X.primary_category_id,
            X.uploadedfor_author_id,
            X.reporter_id,
            X.article_type,
            Y.name as category_name,
            CONCAT(Z.first_name," ",Z.last_name) as author_name,
            CONCAT(W.first_name," ",W.last_name) as reporter_name,
            CONCAT(P.first_name," ",P.last_name) as uploader_name
        from article X
        left join categories Y
        on X.primary_category_id = Y.id
        left join user Z
        on X.author_id=Z.id
        left join user W
        on X.reporter_id=W.id
        left join user P
        on X.uploadedfor_author_id = P.id
        where X.published=1 and X.status = 'PUBLISHED' and X.article_type !='VIDEO' and DATE(X.publication_time) between :start_dt
          and :start_dt;
    """
    with engine.begin() as conn:
        return pd.read_sql(text(sql), conn, params={"start_dt": start_date})

    
    


def main():
    starttime = datetime.now(); print ('\n'+str(starttime))
    df_collection=[]
    mysqlinsert()
    trans.commit()
    conn.close()
    #print(merge_df.end_dtypes)

if __name__ == "__main__":
    starttime = datetime.now()
    print('\n' + str(starttime))

    DAYS_BACK = 1  # change as needed

    for n in range(1, DAYS_BACK + 1):
        ingest_date = date.today() + relativedelta(days=-n)
        start_date = str(ingest_date)
        print(f"\n--- Ingesting event_date={start_date} ---")

        df_day = articleInsert(start_date)

        if df_day.empty:
            print("No data extracted.... skipping")
            continue
        engine1 = create_engine(argument1)

        #df_day.to_csv("D:/SANDIP_FOLDER/AJKA/All_Story_DownloadData_"+str(n)+".csv")
        df_day.to_sql('AAJKAL_ARTICLE_DB', con=engine1, if_exists='append', index=False)
        print(f"✅ Saved to DB for {start_date}")

