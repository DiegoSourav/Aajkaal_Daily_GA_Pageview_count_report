#!/usr/bin/env python

import os
import datetime
import time
import sys  # (added) used for sys.exit later
from Timestamp_convertor import timestamp_convert
from datetime import date, datetime
from dateutil.relativedelta import *
from enum import Enum
import pandas as pd
import json
import requests
from sqlalchemy import text
from sqlalchemy import create_engine
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    DateRange,
    Dimension,
    Metric,
    MetricType,
    Filter,
    NumericValue,
    FilterExpression,
    FilterExpressionList,
    RunReportRequest,
)

ABPsectionLookupList = []
username = 'sandip'
password = 'SanD!#2025'
host = '127.0.0.1'
port = '3306'
database = 'sandip'
dialect = "mysql+mysqlconnector"
charset = "utf8mb4"

argument = (
    f"{dialect}://{username}:{password}@{host}:{port}/{database}"
    f"?charset={charset}"
)
engine = create_engine(argument)
print(engine)

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/home/sandip/aajkaal/google cloud key/aajkaal-482710-ed59df093ec5.json"


def run_sample():
    property_id = "412426999"
    run_report(property_id)


def run_realtime_report(property_id="412426999"):
    client = BetaAnalyticsDataClient()

    request = RunRealtimeReportRequest(
        property=f"properties/{property_id}",
        dimensions=[Dimension(name="country")],
        metrics=[Metric(name="activeUsers")],
    )
    response = client.run_realtime_report(request)
    print_run_report_response(response)


def run_report(property_id="YOUR-GA4-PROPERTY-ID"):
    client = BetaAnalyticsDataClient()

    request = RunReportRequest(
        property=f"properties/{property_id}",
        dimensions=[Dimension(name="country")],
        metrics=[Metric(name="activeUsers")],
        date_ranges=[DateRange(start_date="2023-11-12", end_date="2023-11-13")],
    )
    response = client.run_report(request)
    print_run_report_response(response)


def print_run_report_response(response):
    print(f"{response.row_count} rows received")
    for dimensionHeader in response.dimension_headers:
        print(f"Dimension header name: {dimensionHeader.name}")
    for metricHeader in response.metric_headers:
        metric_type = MetricType(metricHeader.type_).name
        print(f"Metric header name: {metricHeader.name} ({metric_type})")

    print("Report result:")
    for rowIdx, row in enumerate(response.rows):
        print(f"\nRow {rowIdx}")
        for i, dimension_value in enumerate(row.dimension_values):
            dimension_name = response.dimension_headers[i].name
            print(f"{dimension_name}: {dimension_value.value}")

        for i, metric_value in enumerate(row.metric_values):
            metric_name = response.metric_headers[i].name
            print(f"{metric_name}: {metric_value.value}")


def getsectionLookup(file_path):
    with open(file_path) as f:
        for nline in f.read().splitlines():
            nline = nline.split(',')
            ABPsectionLookupList.append(nline)


def merge_multiple_dataframe(list_of_datafrm):
    print(type(list_of_datafrm))
    mstr_df = pd.DataFrame()
    mstr_df = pd.concat(list_of_datafrm, ignore_index=True, sort=True)
    return mstr_df


def run_report_traffic_overview(p_id, st_date):
    property_id = p_id
    client = BetaAnalyticsDataClient()
    print(client)
    df_collection = []

    request = RunReportRequest(
        property=f"properties/{property_id}",
        dimensions=[Dimension(name="pagePath")],
        metrics=[
            Metric(name="screenPageViews"),
            Metric(name="totalUsers"),
            Metric(name="screenPageViewsPerUser"),
            Metric(name="userEngagementDuration"),
            Metric(name="eventCount"),
            Metric(name="conversions"),
        ],
        dimension_filter=FilterExpression(
            FilterExpression(
                not_expression=FilterExpression(
                    filter=Filter(
                        field_name="hostname",
                        #string_filter=Filter.StringFilter(match_type=Filter.StringFilter.MatchType(6),value=sectionpattern[0]),
                        string_filter=Filter.StringFilter(match_type=Filter.StringFilter.MatchType(6),value='dailyhunt.in'),   
                        )
                    )
                )
            ),

        date_ranges=[DateRange(start_date=st_date, end_date=st_date)],
        offset=0,
        limit=40000,
    )

    response = client.run_report(request)
    print(response)
    data_df = ga4_response_to_df(response, 1, st_date)
    if data_df.empty:
        print('No data extracted....')
    else:
        df_collection.append(data_df)
        time.sleep(5)

    return merge_multiple_dataframe(df_collection)


def run_report_pagepath_with_channel(p_id, st_date):
    property_id = p_id
    client = BetaAnalyticsDataClient()
    print(client)
    channel_df_collection = []

    request = RunReportRequest(
        property=f"properties/{property_id}",
        dimensions=[
            Dimension(name="pagePath"),
            Dimension(name="sessionDefaultChannelGroup"),
            Dimension(name="sessionSourceMedium")
        ],
        metrics=[
            Metric(name="screenPageViews"),
            Metric(name="totalUsers"),
            Metric(name="screenPageViewsPerUser"),
            Metric(name="userEngagementDuration"),
            Metric(name="eventCount"),
            Metric(name="conversions"),
        ],
        dimension_filter=FilterExpression(
            FilterExpression(
                not_expression=FilterExpression(
                    filter=Filter(
                        field_name="hostname",
                        #string_filter=Filter.StringFilter(match_type=Filter.StringFilter.MatchType(6),value=sectionpattern[0]),
                        string_filter=Filter.StringFilter(match_type=Filter.StringFilter.MatchType(6),value='dailyhunt.in'),   
                        )
                    )
                )
            ),
        
        date_ranges=[DateRange(start_date=st_date, end_date=st_date)],
        offset=0,
        limit=200000,
    )

    response = client.run_report(request)
    print(type(response))
    channel_data_df = ga4_response_to_df(response, 1, st_date)
    if channel_data_df.empty:
        print('No data extracted....')
    else:
        channel_df_collection.append(channel_data_df)
        time.sleep(5)

    return merge_multiple_dataframe(channel_df_collection)


def ga4_response_to_df(response, flag, st_date):
    dim_len = len(response.dimension_headers)
    metric_len = len(response.metric_headers)
    all_data = []

    for row in response.rows:
        row_data = {}
        for i in range(dim_len):
            row_data[response.dimension_headers[i].name] = row.dimension_values[i].value
        for i in range(metric_len):
            row_data[response.metric_headers[i].name] = row.metric_values[i].value
        all_data.append(row_data)

    df = pd.DataFrame(all_data)
    if df.empty:
        return df

    df["event_date"] = st_date

    # Keep a raw copy (sometimes GA4 dimension might be full URL instead of path)
    df["pagePath_raw"] = df["pagePath"].astype(str)

    # -----------------------------
    # Normalize: if full URL, strip scheme+host => keep only path/query/fragment
    # -----------------------------
    df["pagePath"] = df["pagePath_raw"].str.replace(r"^https?://[^/]+", "", regex=True)

    # -----------------------------
    # CLEANUP #1: remove query params
    # -----------------------------
    df["pagePath"] = df["pagePath"].str.split("?").str[0]

    # -----------------------------
    # CLEANUP #2: if pagePath starts with "/article/" remove it
    # -----------------------------
    df["pagePath"] = df["pagePath"].str.replace(r"^/article/", "/", regex=True)

    # -----------------------------
    # CLEANUP #3: remove trailing "/" (but keep "/" as "/" if it is root)
    # -----------------------------
    df["pagePath"] = df["pagePath"].where(df["pagePath"].eq("/"), df["pagePath"].str.rstrip("/"))

    # -----------------------------
    # CLEANUP #4: remove trailing "/<digits>" story-id like .../1115630
    # (keeps paths that are ONLY "/<digits>" unchanged)
    # -----------------------------
    df["pagePath"] = df["pagePath"].where(
        df["pagePath"].str.match(r"^/\d{6,}$", na=False),
        df["pagePath"].str.replace(r"/\d{6,}$", "", regex=True)
    )

    # safety: if it becomes empty, set to "/"
    df["pagePath"] = df["pagePath"].replace("", "/")
    s = df["pagePath"].astype(str)
    story_slug = s.str.extract(r"^/story/\d+/(.+)$", expand=False)
    gallery_story_slug = s.str.extract(r"^/gallery/story/(.+)$", expand=False)

    # fallback: take the last non-empty segment after "/"
    fallback_slug = s.str.extract(r"/([^/]+)$", expand=False)

    df["slug"] = story_slug.fillna(gallery_story_slug).fillna(fallback_slug)

    # harden: strip query/fragment if any slipped through
    df["slug"] = df["slug"].str.split("?").str[0].str.split("#").str[0]
    # -----------------------------
    # Stry_id extraction (supports full URL + multiple URL styles)
    # Priority: /cid|/pid -> trailing -digits -> trailing /digits
    # -----------------------------
    s_raw = df["pagePath_raw"].fillna("").astype(str)

    s1 = s_raw.str.extract(r"(?:/cid/|/pid/)(\d+)", expand=False)
    s2 = s_raw.str.extract(r"-(\d+)(?:[/?#].*)?$", expand=False)      # <-- handles ...-307391
    s3 = s_raw.str.extract(r"/(\d+)(?:[/?#].*)?$", expand=False)      # fallback: .../1115630

    df["Stry_id"] = s1.fillna(s2).fillna(s3)
    df["Stry_id"] = pd.to_numeric(df["Stry_id"], errors="coerce").astype("float")

    # Metrics casting + renames (unchanged)
    df["screenPageViews"] = df["screenPageViews"].astype("int")

    df.rename(columns={"screenPageViews": "PageViews"}, inplace=True)
    df.rename(columns={"totalUsers": "Users"}, inplace=True)
    df.rename(columns={"screenPageViewsPerUser": "Pageviewsperuser"}, inplace=True)

    return df


'''
if __name__ == "__main__":

    starttime = datetime.now()
    print('\n' + str(starttime))

    # -------- DAILY MODE: ingest only yesterday --------
    todayDate = date.today()
    ingest_date = todayDate + relativedelta(days=-1)   # yesterday
    start_date = str(ingest_date)

    df_traffic_overview = run_report_traffic_overview('382890401', start_date)

    if df_traffic_overview.empty:
        sys.exit('run_report_traffic_overview: No data extracted....')

    # keep your filter
    df_traffic_overview.drop(df_traffic_overview[df_traffic_overview.PageViews < 5].index, inplace=True)
    df_traffic_overview.reset_index(drop=True, inplace=True)

    # OPTIONAL but strongly recommended:
    # delete existing rows for that event_date to avoid duplicates on re-run
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "DELETE FROM SGPD_URL_DB WHERE event_date = %s",
            (start_date,)
        )

    df_traffic_overview.to_sql(
        'SGPD_URL_DB',
        con=engine,
        if_exists='append',
        index=False
    )
    print(f"✅ Daily data saved to DB for event_date={start_date}")
'''

# ------------- back FILL -------------------


if __name__ == "__main__":
    starttime = datetime.now()
    print('\n' + str(starttime))

    DAYS_BACK = 1  # change as needed

    for n in range(1, DAYS_BACK + 1):
        ingest_date = date.today() + relativedelta(days=-n)
        start_date = str(ingest_date)
        print(f"\n--- Ingesting event_date={start_date} ---")

        df_day = run_report_traffic_overview('412426999', start_date)

        if df_day.empty:
            print("No data extracted.... skipping")
            continue

        df_day.drop(df_day[df_day.PageViews < 5].index, inplace=True)
        df_day.reset_index(drop=True, inplace=True)
        
        # delete existing for that day to avoid duplicates
        with engine.begin() as conn:
            # Check if table exists in the current database
            exists = conn.execute(text("""
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
                  AND table_name = :tbl
                LIMIT 1
            """), {"tbl": "SGPD_URL_DB"}).scalar()

            if exists:
                conn.execute(
                    text("DELETE FROM SGPD_URL_DB WHERE event_date = :dt"),
                    {"dt": start_date}
                )
            else:
                print("Table SGPD_URL_DB does not exist. Skipping DELETE.")
        
        #df_day.to_csv("D:/SANDIP_FOLDER/AJKA/All_DownloadData_"+str(n)+".csv")
        df_day.to_sql('AAJKAL_URL_DB', con=engine, if_exists='append', index=False)
        print(f"✅ Saved to DB for {start_date}")

       