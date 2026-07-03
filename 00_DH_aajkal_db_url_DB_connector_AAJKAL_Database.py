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
'''
username1='analytics'
password1='analytics123'
host1='161.248.223.91'
port1='4406'
database1='SGPD'
dialect1 = "mysql+mysqlconnector"
charset1 = "utf8mb4"
#argument=dialect+'+'+driver+'://'+username+':'+password+'@'+host+':'+port+'/'+database+'?'+'charset='+charset
argument1 = (
    f"{dialect1}://{username1}:{password1}@{host1}:{port1}/{database1}"
    f"?charset={charset1}"
)
engine1 = create_engine(argument1)
#engine = create_engine(argument1)
print(engine1)

conn1=engine1.connect()
trans1=conn1.begin()
'''

def merge_multiple_dataframe(list_of_datafrm):
        print(type(list_of_datafrm))
        mstr_df=pd.DataFrame()
        mstr_df=pd.concat(list_of_datafrm,ignore_index=True,sort=True)
        #print(mstr_df)
        return mstr_df

def to_sql():

    sql = """
            DELETE FROM AAJKAL_URL_MSTR_DH
            WHERE event_date BETWEEN :start_dt AND DATE_SUB(CURDATE(), INTERVAL 1 DAY);
            """
    
    with engine.begin() as conn:
        # Check if table exists in the current database
            exists = conn.execute(text("""
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
                  AND table_name = :tbl
                LIMIT 1
            """), {"tbl": "AAJKAL_URL_MSTR_DH"}).scalar()

            if exists:
                conn.execute(text(sql), {"start_dt": "2025-11-01"})
            else:
                print("Table AAJKAL_URL_MSTR_DH does not exist. Skipping DELETE.")
    

    sql = """
            Insert into AAJKAL_URL_MSTR_DH Select event_date,Sum(Pageviews) as Pageviews,Stry_id, pageTitle,Slug from AAJKAL_URL_DB_DH
            where event_date between :start_dt and date_sub(curdate(),interval 1 day) group by event_date,Stry_id,pageTitle,Slug;
        """

    with engine.begin() as conn:
        conn.execute(text(sql), {"start_dt": "2025-11-01"})
    
    trans.commit()
    conn.close()
    
    

    


def main():
    starttime = datetime.now(); print ('\n'+str(starttime))
    print("Table Creation Started:" + str(starttime))
    df_collection=[]
    to_sql()
    starttime = datetime.now();
    print("Table Creation Completed:" + str(starttime))

if __name__=='__main__':
    main()

