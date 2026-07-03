import csv
import os
import re
import math
from datetime import datetime,date
import time
import datetime


def timestamp_convert(startdate):
    milliseconds=int(time.mktime(datetime.datetime.strptime(str(startdate), "%Y-%m-%d").timetuple())*1000)
    return milliseconds

def new_timestamp_convert(newdatetime):
    milliseconds=int(time.mktime(datetime.datetime.strptime(str(newdatetime), "%Y-%m-%d %H:%M:%S").timetuple())*1000)
    return milliseconds
