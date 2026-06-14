# =====================================================================================
# SYSTEM: NCRB AI Core (Crime Data Analysis & Prediction System)
# FILE: load_data.py
# PURPOSE: Extracts raw NCRB CSV data, transforms it, and bulk-loads it into MySQL
# =====================================================================================

import pandas as pd
import mysql.connector
import time
import sys

# Import custom secure credentials module
try:
    import pymysqlpassward
except ImportError:
    print("Error: 'pymysqlpassward.py' module missing in the project directory.")
    sys.exit(1)

print("Starting fast NCRB data load into MySQL...")
start_time = time.time()

# 1. Read the raw dataset
try:
    df = pd.read_csv('01_District_wise_crimes_committed_IPC_2001_2012.csv')
    print(f"Loaded {len(df)} rows from CSV. Preparing data for MySQL...")
except FileNotFoundError:
    print("Error: '01_District_wise_crimes_committed_IPC_2001_2012.csv' not found.")
    sys.exit(1)

# 2. Get your credentials securely
try:
    credentials = pymysqlpassward.get_db_credentials()
except AttributeError:
    print("Error: get_db_credentials() function not found inside pymysqlpassward.py.")
    sys.exit(1)

try:
    # 3. Connect to MySQL
    conn = mysql.connector.connect(
        host=credentials["host"],
        user=credentials["username"],
        password=credentials["password"],  
        database='crimedb'                 
    )
    
    print("Successfully connected to MySQL crimedb!")
    cursor = conn.cursor()

    # 4. Clear existing data to avoid duplicates (IMPROVEMENT 2 IMPLEMENTED)
    try:
        cursor.execute("TRUNCATE TABLE crimes")
        print("Old database records cleared using fast TRUNCATE.")
    except mysql.connector.Error as e:
        print(f"TRUNCATE denied by server ({e}). Falling back to standard DELETE...")
        cursor.execute("DELETE FROM crimes")
        print("Old database records cleared using DELETE.")

    # 5. Clean column names (strip trailing/leading spaces from headers)
    df.columns = df.columns.str.strip()

    # Define the precise mapping with dual-failsafes for Kidnapping
    rename_map = {
        'STATE/UT': 'state_ut',
        'DISTRICT': 'district',
        'YEAR': 'year',
        'MURDER': 'murder',
        'ATTEMPT TO MURDER': 'attempt_to_murder',
        'CULPABLE HOMICIDE NOT AMOUNTING TO MURDER': 'culpable_homicide',
        'RAPE': 'rape',
        'CUSTODIAL RAPE': 'custodial_rape',
        'OTHER RAPE': 'other_rape',
        'KIDNAPPING AND ABDUCTION': 'kidnapping', 
        'KIDNAPPING & ABDUCTION': 'kidnapping',   
        'KIDNAPPING AND ABDUCTION OF WOMEN AND GIRLS': 'kidnapping_women_girls',
        'KIDNAPPING AND ABDUCTION OF OTHERS': 'kidnapping_others',
        'DACOITY': 'dacoity',
        'PREPARATION AND ASSEMBLY FOR DACOITY': 'preparation_for_dacoity',
        'ROBBERY': 'robbery',
        'BURGLARY': 'burglary',
        'THEFT': 'theft',
        'AUTO THEFT': 'auto_theft',
        'OTHER THEFT': 'other_theft',
        'RIOTS': 'riots',
        'CRIMINAL BREACH OF TRUST': 'criminal_breach_of_trust',
        'CHEATING': 'cheating',
        'COUNTERFIETING': 'counterfeiting',
        'ARSON': 'arson',
        'HURT/GREVIOUS HURT': 'hurt',
        'DOWRY DEATHS': 'dowry_deaths',
        'ASSAULT ON WOMEN WITH INTENT TO OUTRAGE HER MODESTY': 'assault_on_women',
        'INSULT TO MODESTY OF WOMEN': 'insult_to_modesty',
        'CRUELTY BY HUSBAND OR HIS RELATIVES': 'cruelty_by_husband',
        'IMPORTATION OF GIRLS FROM FOREIGN COUNTRIES': 'importation_of_girls',
        'CAUSING DEATH BY NEGLIGENCE': 'causing_death_by_negligence',
        'OTHER IPC CRIMES': 'other_ipc_crimes',
        'TOTAL IPC CRIMES': 'total_ipc_crimes'
    }

    # Apply the renaming
    df.rename(columns=rename_map, inplace=True)

    # Explicitly enforce column order to match the 33-column database schema
    sql_columns = [
        'state_ut', 'district', 'year', 'murder', 'attempt_to_murder',
        'culpable_homicide', 'rape', 'custodial_rape', 'other_rape',
        'kidnapping', 'kidnapping_women_girls', 'kidnapping_others',
        'dacoity', 'preparation_for_dacoity', 'robbery', 'burglary',
        'theft', 'auto_theft', 'other_theft', 'riots',
        'criminal_breach_of_trust', 'cheating', 'counterfeiting',
        'arson', 'hurt', 'dowry_deaths', 'assault_on_women',
        'insult_to_modesty', 'cruelty_by_husband', 'importation_of_girls',
        'causing_death_by_negligence', 'other_ipc_crimes', 'total_ipc_crimes'
    ]

    # Lock the DataFrame to the exact schema order
    df = df[sql_columns]

    # Replace missing values with 0
    df = df.fillna(0)

    # DATA SAFETY: Force all numeric columns to be strict Integers (prevents decimal crashes)
    for col in sql_columns[2:]: # skips state_ut and district, forces year and all crimes to int
        df[col] = df[col].astype(int)

    # Remove summary 'TOTAL' rows that artificially inflate data
    df['district'] = df['district'].astype(str).str.strip()
    df = df[df['district'].str.upper() != 'TOTAL']

    # Build tuples dynamically using the explicit column list
    data_tuples = [
        tuple(row)
        for row in df.itertuples(index=False, name=None)
    ]

    # Dynamic INSERT query
    column_string = ", ".join(sql_columns)
    placeholders = ", ".join(["%s"] * len(sql_columns))

    insert_query = f"""
    INSERT INTO crimes ({column_string})
    VALUES ({placeholders})
    """

    print(f"Executing bulk insert of {len(data_tuples)} records into the database...")
    cursor.executemany(insert_query, data_tuples)

    # Save changes and close
    conn.commit()
    cursor.close()
    conn.close()

    end_time = time.time()
    print("========================================================")
    print(f"SUCCESS: Pipeline completed in {end_time - start_time:.2f} seconds.")
    print(f"Total valid NCRB records now available in MySQL: {len(data_tuples)}")
    print("========================================================")

except mysql.connector.Error as err:
    print(f"Database Error: {err}")